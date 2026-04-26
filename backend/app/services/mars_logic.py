import pandas as pd
import numpy as np
import json
from datetime import datetime
from io import BytesIO
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.models.schemas import NetBudgetAllocation, ServiceMaster, BOARow, BOAValue, FYFinancials
from app.utils.logger import logger

class MarsLogicService:
    @staticmethod
    def extract_fy_from_uid(uid: str) -> str:
        """
        Robust FY extraction. Ported from excel_import.py
        """
        if not uid: return None
        import re
        # 1. Range format: FY2024-25
        m = re.search(r"FY(\d{4})-\d{2}", uid, re.IGNORECASE)
        if m: return f"FY{m.group(1)}"
        # 2. Full 4-digit year: FY2025
        m = re.search(r"FY(\d{4})(?!\d)", uid, re.IGNORECASE)
        if m: return f"FY{m.group(1)}"
        # 3. Short 2-digit year: FY25
        m = re.search(r"FY(\d{2})(?!\d)", uid, re.IGNORECASE)
        if m: return f"FY20{m.group(1)}"
        return None

    @staticmethod
    def run_allocation_fast(db: Session, fy: str):
        """
        Ported from Project Mars: Vectorized allocation engine using Pandas.
        Enhanced to support all 5 synchronized series (01-05).
        """
        from app.utils.constants import AllocationType, AllocationPrefix, AllocationRule
        from app.utils.cache import invalidate_on_data_change
        
        logger.info(f"[MARS-ALLOC] Starting Synchronized Fast Allocation for {fy}")
        
        # 1. Load Line Items (ServiceMaster + Financials)
        services_df = pd.read_sql(
            db.query(
                ServiceMaster.uid,
                ServiceMaster.service_type,
                ServiceMaster.po_entity,
                ServiceMaster.allocation_basis,
                FYFinancials.budget,
                FYFinancials.actuals
            ).join(FYFinancials).filter(FYFinancials.fy == fy, ServiceMaster.deleted_at == None).statement,
            db.bind
        )
        
        if services_df.empty:
            logger.warning(f"[MARS-ALLOC] No services found for {fy}")
            return 0

        # 2. Load BOA Allocations
        boa_query = db.query(
            BOARow.service_name,
            BOARow.basis,
            BOARow.total_count,
            BOAValue.entity,
            BOAValue.value
        ).join(BOAValue).filter(BOARow.fy == fy).statement
        boa_df = pd.read_sql(boa_query, db.bind)
        
        # 3. Create Base Results (Melted/Long Format)
        results = []
        
        # Identify Dedicated vs Shared
        is_dedicated = services_df['service_type'].str.upper().str.contains('DEDICATED', na=False)
        dedicated_df = services_df[is_dedicated].copy()
        shared_df = services_df[~is_dedicated].copy()
        
        # 3a. Process Dedicated
        if not dedicated_df.empty:
            dedicated_df['entity'] = dedicated_df['po_entity']
            dedicated_df['ratio'] = 1.0
            dedicated_df['rule'] = AllocationRule.DEDICATED
            results.append(dedicated_df)
            
        # 3b. Process Shared (Match on Basis then UID)
        if not shared_df.empty:
            # Try Basis
            shared_basis = shared_df.merge(
                boa_df, left_on='allocation_basis', right_on='basis', how='inner'
            )
            # Try UID for remaining
            remaining = shared_df[~shared_df['uid'].isin(shared_basis['uid'])]
            shared_uid = remaining.merge(
                boa_df, left_on='uid', right_on='service_name', how='inner'
            )
            
            shared_matched = pd.concat([shared_basis, shared_uid])
            if not shared_matched.empty:
                shared_matched['ratio'] = shared_matched['value'] / shared_matched['total_count']
                shared_matched['rule'] = AllocationRule.SHARED_BASIS
                results.append(shared_matched)
                
            # Fallback
            fallback_uids = set(shared_df['uid']) - set(shared_matched['uid'])
            if fallback_uids:
                fallback = shared_df[shared_df['uid'].isin(fallback_uids)].copy()
                fallback['entity'] = fallback['po_entity']
                fallback['ratio'] = 1.0
                fallback['rule'] = AllocationRule.SHARED_FALLBACK
                results.append(fallback)
        
        if not results: return 0
        
        # 4. Apply 5-Series Logic (Vectorized)
        full_df = pd.concat(results, ignore_index=True)
        
        # 01 - Percentage
        full_df['val_01'] = (full_df['ratio'] * 100).round(4)
        
        # 02 - Budget
        full_df['val_02'] = (full_df['budget'] * full_df['ratio']).round(2)
        
        # 03 - Actual (10% Projection if not Master PO)
        full_df['val_03'] = np.where(
            full_df['entity'] == full_df['po_entity'],
            0.0,
            (full_df['val_02'] * 0.1).round(2)
        )
        
        # 04 - Net
        full_df['val_04'] = np.where(
            full_df['rule'] == AllocationRule.DEDICATED,
            full_df['val_02'],
            (full_df['val_02'] - full_df['val_03']).round(2)
        )
        
        # 05 - Series Total
        full_df['val_05'] = (full_df['val_02'] + full_df['val_03'] + full_df['val_04']).round(2)
        
        # 5. Transform to NetBudgetAllocation format
        def build_records(df, prefix, type_name, val_col):
            recs = df[['uid', 'service_type', 'allocation_basis', 'entity', 'val_01', val_col, 'rule']].copy()
            recs['allocation_type'] = type_name
            recs['fy'] = fy
            recs['target_column'] = prefix + '_' + recs['entity'].str.replace(' ', '_').str.upper()
            return recs.rename(columns={
                'entity': 'po_entity',
                'val_01': 'allocation_pct',
                val_col: 'allocated_amount',
                'rule': 'allocation_rule'
            })

        final_records = pd.concat([
            build_records(full_df, '01', AllocationType.PO_ENTITY, 'val_01'),
            build_records(full_df, '02', AllocationType.BUDGET, 'val_02'),
            build_records(full_df, '03', AllocationType.ACTUAL, 'val_03'),
            build_records(full_df, '04', AllocationType.TOTAL_PO, 'val_04'),
            build_records(full_df, '05', AllocationType.SERIES_05, 'val_05')
        ])
        
        # 6. Save to DB
        try:
            # Atomic clear for this FY
            db.query(NetBudgetAllocation).filter(NetBudgetAllocation.fy == fy).delete()
            
            # Bulk insert
            dicts = final_records.to_dict(orient='records')
            db.bulk_insert_mappings(NetBudgetAllocation, dicts)
            db.commit()
            
            # Invalidate cache
            invalidate_on_data_change("data_write")
            
            logger.info(f"[MARS-ALLOC] Synchronized Fast Allocation Complete for {fy}: {len(dicts)} records")
            return len(dicts)
        except Exception as e:
            db.rollback()
            logger.error(f"[MARS-ALLOC] Transaction failed: {e}")
            raise e

    @staticmethod
    def reconcile_with_excel(db: Session, fy: str, file_bytes: bytes) -> dict:
        """
        Ported from Project Mars: Financial Reconciliation Service.
        Compares Excel-based allocations against system-calculated records.
        """
        logger.info(f"[MARS-RECON] Starting reconciliation for {fy}")
        
        # 1. Load Excel Data
        try:
            xls = pd.ExcelFile(BytesIO(file_bytes))
            # Find the right sheet
            target_sheet = next((s for s in xls.sheet_names if 'ALLOC' in s.upper()), xls.sheet_names[0])
            excel_df = pd.read_excel(xls, sheet_name=target_sheet)
        except Exception as e:
            return {"status": "error", "message": f"Failed to read Excel: {e}"}

        # 2. Normalize Excel (Mapping UID, FY, Entity Columns)
        # Assuming Excel has UID in first column and entities as other columns
        uid_col = excel_df.columns[0]
        entity_cols = [c for c in excel_df.columns if c != uid_col and 'TOTAL' not in str(c).upper()]
        
        excel_melted = excel_df.melt(
            id_vars=[uid_col], 
            value_vars=entity_cols, 
            var_name='entity_code', 
            value_name='excel_amount'
        ).rename(columns={uid_col: 'uid'})
        
        excel_melted['excel_amount'] = pd.to_numeric(excel_melted['excel_amount'], errors='coerce').fillna(0.0)
        excel_melted['uid'] = excel_melted['uid'].astype(str).str.strip()
        excel_melted = excel_melted[excel_melted['excel_amount'] > 0]

        # 3. Load System Data
        system_df = pd.read_sql(
            db.query(
                NetBudgetAllocation.uid,
                NetBudgetAllocation.po_entity,
                NetBudgetAllocation.allocated_amount
            ).filter(
                NetBudgetAllocation.fy == fy,
                NetBudgetAllocation.allocation_type == 'BUDGET'
            ).statement,
            db.bind
        ).rename(columns={'po_entity': 'entity_code', 'allocated_amount': 'system_amount'})

        # 4. Compare
        merged = pd.merge(
            excel_melted, 
            system_df, 
            on=['uid', 'entity_code'], 
            how='outer'
        ).fillna(0.0)
        
        merged['delta'] = (merged['excel_amount'] - merged['system_amount']).round(2)
        mismatches = merged[merged['delta'].abs() > 0.1].copy()
        
        summary = {
            "status": "MATCH" if mismatches.empty else "MISMATCH",
            "fy": fy,
            "excel_total": round(merged['excel_amount'].sum(), 2),
            "system_total": round(merged['system_amount'].sum(), 2),
            "delta_total": round(merged['delta'].sum(), 2),
            "mismatch_count": len(mismatches),
            "top_mismatches": mismatches.head(10).to_dict(orient='records')
        }
        
        logger.info(f"[MARS-RECON] Reconciliation Complete: {summary['status']}")
        return summary
