"""
backend/app/services/allocation_service.py
Core Allocation Logic for Net Budget
"""
import re
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from app.models.schemas import ServiceMaster, FYFinancials, BOARow, NetBudgetAllocation
from app.utils.logger import logger
from datetime import datetime

class AllocationService:
    @staticmethod
    def get_column_name(entity_name: str, prefix: str = "02") -> str:
        """
        Naming Rule: prefix + "_" + PO_ENTITY_NAME
        Example: 02_JPM_CORPORATE
        """
        if not entity_name:
            return f"{prefix}_UNALLOCATED"
            
        # Sanitize: Uppercase and replace special chars with underscores
        sanitized = "".join([c if c.isalnum() else "_" for c in entity_name.upper()])
        # Replace multiple underscores
        sanitized = re.sub(r'_+', '_', sanitized).strip('_')
        return f"{prefix}_{sanitized}"

    @staticmethod
    def run_allocation(db: Session, fy: str, allocation_type: str = "BUDGET", force: bool = False):
        """
        Executes the allocation logic for all services in a given Fiscal Year.
        1. Checks Recalculation Mode (GAP 5).
        2. Validates Basis data (GAP 4).
        3. Executes in a single TRANSACTION (Partial Failure Protection).
        4. Persists audit-safe records with explanations (GAP 6).
        """
        from app.models.schemas import SystemSetting
        
        # 🟡 GAP 5: RECALCULATION MODE CHECK
        if not force:
            mode_setting = db.query(SystemSetting).filter(SystemSetting.key == "recalculation_mode").first()
            if mode_setting and mode_setting.value == "MANUAL":
                logger.info(f"[ALLOC] Skipped - Recalculation Mode is MANUAL for {fy} ({allocation_type})")
                return 0

        allocation_type = allocation_type.upper()
        prefix_map = {"BUDGET": "02", "ACTUAL": "03"}
        pfx = prefix_map.get(allocation_type, "02")
        logger.info(f"[ALLOC] Starting Net {allocation_type} Allocation for {fy} (Prefix: {pfx})")
        
        # 2. Fetch BOA data for Shared+Basis lookup
        boa_rows = db.query(BOARow).filter(BOARow.fy == fy).options(joinedload(BOARow.values)).all()
        boa_lookup = {}
        
        # 🟠 GAP 4: VALIDATION LAYER
        for br in boa_rows:
            if br.total_count == 0:
                logger.warning(f"[GAP 4] Basis '{br.basis}' has total_count=0, skipping.")
                continue
                
            total_val = sum(v.value for v in br.values)
            
            # Validation: Basis sum must be == total_count (within float epsilon)
            if abs(total_val - br.total_count) > 0.01:
                 logger.error(f"[GAP 4] Basis Validation Failed for '{br.basis}': Sum {total_val} != Total {br.total_count}")
                 continue # Or raise if strictness required
            
            # Validation: No negative values
            if any(v.value < 0 for v in br.values):
                 logger.error(f"[GAP 4] Basis Validation Failed for '{br.basis}': Negative values detected.")
                 continue

            ratios = []
            for val in br.values:
                ratios.append({
                    "entity": val.entity,
                    "ratio": val.value / br.total_count
                })
            boa_lookup[br.basis] = ratios

        # 3. Fetch all active services with financials for this FY
        services = db.query(ServiceMaster).filter(
            ServiceMaster.deleted_at == None
        ).options(joinedload(ServiceMaster.financials)).all()

        allocation_records = []

        for s in services:
            financial = next((f for f in s.financials if f.fy == fy), None)
            if not financial:
                continue
                
            gross_amount = financial.budget if allocation_type == "BUDGET" else financial.actuals
            
            if gross_amount == 0:
                continue

            service_type = (s.service_type or "SHARED").upper()
            has_basis = s.allocation_basis and s.allocation_basis in boa_lookup
            
            # --- ALLOCATION DECISION LOGIC ---
            
            # CASE 1 & GUARDED STATE: DEDICATED
            if service_type == "DEDICATED":
                target_ent = s.po_entity or "UNALLOCATED"
                target_col = AllocationService.get_column_name(target_ent, prefix=pfx)
                
                reason = "Allocation skipped - Service Type is DEDICATED" if s.allocation_basis else "Dedicated to PO Entity"
                
                allocation_records.append(NetBudgetAllocation(
                    uid=s.uid,
                    service_type=service_type,
                    allocation_basis=s.allocation_basis,
                    po_entity=target_ent,
                    target_column=target_col,
                    allocation_pct=100.0,
                    allocated_amount=gross_amount,
                    allocation_rule="Dedicated",
                    allocation_type=allocation_type,
                    fy=fy,
                    allocation_reason=reason,
                    basis_name=None
                ))

            # CASE 2: SHARED + BASIS
            elif service_type == "SHARED" and has_basis:
                ratios = boa_lookup[s.allocation_basis]
                total_allocated = 0.0
                
                for i, item in enumerate(ratios):
                    target_ent = item["entity"]
                    target_col = AllocationService.get_column_name(target_ent, prefix=pfx)
                    
                    if i == len(ratios) - 1:
                        amt = gross_amount - total_allocated
                    else:
                        amt = round(gross_amount * item["ratio"], 4) # Increased precision for partial failure prevention
                        total_allocated += amt
                    
                    allocation_records.append(NetBudgetAllocation(
                        uid=s.uid,
                        service_type=service_type,
                        allocation_basis=s.allocation_basis,
                        po_entity=target_ent,
                        target_column=target_col,
                        allocation_pct=item["ratio"] * 100,
                        allocated_amount=amt,
                        allocation_rule="Shared-Basis",
                        allocation_type=allocation_type,
                        fy=fy,
                        allocation_reason=f"Allocated {item['ratio']*100:.2f}% via Basis '{s.allocation_basis}'",
                        basis_name=s.allocation_basis
                    ))

            # CASE 3: SHARED FALLBACK
            else:
                target_ent = s.po_entity or "UNALLOCATED"
                target_col = AllocationService.get_column_name(target_ent, prefix=pfx)
                
                reason = f"Basis '{s.allocation_basis}' not found - falling back to PO Entity" if s.allocation_basis else "Shared service with no Basis - falling back to PO Entity"
                
                allocation_records.append(NetBudgetAllocation(
                    uid=s.uid,
                    service_type=service_type,
                    allocation_basis=s.allocation_basis,
                    po_entity=target_ent,
                    target_column=target_col,
                    allocation_pct=100.0,
                    allocated_amount=gross_amount,
                    allocation_rule="Shared-Fallback",
                    allocation_type=allocation_type,
                    fy=fy,
                    allocation_reason=reason,
                    basis_name=s.allocation_basis if s.allocation_basis else None
                ))

        # ✅ TRANSACTIONAL ENGINE
        try:
            # Atomic clear and repopulate
            db.query(NetBudgetAllocation).filter(
                NetBudgetAllocation.fy == fy,
                NetBudgetAllocation.allocation_type == allocation_type
            ).delete()
            
            if allocation_records:
                db.bulk_save_objects(allocation_records)
            
            db.commit()
            
            # FINAL VALIDATION
            AllocationService.validate_allocations(db, fy, allocation_type)
            
            logger.info(f"[OK] Allocation completed for {fy} ({allocation_type}). {len(allocation_records)} records created.")
            return len(allocation_records)
            
        except Exception as e:
            db.rollback()
            logger.error(f"[FAIL] Transactional allocation failed for {fy}: {str(e)}")
            raise e

    @staticmethod
    def validate_allocations(db: Session, fy: str, allocation_type: str = "BUDGET"):
        """
        Cross-validates that for each UID, Sum(Allocated Amount) == UID Gross Amount.
        """
        allocation_type = allocation_type.upper()
        # Get sums per UID from the new allocation table
        alloc_sums = db.query(
            NetBudgetAllocation.uid,
            func.sum(NetBudgetAllocation.allocated_amount).label("total_alloc")
        ).filter(
            NetBudgetAllocation.fy == fy,
            NetBudgetAllocation.allocation_type == allocation_type
        ).group_by(NetBudgetAllocation.uid).all()
        
        # Get actual gross amounts
        field = FYFinancials.budget if allocation_type == "BUDGET" else FYFinancials.actuals
        results = db.query(
            ServiceMaster.uid,
            field
        ).join(FYFinancials).filter(FYFinancials.fy == fy, ServiceMaster.deleted_at == None).all()
        
        budget_map = {r[0]: r[1] for r in results}
        
        errors = []
        for row in alloc_sums:
            expected = budget_map.get(row.uid, 0.0)
            # Use small epsilon for float comparison
            if abs(row.total_alloc - expected) > 0.05: # Allow slightly more for large sums rounding
                errors.append(f"UID {row.uid}: Expected {expected}, Got {row.total_alloc}")
        
        if errors:
            logger.error(f"[ERR] {allocation_type} Allocation Validation Failed for {fy}:\n" + "\n".join(errors[:10]) + (f"\n...and {len(errors)-10} more" if len(errors) > 10 else ""))
        else:
            logger.info(f"[OK] All {allocation_type} allocations validated successfully for {fy}.")
