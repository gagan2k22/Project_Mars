"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                            OPEX MANAGER v3.0.0                                ║
║                                                                                ║
║  Project Architect & Lead Developer: Gagan Sharma                            ║
║  Copyright © 2026 Gagan Sharma. All Rights Reserved.                         ║
║                                                                                ║
║  This codebase was designed, architected, and implemented under the           ║
║  direction and authorship of Gagan Sharma. The system architecture,          ║
║  database design, API structure, and business logic are original works.      ║
║                                                                                ║
║  Unauthorized use, reproduction, modification, or redistribution of this      ║
║  software or any portion thereof without explicit written permission from     ║
║  Gagan Sharma is strictly prohibited and constitutes intellectual property   ║
║  infringement.                                                                ║
║                                                                                ║
║  For licensing inquiries: Contact Gagan Sharma                                ║
╚══════════════════════════════════════════════════════════════════════════════╝

SYSTEM SIGNATURE: OPEX_MANAGER_ARCHITECTED_BY_GAGAN_SHARMA_2026
"""

"""
backend/app/services/excel_import.py
Excel import logic using Pandas
"""
import pandas as pd
import io
from sqlalchemy.orm import Session
from app.models.schemas import ServiceMaster, FYFinancials
from app.utils.logger import logger

class ExcelService:
    @staticmethod
    def process_budget_import(db: Session, file_content: bytes, fy: str):
        try:
            df = pd.read_excel(io.BytesIO(file_content))
            df = df.fillna("")
            
            # Robust Column Mapping
            import re
            def normalize(s):
                return re.sub(r'\s+', ' ', str(s)).strip().upper()

            orig_cols = {normalize(c): c for c in df.columns}
            
            def get_val(row, *aliases):
                for alias in aliases:
                    alias_norm = normalize(alias)
                    if alias_norm in orig_cols:
                        return row[orig_cols[alias_norm]]
                return ""

            stats = {"success": 0, "failed": 0, "total": len(df)}
            
            for index, row in df.iterrows():
                try:
                    uid = str(get_val(row, "UID", "Service ID", "ID")).strip()
                    if not uid or uid == "nan" or uid == "None": 
                        continue
                    
                    # Enhanced FY extraction from UID - supports multiple formats
                    import re
                    extracted_fy = fy  # Default to provided FY
                    
                    # Try different FY patterns in UID
                    # Pattern 1: FY25, FY24 (2-digit year)
                    fy_match = re.search(r"FY(\d{2})", uid, re.IGNORECASE)
                    if fy_match:
                        year_short = fy_match.group(1)
                        extracted_fy = f"FY20{year_short}"
                    else:
                        # Pattern 2: FY2025, FY2024 (4-digit year)
                        fy_match = re.search(r"FY(\d{4})", uid, re.IGNORECASE)
                        if fy_match:
                            year_full = fy_match.group(1)
                            extracted_fy = f"FY{year_full}"
                        else:
                            # Pattern 3: FY2024-25, FY2023-24 (range format)
                            fy_match = re.search(r"FY(\d{4})-(\d{2})", uid, re.IGNORECASE)
                            if fy_match:
                                year_start = fy_match.group(1)
                                extracted_fy = f"FY{year_start}"
                    
                    logger.debug(f"Processing UID: {uid}, Extracted FY: {extracted_fy}")
                    
                    service = db.query(ServiceMaster).filter(ServiceMaster.uid == uid).first()
                    if not service:
                        service = ServiceMaster(uid=uid)
                        db.add(service)
                        db.flush()
                    
                    service.vendor = str(get_val(row, "Vendor", "Supplier"))
                    service.service = str(get_val(row, "Service", "Service Name"))
                    service.description = str(get_val(row, "Service Description", "Description"))
                    service.tower = str(get_val(row, "Tower", "Group"))
                    service.budget_head = str(get_val(row, "Budget Head", "Head"))
                    service.remarks = str(get_val(row, "Remarks", "Comments"))
                    service.parent_uid = str(get_val(row, "Parent UID") or "")
                    service.contract = str(get_val(row, "Contract") or "")
                    service.po_entity = str(get_val(row, "PO Entity") or "")
                    service.initiative_type = str(get_val(row, "Initiative Type(New / Existing)", "Initiative Type") or "")
                    service.service_type = str(get_val(row, "Service Type", "Type") or "")
                    service.allocation_basis = str(get_val(row, "Allocation Basis", "Basis", "Basis of Allocation") or "")
                    service.currency = str(get_val(row, "Currency") or "INR")
                    
                    def parse_date(val):
                        if not val or str(val).strip() == "" or str(val).lower() == "nan": return None
                        try:
                            return pd.to_datetime(val).to_pydatetime()
                        except Exception as e:
                            logger.warning(f"Date parsing failed for value '{val}': {e}")
                            return None

                    service.start_date = parse_date(get_val(row, "Service Start Date", "Start Date"))
                    service.end_date = parse_date(get_val(row, "Service End Date", "End Date"))
                    service.renewal_month = parse_date(get_val(row, "Renewal Month"))
                    
                    financial = db.query(FYFinancials).filter_by(service_id=service.id, fy=extracted_fy).first()
                    if not financial:
                        financial = FYFinancials(service_id=service.id, fy=extracted_fy)
                        db.add(financial)
                    
                    # Check if values are in Lakhs based on column headers
                    budget_col_name = None
                    actual_col_name = None
                    for alias in ["Budget", "Allocated"]:
                        alias_up = alias.strip().upper()
                        if alias_up in orig_cols:
                            budget_col_name = orig_cols[alias_up]
                            break
                    for alias in ["Actual", "Actuals", "Spent"]:
                        alias_up = alias.strip().upper()
                        if alias_up in orig_cols:
                            actual_col_name = orig_cols[alias_up]
                            break
                    
                    # Detect if column contains "Lakh" or "Lac" (case-insensitive)
                    budget_in_lakhs = budget_col_name and any(x in budget_col_name.upper() for x in ['LAKH', 'LAC', 'LAKHS', 'LACS'])
                    actual_in_lakhs = actual_col_name and any(x in actual_col_name.upper() for x in ['LAKH', 'LAC', 'LAKHS', 'LACS'])
                    
                    try:
                        b_val = get_val(row, "Budget", "Allocated", "Budget (Lakh)", "Budget (Lac)", "Budget in Lakh", "Budget in Lac")
                        if b_val and str(b_val).lower() != "nan":
                            budget_value = float(b_val)
                            # Convert lakhs to INR if column name indicates lakhs
                            if budget_in_lakhs:
                                budget_value = budget_value * 100000
                                logger.debug(f"UID {uid}: Budget converted from {b_val} Lakh to {budget_value} INR")
                            financial.budget = budget_value
                        else:
                            financial.budget = 0.0
                    except Exception as e:
                        logger.warning(f"Budget parsing failed for UID {uid}: {e}")
                        financial.budget = 0.0
                    
                    try:
                        a_val = get_val(row, "Actual", "Actuals", "Spent", "Actual (Lakh)", "Actual (Lac)", "Actuals in Lakh", "Actuals in Lac")
                        if a_val and str(a_val).lower() != "nan":
                            actual_value = float(a_val)
                            # Convert lakhs to INR if column name indicates lakhs
                            if actual_in_lakhs:
                                actual_value = actual_value * 100000
                                logger.debug(f"UID {uid}: Actual converted from {a_val} Lakh to {actual_value} INR")
                            financial.actuals = actual_value
                        else:
                            financial.actuals = 0.0
                    except Exception as e:
                        logger.warning(f"Actuals parsing failed for UID {uid}: {e}")
                        financial.actuals = 0.0
                    
                    stats["success"] += 1
                except Exception as e:
                    logger.error(f"Row {index} failed (UID: {row.get('UID')}): {e}")
                    stats["failed"] += 1
            
            db.commit()
            logger.info(f"Import results: {stats}")
            return stats
        except Exception as e:
            db.rollback()
            logger.error(f"Import process crash: {e}")
            raise e
    @staticmethod
    def process_boa_import(db: Session, file_content: bytes, fy: str):
        """
        Import BOA Allocation data into independent BOARow/BOAValue tables.
        """
        from app.models.schemas import BOARow, BOAValue
        
        try:
            df = pd.read_excel(io.BytesIO(file_content))
            
            # Clean data
            df = df.replace(['-', ' - ', ' -'], 0)
            df = df.fillna(0)
            
            stats = {"success": 0, "failed": 0, "total": len(df)}
            
            # Identify columns
            col_map = {c.lower().strip(): c for c in df.columns}
            
            # Find key columns
            service_col = col_map.get('service') or col_map.get('vendor / service') or col_map.get('uid')
            basis_col = col_map.get('basis of allocation') or col_map.get('basis')
            total_col = col_map.get('total count') or col_map.get('total')
            
            if not service_col:
                raise ValueError("Column 'Service' or 'Vendor / Service' not found")
            
            # Entities are remaining columns
            known_cols = [service_col, basis_col, total_col]
            known_cols = [c for c in known_cols if c] # filter None
            
            entity_cols = [c for c in df.columns if c not in known_cols]
            
            # FULL REPLACE STRATEGY: Delete existing rows for this FY
            db.query(BOARow).filter(BOARow.fy == fy).delete()
            db.flush()
            
            for _, row in df.iterrows():
                try:
                    name = str(row.get(service_col, "")).strip()
                    if not name: continue
                    
                    basis = str(row.get(basis_col, "Manual")).strip()
                    try:
                        total_raw = row.get(total_col, 0)
                        if isinstance(total_raw, str): total_raw = total_raw.replace(',', '')
                        total_count = float(total_raw)
                    except:
                        total_count = 0.0
                    
                    # Create Row
                    boa_row = BOARow(
                        service_name=name,
                        basis=basis,
                        total_count=total_count,
                        fy=fy
                    )
                    db.add(boa_row)
                    db.flush() # get ID
                    
                    # Create Values
                    values_to_add = []
                    for entity in entity_cols:
                        try:
                            val_raw = row.get(entity, 0)
                            if isinstance(val_raw, str): val_raw = val_raw.replace(',', '')
                            val = float(val_raw)
                        except:
                            val = 0.0
                            
                        # Store standard 0s or keep sparse? 
                        # Store all to ensure grid alignment
                        values_to_add.append(BOAValue(
                            row_id=boa_row.id,
                            entity=entity,
                            value=val
                        ))
                    
                    if values_to_add:
                        db.bulk_save_objects(values_to_add)
                        
                    stats["success"] += 1
                except Exception as e:
                    logger.error(f"Row error: {e}")
                    stats["failed"] += 1
            
            db.commit()
            return stats
        except Exception as e:
            db.rollback()
            logger.error(f"BOA Import failed: {e}")
            raise e

    @staticmethod
    def stage_budget_import(db: Session, file_content: bytes, fy: str, user_id: int, filename: str):
        """
        Step 1 & 2: Process Excel, save to staging, and detect changes.
        """
        from app.models.schemas import ImportBatch, StagingBudget, StagingChange, ServiceMaster, FYFinancials
        import json
        from datetime import datetime

        try:
            df = pd.read_excel(io.BytesIO(file_content))
            df = df.fillna("")
            
            # Create Import Batch
            batch = ImportBatch(
                filename=filename,
                user_id=user_id,
                fy=fy,
                status="STAGED",
                created_at=datetime.utcnow()
            )
            db.add(batch)
            db.flush()

            # Column Mapping
            orig_cols = {c.strip().upper(): c for c in df.columns}
            def get_val(row, *aliases):
                for alias in aliases:
                    alias_up = alias.strip().upper()
                    if alias_up in orig_cols:
                        return row[orig_cols[alias_up]]
                return ""

            summary = {"new": 0, "modified": 0, "deleted": 0, "unchanged": 0}
            uids_in_excel = []

            for index, row in df.iterrows():
                uid = str(get_val(row, "UID", "Service ID", "ID")).strip()
                if not uid or uid == "nan" or uid == "None": continue
                uids_in_excel.append(uid)

                def parse_date(val):
                    if not val or str(val).strip() == "" or str(val).lower() == "nan": return None
                    try: return pd.to_datetime(val).to_pydatetime()
                    except: return None

                # Numeric parsing helpers with Lakh detection
                # Check if values are in Lakhs based on column headers
                budget_col_name = None
                actual_col_name = None
                for alias in ["Budget", "Allocated"]:
                    alias_up = alias.strip().upper()
                    if alias_up in orig_cols:
                        budget_col_name = orig_cols[alias_up]
                        break
                for alias in ["Actual", "Actuals", "Spent"]:
                    alias_up = alias.strip().upper()
                    if alias_up in orig_cols:
                        actual_col_name = orig_cols[alias_up]
                        break
                
                # Detect if column contains "Lakh" or "Lac" (case-insensitive)
                budget_in_lakhs = budget_col_name and any(x in budget_col_name.upper() for x in ['LAKH', 'LAC', 'LAKHS', 'LACS'])
                actual_in_lakhs = actual_col_name and any(x in actual_col_name.upper() for x in ['LAKH', 'LAC', 'LAKHS', 'LACS'])
                
                def parse_float(val, is_lakh=False):
                    if not val or str(val).strip() == "" or str(val).lower() == "nan": return 0.0
                    try:
                        value = float(val)
                        # Convert lakhs to INR if indicated
                        if is_lakh:
                            value = value * 100000
                        return value
                    except: return 0.0

                # Create Staging Record
                staged = StagingBudget(
                    batch_id=batch.id,
                    uid=uid,
                    vendor=str(get_val(row, "Vendor", "Supplier")),
                    service=str(get_val(row, "Service", "Service Name")),
                    description=str(get_val(row, "Service Description", "Description")),
                    tower=str(get_val(row, "Tower", "Group")),
                    budget_head=str(get_val(row, "Budget Head", "Head")),
                    parent_uid=str(get_val(row, "Parent UID")),
                    contract=str(get_val(row, "Contract")),
                    po_entity=str(get_val(row, "PO Entity")),
                    allocation_basis=str(get_val(row, "Allocation Basis")),
                    initiative_type=str(get_val(row, "Initiative Type(New / Existing)", "Initiative Type")),
                    service_type=str(get_val(row, "Service Type")),
                    currency=str(get_val(row, "Currency") or "INR"),
                    start_date=parse_date(get_val(row, "Service Start Date", "Start Date")),
                    end_date=parse_date(get_val(row, "Service End Date", "End Date")),
                    renewal_month=parse_date(get_val(row, "Renewal Month")),
                    remarks=str(get_val(row, "Remarks", "Comments")),
                    budget=parse_float(get_val(row, "Budget", "Allocated", "Budget (Lakh)", "Budget (Lac)"), is_lakh=budget_in_lakhs),
                    actuals=parse_float(get_val(row, "Actual", "Actuals", "Spent", "Actual (Lakh)", "Actual (Lac)"), is_lakh=actual_in_lakhs)
                )
                db.add(staged)
                db.flush()

                # COMPARE WITH PRODUCTION
                service = db.query(ServiceMaster).filter_by(uid=uid).first()
                if not service:
                    change_type = "NEW"
                    changed_fields = "all"
                    diff_data = json.dumps({"new_record": True})
                    summary["new"] += 1
                else:
                    financial = db.query(FYFinancials).filter_by(service_id=service.id, fy=fy).first()
                    
                    # Detect modifications
                    diffs = {}
                    field_map = {
                        "vendor": service.vendor,
                        "description": service.description,
                        "tower": service.tower,
                        "budget_head": service.budget_head,
                        "budget": financial.budget if financial else 0,
                        "actuals": financial.actuals if financial else 0
                    }
                    
                    for field, prod_val in field_map.items():
                        excel_val = getattr(staged, field)
                        if str(prod_val) != str(excel_val):
                            diffs[field] = {"old": str(prod_val), "new": str(excel_val)}
                    
                    if diffs:
                        change_type = "MODIFIED"
                        changed_fields = ",".join(diffs.keys())
                        diff_data = json.dumps(diffs)
                        summary["modified"] += 1
                    else:
                        change_type = "UNCHANGED"
                        changed_fields = ""
                        diff_data = "{}"
                        summary["unchanged"] += 1

                # Save Change detection
                change = StagingChange(
                    batch_id=batch.id,
                    uid=uid,
                    change_type=change_type,
                    changed_fields=changed_fields,
                    diff_data=diff_data
                )
                db.add(change)

            # Detect Deleted Records (In DB but not in Excel for this FY)
            # This is complex because we only want to "delete" records for this specific FY context
            db_uids = db.query(ServiceMaster.uid).join(FYFinancials).filter(FYFinancials.fy == fy).all()
            db_uids = [u[0] for u in db_uids]
            deleted_uids = set(db_uids) - set(uids_in_excel)
            
            for d_uid in deleted_uids:
                summary["deleted"] += 1
                change = StagingChange(
                    batch_id=batch.id,
                    uid=d_uid,
                    change_type="DELETED",
                    changed_fields="",
                    diff_data=json.dumps({"description": "Record missing in Excel"})
                )
                db.add(change)

            batch.summary = json.dumps(summary)
            db.commit()
            return batch

        except Exception as e:
            db.rollback()
            logger.error(f"Staging failed: {e}")
            raise e

    @staticmethod
    def apply_staged_import(db: Session, batch_id: int):
        """
        Step 4: Confirm and update database transactionally.
        """
        from app.models.schemas import ImportBatch, StagingBudget, StagingChange, ServiceMaster, FYFinancials
        import json
        from datetime import datetime

        # First check if batch exists
        batch = db.query(ImportBatch).filter_by(id=batch_id).first()
        if not batch:
            error_msg = f"Batch {batch_id} not found in database"
            logger.error(f"❌ {error_msg}")
            raise ValueError(error_msg)
        
        # Check if batch has correct status
        if batch.status != "STAGED":
            error_msg = f"Batch {batch_id} has status '{batch.status}', expected 'STAGED'. Cannot apply already processed or cancelled batch."
            logger.error(f"❌ {error_msg}")
            raise ValueError(error_msg)

        try:
            # Process Changes
            changes = db.query(StagingChange).filter_by(batch_id=batch_id).all()
            for change in changes:
                if change.change_type in ["NEW", "MODIFIED"]:
                    staged = db.query(StagingBudget).filter_by(batch_id=batch_id, uid=change.uid).first()
                    if not staged: continue

                    service = db.query(ServiceMaster).filter_by(uid=change.uid).first()
                    if not service:
                        service = ServiceMaster(uid=staged.uid)
                        db.add(service)
                        db.flush()

                    # Update Master
                    service.vendor = staged.vendor
                    service.service = staged.service
                    service.description = staged.description
                    service.tower = staged.tower
                    service.budget_head = staged.budget_head
                    service.parent_uid = staged.parent_uid
                    service.contract = staged.contract
                    service.po_entity = staged.po_entity
                    service.allocation_basis = staged.allocation_basis
                    service.initiative_type = staged.initiative_type
                    service.service_type = staged.service_type
                    service.currency = staged.currency
                    service.start_date = staged.start_date
                    service.end_date = staged.end_date
                    service.renewal_month = staged.renewal_month
                    service.remarks = staged.remarks

                    # Update Financials
                    financial = db.query(FYFinancials).filter_by(service_id=service.id, fy=batch.fy).first()
                    if not financial:
                        financial = FYFinancials(service_id=service.id, fy=batch.fy)
                        db.add(financial)
                    
                    financial.budget = staged.budget
                    financial.actuals = staged.actuals

                elif change.change_type == "DELETED":
                    # For "DELETED", we might just remove the FYFinancials record for this FY
                    service = db.query(ServiceMaster).filter_by(uid=change.uid).first()
                    if service:
                        db.query(FYFinancials).filter_by(service_id=service.id, fy=batch.fy).delete()

            batch.status = "CONFIRMED"
            batch.completed_at = datetime.utcnow()
            db.commit()
            return {"status": "success", "batch_id": batch_id}

        except Exception as e:
            db.rollback()
            logger.error(f"Apply failed: {e}")
            raise e
