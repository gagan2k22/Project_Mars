"""
app/services/allocation_service.py
─────────────────────────────────────────────────────────────────────
Synchronized Allocation Engine (01, 02, 03, 04, 05 Series)

Features:
- Matrix-style allocation of service items to entities.
- Syncs percentages (01), budget (02), actuals (03), net (04), and cumulative (05).
- Performance optimized with pre-calculated lookups.
- Audit-ready audit sums and variance checks.
"""

from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from app.models.schemas import ServiceMaster, BOARow, BOAValue, NetBudgetAllocation, FYFinancials
from app.utils.constants import AllocationType, AllocationPrefix, AllocationRule
from app.utils.po_entity_master import get_column_name
from app.utils.cache import invalidate_on_data_change
import logging
import re

logger = logging.getLogger(__name__)

class AllocationService:
    @staticmethod
    def run_allocation(db: Session, fy: str, force: bool = False):
        """
        Processes all service items for a given FY and generates 5 synchronized series.
        """
        types_to_process = [
            AllocationType.PO_ENTITY, AllocationType.BUDGET, 
            AllocationType.ACTUAL, AllocationType.TOTAL_PO,
            AllocationType.SERIES_05
        ]
        
        logger.info(f"[ALLOCATION] Starting Universal Sync for {fy} (Force={force})")

        # 1. Fetch all BOA data and build lookup (O(1) access)
        # Key format: (FY, NAME_UPPER)
        boa_db = db.query(BOARow).options(joinedload(BOARow.values)).all()
        boa_lookup = {}
        for br in boa_db:
            if br.total_count == 0: continue
            raw_values = {v.entity: v.value for v in br.values}
            basis_data = []
            running_pct = 0.0
            raw_items = list(raw_values.items())
            for i, (entity, val) in enumerate(raw_items):
                ratio = val / br.total_count
                pct = ratio * 100.0
                if i == len(raw_items) - 1: pct = 100.0 - running_pct
                else: running_pct += pct
                basis_data.append({"entity": entity, "ratio": ratio, "percentage": round(pct, 4)})
            
            fy_key = br.fy.strip().upper() if br.fy else "FY2026"
            if br.service_name: boa_lookup[(fy_key, br.service_name.strip().upper())] = basis_data
            if br.basis:
                basis_upper = br.basis.strip().upper()
                boa_lookup[(fy_key, basis_upper)] = basis_data
                # Pre-calculate stripped keys (e.g. FY25-BASIS -> BASIS)
                stripped = re.sub(r'^FY\d{2,4}-', '', basis_upper, flags=re.IGNORECASE).strip()
                if stripped != basis_upper:
                    boa_lookup.setdefault((fy_key, stripped), basis_data)

        # 2. Fetch all active services
        services_db = db.query(ServiceMaster).filter(
            ServiceMaster.deleted_at == None
        ).options(joinedload(ServiceMaster.financials)).all()

        allocation_records = []

        for s in services_db:
            financial = next((f for f in s.financials if f.fy == fy), None)
            if not financial and not force: continue
                
            service_type = (s.service_type or "SHARED").upper()
            basis_name = s.allocation_basis.strip() if s.allocation_basis else None
            target_entities = []
            
            # 3. Determine Allocation Strategy
            if "DEDICATED" in service_type or (basis_name and basis_name.upper() == "DEDICATED"):
                target_ent = s.po_entity or "UNALLOCATED"
                target_entities.append((target_ent, 100.0, 1.0, AllocationRule.DEDICATED))
            elif "SHARED" in service_type:
                search_fy = fy.strip().upper()
                search_basis = basis_name.strip().upper() if basis_name else ""
                
                # Fast lookup
                basis_data = boa_lookup.get((search_fy, search_basis))
                
                if not basis_data and search_basis:
                    # Try stripped version
                    stripped = re.sub(r'^FY\d{2,4}-', '', search_basis, flags=re.IGNORECASE).strip()
                    if stripped != search_basis:
                        basis_data = boa_lookup.get((search_fy, stripped))

                if basis_data:
                    for item in basis_data:
                        target_entities.append((item["entity"], item["percentage"], item["ratio"], AllocationRule.SHARED_BASIS))
                else:
                    target_ent = s.po_entity or "UNALLOCATED"
                    target_entities.append((target_ent, 100.0, 1.0, AllocationRule.SHARED_FALLBACK))
            
            # 4. Calculate 01-05 Series
            gb = financial.budget if financial else 0.0
            master_po = s.po_entity
            total_02 = 0.0

            for i, (ent, pct, ratio, rule) in enumerate(target_entities):
                is_last = (i == len(target_entities) - 1)
                val_01 = pct
                val_02 = (gb - total_02) if is_last else round(gb * ratio, 2)
                total_02 += val_02
                
                # 03 (Actual) - Excel Formula: 10% projection for non-master
                if ent == master_po:
                    val_03 = 0.0
                    reason_03 = " (Master Entity Excluded)"
                else:
                    val_03 = round(val_02 * 0.1, 2)
                    reason_03 = " (10% Projection)"
                
                # 04 (Net)
                if "DEDICATED" in service_type:
                    val_04 = val_02
                    reason_04 = f"Budget Match (02) for {ent}"
                else:
                    val_04 = round(val_02 - val_03, 2)
                    reason_04 = f"Net Budget (02-03) for {ent}"
                
                # 05 (Cumulative)
                val_05 = round(val_02 + val_03 + val_04, 2)
                
                type_values = [
                    (AllocationType.PO_ENTITY, AllocationPrefix.PO_ENTITY, 0.0, val_01, f"{rule}: {val_01:.2f}% to {ent}"),
                    (AllocationType.BUDGET, AllocationPrefix.BUDGET, val_02, val_01, f"{rule}: {val_01:.2f}% to {ent}"),
                    (AllocationType.ACTUAL, AllocationPrefix.ACTUAL, val_03, val_01, f"{rule}: {val_01:.2f}% to {ent}{reason_03}"),
                    (AllocationType.TOTAL_PO, AllocationPrefix.TOTAL_PO, val_04, val_01, reason_04),
                    (AllocationType.SERIES_05, AllocationPrefix.SERIES_05, val_05, val_01, f"Series 05 tracking for {ent}")
                ]
                
                for atype, pfx, amt, p_val, rsn in type_values:
                    # For consistency with DB normalization (already in INR), no scale factor needed here
                    allocation_records.append(NetBudgetAllocation(
                        uid=s.uid,
                        service_type=service_type,
                        allocation_basis=basis_name if rule == AllocationRule.SHARED_BASIS else None,
                        po_entity=ent,
                        target_column=get_column_name(ent, prefix=pfx),
                        allocation_pct=p_val,
                        allocated_amount=amt,
                        allocation_rule=rule,
                        allocation_type=atype,
                        fy=fy,
                        allocation_reason=rsn,
                        basis_name=basis_name if rule == AllocationRule.SHARED_BASIS else None
                    ))

        # 5. Transactional Write
        try:
            for atype in types_to_process:
                db.query(NetBudgetAllocation).filter(
                    NetBudgetAllocation.fy == fy,
                    NetBudgetAllocation.allocation_type == atype
                ).delete()
            
            if allocation_records:
                db.bulk_save_objects(allocation_records)
            
            db.commit()
            invalidate_on_data_change("data_write")
            
            logger.info(f"[ALLOC] Synchronized Complete for {fy}: {len(allocation_records)} records")
            return len(allocation_records)
            
        except Exception as e:
            db.rollback()
            logger.error(f"[ALLOC] Transaction Failed: {str(e)}")
            raise e

    @staticmethod
    def validate_allocations(db: Session, fy: str, allocation_type: str = "BUDGET"):
        """
        Cross-validates that for each UID, Sum(Allocated Amount) == UID Gross Amount.
        """
        allocation_type = allocation_type.upper()
        alloc_sums = db.query(
            NetBudgetAllocation.uid,
            func.sum(NetBudgetAllocation.allocated_amount).label("total_alloc")
        ).filter(
            NetBudgetAllocation.fy == fy,
            NetBudgetAllocation.allocation_type == allocation_type
        ).group_by(NetBudgetAllocation.uid).all()
        
        results = []
        for uid, total_alloc in alloc_sums:
            service = db.query(ServiceMaster).filter(ServiceMaster.uid == uid).first()
            if not service: continue
            
            financial = next((f for f in service.financials if f.fy == fy), None)
            gross = financial.budget if (financial and allocation_type == "BUDGET") else 0.0
            
            delta = abs(total_alloc - gross)
            if delta > 0.1:
                results.append({"uid": uid, "gross": gross, "allocated": total_alloc, "delta": delta})
        
        return results
