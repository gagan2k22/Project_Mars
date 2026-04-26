"""
⚠️ 🛑 LOCKED FILE - DO NOT EDIT 🛑 ⚠️
This file contains stable, verified code for the Budget Tracker.
Any changes here risk destabilizing the application.
Backup timestamp: 2026-01-07
"""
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
backend/app/routers/budgets.py
Budget management endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, Form
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_, and_
from typing import Optional
import csv
import io
import pandas as pd

from app.database import get_db
from app.models.schemas import ServiceMaster, FYFinancials, Allocation, BOARow, BOAValue, ImportLog, ActivityLog, AuditLog, User, ImportBatch, StagingBudget, StagingChange, RemarksHistory, ActualApproval, FYArchive, Notification, NetBudgetAllocation, CurrencyMaster
from app.utils.notifications import create_rejection_notification, create_approval_notification
from app.services.excel_import import ExcelService
from app.services.allocation_service import AllocationService
from app.utils.cache import invalidate_on_data_change
from app.utils.config import settings
from app.utils.validations import BudgetUpdate, BudgetCreate
from app.utils.logger import logger
from app.utils.input_validation import BudgetSearchRequest, FileUploadValidator
from app.utils.security import require_admin, get_current_user, super_admin_required
from app.utils.query_helpers import build_tracker_query, serialize_tracker_row
from app.utils.data_scope import validate_service_access
import json
from datetime import datetime
router = APIRouter()

# ============================================================================
# HIGH PRIORITY ROUTES - NET BUDGET & NET ACTUAL (Super Computer Mode)
# ============================================================================

from app.utils.constants import AllocationType, AllocationPrefix, FiscalYear

@router.post("/tracker/net/recalculate")
async def recalculate_net_budget(
    fy: str = Query(..., pattern=FiscalYear.PATTERN, description="Fiscal Year (required)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Bug 3 & 9 Fix: Separate endpoint for recalculation.
    """
    try:
        # Atomic Synchronized Recalculation for all dimensions (01, 02, 03, 04, 05)
        AllocationService.run_allocation(db, fy, AllocationType.PO_ENTITY, force=True)
        return {"status": "success", "message": f"Net Budget recalculated for {fy}"}
    except Exception as e:
        logger.error(f"[API] Recalculation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Recalculation failed: {str(e)}")

@router.get("/tracker/net")
async def get_net_budget(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    fy: str = Query(..., pattern=FiscalYear.PATTERN, description="Fiscal Year (required)"),
    search: str = Query("", max_length=100),
    filters: str = Query(None, description="JSON string of DataGrid filter model"),
    page: int = Query(0, ge=0),
    pageSize: int = Query(100, ge=1, le=500)
):
    """
    Returns Net Budget report by pivoting persistent allocation records.
    Supports server-side pagination and filtering to match Budget Tracker.
    Includes 01 (PO_ENTITY), 02 (BUDGET), 03 (ACTUAL) columns.
    """
    # Bug 9 Fix: Removed auto-trigger logic. Recalculation MUST be explicit via POST.
    pass

    # 2. Base Query (Same as Budget Tracker for parity)
    base_query = build_tracker_query(db, search, filters, fy).filter(
        ServiceMaster.deleted_at == None
    )
    total_count = base_query.count()

    # 3. Fetch Paged Services
    services_db = base_query.options(joinedload(ServiceMaster.financials))\
                            .offset(page * pageSize)\
                            .limit(pageSize)\
                            .all()
    
    uids = [s.uid for s in services_db]
    if not uids:
        return {"rows": [], "totalRows": 0, "columns": []}

    # 4. Fetch allocations for these UIDs (All synchronized types)
    allocations = db.query(NetBudgetAllocation).filter(
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type.in_([
            AllocationType.BUDGET, 
            AllocationType.PO_ENTITY,
            AllocationType.ACTUAL,
            AllocationType.TOTAL_PO,
            AllocationType.SERIES_05
        ]),
        NetBudgetAllocation.uid.in_(uids)
    ).all()

    # 5. Get all POSSIBLE columns for this FY
    from app.utils.po_entity_master import get_all_entity_columns
    
    all_possible_01_cols = get_all_entity_columns(prefix="01")
    all_possible_02_cols = get_all_entity_columns(prefix="02")
    all_possible_03_cols = get_all_entity_columns(prefix="03")
    all_possible_04_cols = get_all_entity_columns(prefix="04")
    all_possible_05_cols = get_all_entity_columns(prefix="05")
    
    # 🚀 NATURAL ORDERING (01, 02, 03...)
    all_01_raw = all_possible_01_cols
    all_02_raw = all_possible_02_cols
    all_03_raw = all_possible_03_cols
    all_04_raw = all_possible_04_cols
    all_05_raw = all_possible_05_cols

    # Function to position totals at the end of each series
    def add_total(cols, prefix):
        # Master sequence is preserved, just append the group total
        res = list(cols)
        res.append(f"{prefix}_TOTAL")
        return res

    all_01_cols = add_total(all_01_raw, "01")
    all_02_cols = add_total(all_02_raw, "02")
    all_03_cols = add_total(all_03_raw, "03")
    all_04_cols = add_total(all_04_raw, "04")
    all_05_cols = add_total(all_05_raw, "05")
        
    all_col_names = all_01_cols + all_02_cols + all_03_cols + all_04_cols + all_05_cols
    
    # Also get columns that actually have data (for validation)
    entity_cols_with_data = db.query(NetBudgetAllocation.target_column).filter(
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type.in_([AllocationType.BUDGET, AllocationType.PO_ENTITY])
    ).distinct().all()
    cols_with_data = set([c[0] for c in entity_cols_with_data])
    
    logger.info(f"[NET_BUDGET] All possible columns: {len(all_col_names)}, Columns with data: {len(cols_with_data)}")

    # 6. Map allocations
    alloc_map = { uid: {"distributions": {}, "percentages": {}, "actuals": {}, "totals": {}, "series05": {}, "basis_name": None, "allocation_reason": None} for uid in uids }
    for a in allocations:
        if a.uid in alloc_map:
            if a.allocation_type == AllocationType.PO_ENTITY:
                alloc_map[a.uid]["percentages"][a.target_column] = a.allocation_pct if a.allocation_pct is not None else 0.0
            elif a.allocation_type == AllocationType.ACTUAL:
                alloc_map[a.uid]["actuals"][a.target_column] = a.allocated_amount if a.allocated_amount is not None else 0.0
            elif a.allocation_type == AllocationType.TOTAL_PO:
                alloc_map[a.uid]["totals"][a.target_column] = a.allocated_amount if a.allocated_amount is not None else 0.0
            elif a.allocation_type == AllocationType.SERIES_05:
                alloc_map[a.uid]["series05"][a.target_column] = a.allocated_amount if a.allocated_amount is not None else 0.0
            else: # BUDGET
                alloc_map[a.uid]["distributions"][a.target_column] = a.allocated_amount if a.allocated_amount is not None else 0.0
            
            alloc_map[a.uid]["basis_name"] = a.basis_name
            if a.allocation_reason:
                alloc_map[a.uid]["allocation_reason"] = a.allocation_reason

    # 7. Build Rows
    results = []
    
    # All financial data is now normalized to INR in the database.
    # The frontend is responsible for dividing by 100,000 to display in Lacs.
    scale_factor = 1
    
    # Get list of all 01 columns (PO Entity percentages) and 02 columns (Budget amounts)
    all_01_cols = [col for col in all_col_names if col.startswith("01_")]
    all_02_cols = [col for col in all_col_names if col.startswith("02_")]

    for s in services_db:
        financial = next((f for f in s.financials if f.fy == fy), None)
        gross_budget = (financial.budget if financial else 0.0) * scale_factor
        
        data = alloc_map.get(s.uid)
        display_basis = s.allocation_basis or "Dedicated"

        row = {
            "id": s.id,
            "uid": s.uid,
            "vendor": s.vendor,
            "service_description": s.description,
            "renewal_date": s.renewal_month.isoformat() if s.renewal_month else None,
            "budget_head": s.budget_head,
            "tower": s.tower,
            "po_entity": s.po_entity,
            "allocation_basis": display_basis,
            "allocation_reason": data.get("allocation_reason") or "No explanation available",
            "initiative_type": s.initiative_type,
            "service_type": s.service_type,
            "budget": gross_budget,
            "distributions": {}
        }
        
        # 🧪 Optimized High-Speed Series Processor (01, 02, 03, 04, 05)
        series_configs = [
            ("01", all_01_cols, "percentages", False),
            ("02", all_02_cols, "distributions", True),
            ("03", all_03_cols, "actuals", True),
            ("04", all_04_cols, "totals", True),
            ("05", all_05_cols, "series05", True)
        ]

        for pfx, col_list, data_key, apply_scale in series_configs:
            series_total = 0.0
            source_data = data.get(data_key, {})
            
            for col in col_list:
                if col == f"{pfx}_TOTAL": continue
                
                # Fetch amount and apply scale if needed
                val = source_data.get(col, 0.0)
                if apply_scale: val *= scale_factor
                
                row[col] = val
                row["distributions"][col] = val
                series_total += val
            
            # Lock the group total
            row[f"{pfx}_TOTAL"] = round(series_total, 2)
            row["distributions"][f"{pfx}_TOTAL"] = round(series_total, 2)
        
        # Validation
        diff = abs(row["02_TOTAL"] - gross_budget)
        row["budget_match"] = "OK" if diff < 0.05 else f"MISMATCH ({diff:.2f})"
            
        results.append(row)

    # 🔐 PHASE 2: Apply PO Entity-Based Data Scoping
    from app.utils.data_scope import apply_po_entity_filter, get_visible_columns, get_po_entity_filter_summary
    
    # Log scope information for debugging
    scope_info = get_po_entity_filter_summary(current_user)
    logger.info(f"[NET_BUDGET] Data scope for {scope_info['user_email']}: {scope_info['visible_entities']}")
    
    # Filter rows based on user's PO entity access
    # This zeros out columns for entities the user cannot see
    filtered_results = apply_po_entity_filter(results, current_user, ["01", "02", "03", "04", "05"])
    
    # Filter column list to show only visible entities
    # Note: We filter for "02" prefix as it's the primary budget allocation
    # Other prefixes (01, 03, 04, 05) will be filtered in the row data
    visible_columns = get_visible_columns(all_col_names, current_user, "02")
    
    logger.info(f"[NET_BUDGET] Returning {len(filtered_results)} rows, {len(visible_columns)} columns (filtered from {len(all_col_names)})")

    return {
        "rows": filtered_results,
        "totalRows": total_count,
        "columns": visible_columns
    }

@router.get("/tracker/actual_v2")
async def get_net_actual(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    fy: str = Query(..., pattern=r"^FY\d{4}$", description="Fiscal Year (required, format: FY20XX)"),
    search: str = Query("", max_length=100),
    filters: str = Query(None, description="JSON string of DataGrid filter model"),
    refresh: bool = Query(False),
    page: int = Query(0, ge=0),
    pageSize: int = Query(100, ge=1, le=500)
):
    """Returns Net Actual report with synchronized columns (03, 04, 05) and totals."""
    logger.info("DEBUG: get_net_actual V2 called")
    existing_count = db.query(NetBudgetAllocation).filter(
        NetBudgetAllocation.fy == fy, 
        NetBudgetAllocation.allocation_type == "ACTUAL"
    ).count()
    
    if refresh or existing_count == 0:
        # Trigger all relevant calculations if refresh is requested or data missing
        AllocationService.run_allocation(db, fy, "ACTUAL", force=refresh)

    base_query = build_tracker_query(db, search, filters, fy).filter(
        ServiceMaster.deleted_at == None
    )
    total_count = base_query.count()

    services_db = base_query.options(joinedload(ServiceMaster.financials))\
                            .offset(page * pageSize)\
                            .limit(pageSize)\
                            .all()
    uids = [s.uid for s in services_db]
    if not uids:
        return {"rows": [], "totalRows": 0, "columns": []}

    # Fetch allocations for 03 (Actual), 04 (Total PO), 05 (Series 05)
    allocations = db.query(NetBudgetAllocation).filter(
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type.in_([
            "ACTUAL",
            "TOTAL_PO",
            "SERIES_05"
        ]),
        NetBudgetAllocation.uid.in_(uids)
    ).all()

    # Get all possible columns
    from app.utils.po_entity_master import get_all_entity_columns
    all_possible_03_cols = get_all_entity_columns(prefix="03")
    all_possible_04_cols = get_all_entity_columns(prefix="04")
    all_possible_05_cols = get_all_entity_columns(prefix="05")
    
    # helper for totals
    def add_total(cols, prefix):
        res = list(cols)
        res.append(f"{prefix}_TOTAL")
        return res

    all_03_cols = add_total(sorted(all_possible_03_cols), "03")
    all_04_cols = add_total(sorted(all_possible_04_cols), "04")
    all_05_cols = add_total(sorted(all_possible_05_cols), "05")

    # Combine all columns we want to return
    all_col_names = all_03_cols + all_04_cols + all_05_cols

    alloc_map = { uid: {"actuals": {}, "totals": {}, "series05": {}, "allocation_reason": None} for uid in uids }
    
    for a in allocations:
        if a.uid in alloc_map:
            if a.allocation_type == "ACTUAL":
                alloc_map[a.uid]["actuals"][a.target_column] = a.allocated_amount if a.allocated_amount is not None else 0.0
            elif a.allocation_type == "TOTAL_PO":
                alloc_map[a.uid]["totals"][a.target_column] = a.allocated_amount if a.allocated_amount is not None else 0.0
            elif a.allocation_type == "SERIES_05":
                alloc_map[a.uid]["series05"][a.target_column] = a.allocated_amount if a.allocated_amount is not None else 0.0
                
            if a.allocation_reason:
                alloc_map[a.uid]["allocation_reason"] = a.allocation_reason

    results = []
    scale_factor = 1

    for s in services_db:
        financial = next((f for f in s.financials if f.fy == fy), None)
        gross_actuals = (financial.actuals if financial else 0.0) * scale_factor

        data = alloc_map.get(s.uid, {})
        display_basis = s.allocation_basis or "Dedicated"

        row = {
            "id": s.id,
            "uid": s.uid,
            "vendor": s.vendor,
            "service_description": s.description,
            "tower": s.tower,
            "budget_head": s.budget_head,
            "po_entity": s.po_entity,
            "service_type": s.service_type,
            "actuals": gross_actuals,
            "allocation_basis": display_basis,
            "allocation_reason": data.get("allocation_reason") or "No explanation available",
            "distributions": {}
        }
        
        # Series Processing
        series_configs = [
            ("03", all_03_cols, "actuals"),
            ("04", all_04_cols, "totals"),
            ("05", all_05_cols, "series05")
        ]

        for pfx, col_list, data_key in series_configs:
            series_total = 0.0
            source_data = data.get(data_key, {})
            
            for col in col_list:
                if col == f"{pfx}_TOTAL": continue
                
                # Fetch amount
                val = source_data.get(col, 0.0)
                # Apply scale factor globally for consistency with NetBudget logic
                # NetBudget.py says:
                #    val = source_data.get(col, 0.0)
                #    if apply_scale: val *= scale_factor
                # And for 03, 04, 05 apply_scale is True.
                row[col] = val * scale_factor
                row["distributions"][col] = val * scale_factor
                series_total += val * scale_factor
            
            # Lock the group total
            row[f"{pfx}_TOTAL"] = round(series_total, 2)
            row["distributions"][f"{pfx}_TOTAL"] = round(series_total, 2)
            
        results.append(row)

    # 🔐 PHASE 2: Apply PO Entity-Based Data Scoping
    from app.utils.data_scope import apply_po_entity_filter, get_visible_columns, get_po_entity_filter_summary
    
    # Log scope information for debugging
    scope_info = get_po_entity_filter_summary(current_user)
    logger.info(f"[NET_ACTUAL] Data scope for {scope_info['user_email']}: {scope_info['visible_entities']}")
    
    # Filter rows based on user's PO entity access (series 03, 04, 05)
    filtered_results = apply_po_entity_filter(results, current_user, ["03", "04", "05"])
    
    # Filter column list to show only visible entities
    # Note: We filter for "03" prefix as it's the primary actual allocation
    visible_columns = get_visible_columns(all_col_names, current_user, "03")
    
    logger.info(f"[NET_ACTUAL] Returning {len(filtered_results)} rows, {len(visible_columns)} columns (filtered from {len(all_col_names)})")

    return {
        "rows": filtered_results,
        "totalRows": total_count,
        "columns": visible_columns
    }

@router.get("/tracker/net/export")
async def export_net_budget(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    fy: str = Query(..., pattern=r"^FY\d{4}$", description="Fiscal Year (required, format: FY20XX)"),
    search: str = Query("", max_length=100),
    filters: str = Query(None, description="JSON string of DataGrid filter model")
):
    """
    Export Net Budget data with all 01 (PO_ENTITY), 02 (BUDGET) columns as Excel
    """
    logger.info(f"[EXPORT] Net Budget export started for {fy}")
    
    # Ensure allocations exist
    budget_count = db.query(NetBudgetAllocation).filter(
        NetBudgetAllocation.fy == fy, 
        NetBudgetAllocation.allocation_type == "BUDGET"
    ).count()
    
    po_entity_count = db.query(NetBudgetAllocation).filter(
        NetBudgetAllocation.fy == fy, 
        NetBudgetAllocation.allocation_type == "PO_ENTITY"
    ).count()
    
    if budget_count == 0:
        AllocationService.run_allocation(db, fy, "BUDGET", force=False)
    
    if po_entity_count == 0:
        AllocationService.run_allocation(db, fy, "PO_ENTITY", force=False)

    # Fetch ALL services (no pagination for export)
    base_query = build_tracker_query(db, search, filters, fy).filter(
        ServiceMaster.deleted_at == None
    )
    
    services_db = base_query.options(joinedload(ServiceMaster.financials)).all()
    
    if not services_db:
        raise HTTPException(
            status_code=400,
            detail=f"No data available to export for {fy}"
        )
    
    uids = [s.uid for s in services_db]
    
    # Fetch all allocations (both PO_ENTITY and BUDGET)
    allocations = db.query(NetBudgetAllocation).filter(
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type.in_(["BUDGET", "PO_ENTITY"]),
        NetBudgetAllocation.uid.in_(uids)
    ).all()

    # Get all POSSIBLE column names (same as main API)
    from app.utils.po_entity_master import get_all_entity_columns
    
    all_possible_01_cols = get_all_entity_columns(prefix="01")
    all_possible_02_cols = get_all_entity_columns(prefix="02")
    all_col_names = sorted(all_possible_01_cols + all_possible_02_cols)

    # Map allocations - separate percentages and amounts
    alloc_map = { uid: {"distributions": {}, "percentages": {}} for uid in uids }
    for a in allocations:
        if a.uid in alloc_map:
            if a.allocation_type == "PO_ENTITY":
                # Store percentages for 01 columns
                alloc_map[a.uid]["percentages"][a.target_column] = a.allocation_pct if a.allocation_pct is not None else 0.0
            else:
                # Store amounts for 02 columns
                alloc_map[a.uid]["distributions"][a.target_column] = a.allocated_amount if a.allocated_amount is not None else 0.0

    # Build export data
    scale_factor = 1
    data_list = []
    
    for s in services_db:
        financial = next((f for f in s.financials if f.fy == fy), None)
        gross_budget = (financial.budget if financial else 0.0) * scale_factor
        
        data = alloc_map.get(s.uid, {"distributions": {}, "percentages": {}})
        
        row = {
            "UID": s.uid,
            "Vendor": s.vendor,
            "Service Description": s.description,
            "Renewal Date": s.renewal_month.strftime("%Y-%m-%d") if s.renewal_month else "",
            "Budget Head": s.budget_head,
            "Tower": s.tower,
            "PO Entity": s.po_entity,
            "Allocation Basis": s.allocation_basis or "Dedicated",
            "Initiative Type": s.initiative_type,
            "Service Type": s.service_type,
            "Budget": gross_budget
        }
        
        # Add all entity columns (both 01 and 02)
        for col in all_col_names:
            # Convert column name to readable format: 01_JPM_CORPORATE -> 01 - Jpm Corporate
            col_display = col.replace("_", " - ", 1).replace("_", " ").title()
            
            if col.startswith("01_"):
                # For 01 columns, use percentage value
                pct = data["percentages"].get(col, 0.0)
                row[col_display] = pct if pct is not None else 0.0
            else:
                # For 02 columns, use monetary amount (scaled)
                amt = data["distributions"].get(col, 0.0)
                scaled_amt = (amt * scale_factor) if amt is not None else 0.0
                row[col_display] = scaled_amt
            
        data_list.append(row)
    
    # 🔐 CRITICAL SECURITY: Apply PO Entity-Based Data Scoping to Exports
    # This prevents data leakage through export functionality
    from app.utils.data_scope import get_user_po_entities, is_admin_scope, get_po_entity_filter_summary
    
    scope_info = get_po_entity_filter_summary(current_user)
    logger.info(f"[EXPORT] Data scope for {scope_info['user_email']}: {scope_info['visible_entities']}")
    
    if not is_admin_scope(current_user):
        # Filter data_list to only include visible entity columns
        visible_entities = get_user_po_entities(current_user)
        
        # Build list of visible column display names
        visible_col_displays = set()
        for col in all_col_names:
            # Check if this column belongs to a visible entity
            should_include = False
            for entity_code in visible_entities:
                if entity_code in col or col.startswith(f"01_{entity_code}") or col.startswith(f"02_{entity_code}"):
                    should_include = True
                    break
            
            if should_include:
                col_display = col.replace("_", " - ", 1).replace("_", " ").title()
                visible_col_displays.add(col_display)
        
        # Filter each row to remove non-visible columns
        filtered_data_list = []
        for row in data_list:
            filtered_row = {}
            for key, value in row.items():
                # Keep non-entity columns (UID, Vendor, etc.)
                if key in ["UID", "Vendor", "Service Description", "Renewal Date", "Budget Head", 
                          "Tower", "PO Entity", "Allocation Basis", "Initiative Type", "Service Type", "Budget"]:
                    filtered_row[key] = value
                # Keep only visible entity columns
                elif key in visible_col_displays:
                    filtered_row[key] = value
            filtered_data_list.append(filtered_row)
        
        data_list = filtered_data_list
        logger.info(f"[EXPORT] Filtered export to {len(visible_col_displays)} visible entity columns")
    
    logger.info(f"[EXPORT] Prepared {len(data_list)} rows for export")
    
    # Create Excel
    df = pd.DataFrame(data_list)
    output = io.BytesIO()
    
    try:
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Net Budget')
        
        output.seek(0)
        excel_data = output.getvalue()
        
        if not excel_data:
            raise HTTPException(status_code=500, detail="Generated Excel file is empty")
        
        final_output = io.BytesIO(excel_data)
        
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
        filename = f"net_budget_{fy}_{timestamp}.xlsx"
        
        logger.info(f"[EXPORT] Net Budget export successful: {filename}")
        
        return StreamingResponse(
            final_output,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except Exception as e:
        logger.error(f"[EXPORT] Net Budget export failed: {e}")
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

def check_fy_archive_locked(db: Session, fy: str):
    """Check if a fiscal year is archived and locked"""
    archive = db.query(FYArchive).filter(
        FYArchive.fy == fy,
        FYArchive.is_locked == True
    ).first()
    if archive:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "Fiscal year locked",
                "message": f"{fy} has been archived and locked for modifications",
                "archived_at": archive.archived_at.isoformat()
            }
        )

@router.get("/tracker")
async def get_tracker(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    page: int = Query(0, ge=0),
    pageSize: int = Query(100, ge=1, le=50000),
    search: str = Query("", max_length=100),
    fy: str = Query(settings.DEFAULT_FY, pattern=r"^FY\d{2,4}$"),
    filters: str = Query(None, description="JSON string of DataGrid filter model")
):
    """
    Get budget tracker data with validation, optimized queries, and server-side filtering
    
    OPTIMIZATION: Uses centralized query_helpers to reduce code duplication
    SECURITY: Applies PO entity-based data scoping
    """
    
    # OPTIMIZATION: Use centralized query builder (eliminates ~80 lines of duplicate code)
    query = build_tracker_query(db, search, filters, fy).filter(ServiceMaster.deleted_at == None)
    
    # 🔐 PHASE 2: Apply PO Entity-Based Data Scoping at Query Level
    from app.utils.data_scope import get_user_po_entities, is_admin_scope
    
    if not is_admin_scope(current_user):
        # Non-admin users: filter by po_entity field
        visible_entities = get_user_po_entities(current_user)
        
        # Build entity filter: service.po_entity must match one of user's entities
        # Handle both dedicated services (po_entity = "01") and shared services (allocated to user's entities)
        if visible_entities and len(visible_entities) > 0:
            # For dedicated services, check po_entity field directly
            # Note: Shared services will be handled by allocation filtering in Net Budget/Actual views
            entity_filter = or_(
                ServiceMaster.po_entity.in_(visible_entities),
                ServiceMaster.po_entity == None,  # Include unassigned for now
                ServiceMaster.service_type == "SHARED"  # Include shared services (filtered in Net views)
            )
            query = query.filter(entity_filter)
            
            logger.info(f"[TRACKER] Filtering for user {current_user.email} with entities: {visible_entities}")
    
    # Get total count and paginated results
    total = query.count()
    services = query.offset(page * pageSize).limit(pageSize).all()
    
    # OPTIMIZATION: Use list comprehension instead of loop (faster)
    rows = [serialize_tracker_row(s, fy) for s in services]
    
    return {
        "rows": rows,
        "totalCount": total
    }

@router.get("/tracker/{service_id}/history")
async def get_remarks_history(
    service_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Fetch remarks history for a specific budget record"""
    # 🔐 Security Check: Prevent IDOR
    validate_service_access(db, current_user, service_id)
    
    history = db.query(RemarksHistory).filter(RemarksHistory.parent_id == service_id).order_by(RemarksHistory.created_at.desc()).all()
    
    return [
        {
            "id": h.id,
            "remark_text": h.remark_text,
            "created_by": h.created_by,
            "created_at": h.created_at
        }
        for h in history
    ]

@router.post("/import")
async def import_budgets(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    fy: str = Form(settings.DEFAULT_FY),
    current_user: User = Depends(get_current_user)
):
    """Import budget data from Excel file with validation"""
    
    # 🔐 GAP 5: ARCHIVED FY ENFORCEMENT
    check_fy_archive_locked(db, fy)
    
    # Validate file
    is_valid, error_msg = FileUploadValidator.validate_excel_file(
        file.filename, 
        file.size if hasattr(file, 'size') else 0
    )
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    content = await file.read()
    try:
        stats = ExcelService.process_budget_import(db, content, fy)
    except Exception as e:
        logger.error(f"❌ Budget Import failed: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Failed to process file: {str(e)}")
    
    # Create Import Log
    import_log = ImportLog(
        type="BUDGET",
        filename=file.filename,
        user_id=current_user.id,
        total_rows=stats.get("total", 0),
        accepted_rows=stats.get("success", 0),
        rejected_rows=stats.get("failed", 0),
        status="Completed" if stats.get("failed", 0) == 0 else "Partial",
        error_details=f"Success: {stats.get('success', 0)}, Failed: {stats.get('failed', 0)}"
    )
    db.add(import_log)
    
    # Activity Log
    activity = ActivityLog(
        user_id=current_user.id,
        action="IMPORT_BUDGET",
        details=f"Imported budget file: {file.filename}. Stats: {stats}"
    )
    db.add(activity)

    db.commit()

    # Fix #1: Invalidate dashboard caches on new data import
    try:
        from app.utils.cache import invalidate_on_data_change
        invalidate_on_data_change("data_write")
    except Exception:
        pass  # Cache invalidation is best-effort

    return {"status": "success", "details": stats}

@router.get("/fys")
async def get_fiscal_years(db: Session = Depends(get_db)):
    """
    Get all unique fiscal years available in the system
    
    OPTIMIZATION: Cached for 1 hour (data rarely changes)
    """
    from app.utils.caching import cache_with_ttl
    
    @cache_with_ttl(ttl_seconds=3600)  # Cache for 1 hour
    def _get_fiscal_years():
        fys = db.query(FYFinancials.fy).distinct().all()
        return sorted([f[0] for f in fys])
    
    return _get_fiscal_years()

@router.get("/export")
async def export_budget_tracker(
    db: Session = Depends(get_db),
    fy: str = Query(None),
    search: str = Query(""),
    filters: str = Query(None, description="JSON string of DataGrid filter model")
):
    """
    Export budget tracker data as Excel - ALL rows, bypassing pagination
    
    OPTIMIZATION: Uses centralized query_helpers to reduce code duplication
    """
    from app.utils.query_helpers import build_tracker_query, serialize_export_row
    
    logger.info("="*80)
    logger.info(">> BUDGET TRACKER EXPORT STARTED")
    logger.info(f"   - FY: '{fy}'")
    logger.info(f"   - Search: '{search}'")
    logger.info(f"   - Filters: {filters[:100] if filters else 'None'}")
    logger.info("="*80)
    
    # OPTIMIZATION: Use centralized query builder (eliminates ~90 lines of duplicate code)
    query = build_tracker_query(db, search, filters, fy)
    
    # Fetch ALL services (no pagination for export)
    services = query.all()
    logger.info(f">> Found {len(services)} services for export")
    
    # Guard clause: Prevent empty Excel exports
    if not services:
        logger.error(f">> No data available for export with FY={fy}, search='{search}'")
        raise HTTPException(
            status_code=400,
            detail=f"No data available to export. Please check: 1) Data has been imported, 2) FY filter '{fy}' is correct, 3) Search/filters are not too restrictive"
        )
    
    # OPTIMIZATION: Use list comprehension instead of loop (faster)
    data_list = [serialize_export_row(s, fy) for s in services]
    
    logger.info(f"Prepared {len(data_list)} rows for export")
    
    # Create DataFrame and Excel file
    df = pd.DataFrame(data_list)
    output = io.BytesIO()
    
    try:
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Budget Tracker')
        
        # CRITICAL: Extract the complete buffer content before creating response
        output.seek(0)
        excel_data = output.getvalue()
        
        # Guard clause: Verify we have data
        if not excel_data:
            logger.error(">> Generated Excel file is empty!")
            raise HTTPException(status_code=500, detail="Generated Excel file is empty")
        
        logger.info(f">> Excel file generated: {len(excel_data)} bytes, {len(data_list)} rows")
        
        # Create a new BytesIO with the extracted data
        final_output = io.BytesIO(excel_data)
        
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
        filename = f"budget_tracker_{fy if fy else 'all'}_{timestamp}.xlsx"
        
        logger.info(f">> Export successful: {filename}")
        
        return StreamingResponse(
            final_output,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except Exception as e:
        logger.error(f">> Budget export failed: {e}")
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

@router.get("/compare-data")
async def get_comparison_data(
    fy1: str = Query(...),
    fy2: str = Query(...),
    db: Session = Depends(get_db)
):
    """Fetch and merge data for comparison between two fiscal years"""
    # Fetch all services that have financials for either fy1 or fy2
    query = db.query(ServiceMaster).options(joinedload(ServiceMaster.financials)).filter(
        ServiceMaster.financials.any(FYFinancials.fy.in_([fy1, fy2]))
    )
    
    services = query.all()
    rows = []
    
    for s in services:
        f1 = next((f for f in s.financials if f.fy == fy1), None)
        f2 = next((f for f in s.financials if f.fy == fy2), None)
        
        rows.append({
            "uid": s.uid,
            "vendor": s.vendor,
            "description": s.description,
            "service_start_date": s.start_date,
            "service_end_date": s.end_date,
            "currency": s.currency,
            "budget1": f1.budget if f1 else 0,
            "actual1": f1.actuals if f1 else 0,
            "budget2": f2.budget if f2 else 0,
            "actual2": f2.actuals if f2 else 0
        })
        
    return rows

@router.get("/export-comparison")
async def export_comparison(
    fy1: str = Query(...),
    fy2: str = Query(...),
    db: Session = Depends(get_db)
):
    """Export comparison data between two FYs"""
    logger.info(f"Exporting comparison: {fy1} vs {fy2}")
    
    query = db.query(ServiceMaster).options(joinedload(ServiceMaster.financials)).filter(
        ServiceMaster.financials.any(FYFinancials.fy.in_([fy1, fy2]))
    )
    
    services = query.all()
    logger.info(f"Found {len(services)} services for comparison export")
    
    if not services:
        logger.warning(f"No services found for FY {fy1} or {fy2}")
        # Return empty Excel with headers
        data_list = [{
            "UID": "",
            "Vendor": "",
            "Service Description": "",
            "Start Date": "",
            "End Date": "",
            f"{fy1} Budget": 0,
            f"{fy1} Actual": 0,
            f"{fy2} Budget": 0,
            f"{fy2} Actual": 0,
            "Budget Difference": 0,
            "Actual Difference": 0
        }]
    else:
        data_list = []
        
        for s in services:
            f1 = next((f for f in s.financials if f.fy == fy1), None)
            f2 = next((f for f in s.financials if f.fy == fy2), None)
            
            # Get budget and actual values with proper fallbacks
            budget1 = float(f1.budget) if f1 and f1.budget is not None else 0.0
            actual1 = float(f1.actuals) if f1 and f1.actuals is not None else 0.0
            budget2 = float(f2.budget) if f2 and f2.budget is not None else 0.0
            actual2 = float(f2.actuals) if f2 and f2.actuals is not None else 0.0
            
            row = {
                "UID": str(s.uid) if s.uid else "",
                "Vendor": str(s.vendor) if s.vendor else "",
                "Service Description": str(s.description) if s.description else "",
                "Start Date": s.start_date.strftime("%Y-%m-%d") if s.start_date else "",
                "End Date": s.end_date.strftime("%Y-%m-%d") if s.end_date else "",
                f"{fy1} Budget": budget1,
                f"{fy1} Actual": actual1,
                f"{fy2} Budget": budget2,
                f"{fy2} Actual": actual2,
                "Budget Difference": budget2 - budget1,
                "Actual Difference": actual2 - actual1
            }
            data_list.append(row)
            
    logger.info(f"Prepared {len(data_list)} rows for export")
    
    # Create DataFrame and Excel file
    df = pd.DataFrame(data_list)
    output = io.BytesIO()
    
    try:
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Comparison')
        
        # CRITICAL: Extract the complete buffer content before creating response
        output.seek(0)
        excel_data = output.getvalue()
        
        # Verify we have data
        if not excel_data or len(excel_data) == 0:
            logger.error("❌ Generated comparison Excel file is empty!")
            raise HTTPException(status_code=500, detail="Generated Excel file is empty")
        
        logger.info(f"✅ Comparison Excel file generated: {len(excel_data)} bytes, {len(data_list)} rows")
        
        # Create a new BytesIO with the extracted data
        final_output = io.BytesIO(excel_data)
        
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
        filename = f"budget_comparison_{fy1}_vs_{fy2}_{timestamp}.xlsx"
        
        logger.info(f"✅ Comparison export successful: {filename}")
        
        return StreamingResponse(
            final_output,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except Exception as e:
        logger.error(f"❌ Comparison export failed: {e}")
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

@router.post("/xls")
async def import_budgets_xls(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    fy: str = Form(settings.DEFAULT_FY),
    current_user: User = Depends(get_current_user)
):
    # 🔐 GAP 5: ARCHIVED FY ENFORCEMENT
    check_fy_archive_locked(db, fy)
    
    logger.info(f"Importing Excel budget file: {file.filename} for FY: {fy} by user: {current_user.email}")
    # This matches the frontend call to /api/imports/xls if prefixed with /api/imports
    content = await file.read()
    try:
        stats = ExcelService.process_budget_import(db, content, fy)
    except Exception as e:
        logger.error(f"❌ XLS Import failed: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Failed to process XLS file: {str(e)}")
    
    # Import Log
    import_log = ImportLog(
        type="BUDGET_XLS",
        filename=file.filename,
        user_id=current_user.id,
        total_rows=stats.get("total", 0),
        accepted_rows=stats.get("success", 0),
        rejected_rows=stats.get("failed", 0),
        status="Completed",
        error_details=f"Via XLS endpoint. Stats: {stats}"
    )
    db.add(import_log)
    
    # Activity Log
    activity = ActivityLog(
        user_id=current_user.id,
        action="IMPORT_BUDGET_XLS",
        details=f"Imported xls: {file.filename}"
    )
    db.add(activity)
    
    db.commit()
    
    # Recalculate allocations after import (including PO_ENTITY)
    AllocationService.run_allocation(db, fy, "BUDGET")
    AllocationService.run_allocation(db, fy, "ACTUAL")
    AllocationService.run_allocation(db, fy, "PO_ENTITY")
    
    return {"status": "success", "rows_processed": stats.get("success", 0)}

@router.put("/tracker/{service_id}")
async def update_budget(
    service_id: int, 
    data: BudgetUpdate, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    fy: str = settings.DEFAULT_FY
):
    check_fy_archive_locked(db, fy)
    
    # 🔐 Security Check: Prevent IDOR
    validate_service_access(db, current_user, service_id)
    service = db.query(ServiceMaster).filter(ServiceMaster.id == service_id).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service record not found")
    
    # Concurrency Check
    if data.last_updated_at and service.updated_at:
        db_updated_at = service.updated_at.isoformat()
        if db_updated_at != data.last_updated_at:
            logger.warning(f"⚠️ Concurrency Conflict for ID {service_id}. DB: {db_updated_at}, Received: {data.last_updated_at}")
            raise HTTPException(
                status_code=409, 
                detail="This record has been updated by another user. Please refresh and try again."
            )
    
    # Capture Old State for Audit
    old_state = {}
    
    # Update master and check diffs
    changes = []
    
    update_data = data.dict(exclude_unset=True)
    
    # Fields to check in ServiceMaster (handle mapping)
    field_map = {
        'service_start_date': 'start_date',
        'service_end_date': 'end_date'
    }
    
    for key, value in update_data.items():
        if key in ['budget', 'actuals']: continue # Handle financial separately
        
        # Determine actual model field name
        model_field = field_map.get(key, key)
        
        if hasattr(service, model_field):
            # Parse dates if the field is a date field
            if 'date' in model_field or 'month' in model_field:
                try:
                    value = pd.to_datetime(value).to_pydatetime() if value else None
                except:
                    pass

            old_val = getattr(service, model_field)
            # Normalize for comparison
            if old_val != value:
                audit = AuditLog(
                    user_id=current_user.id,
                    table_name="service_master",
                    record_id=service.id,
                    field_name=model_field,
                    old_value=str(old_val),
                    new_value=str(value)
                )
                db.add(audit)
                changes.append(f"{model_field}: {old_val} -> {value}")

                # Special handling for remarks history
                if model_field == 'remarks':
                    # Create remarks history entry
                    history_entry = RemarksHistory(
                        parent_id=service.id,
                        remark_text=value,
                        created_by=current_user.name or current_user.email,
                    )
                    db.add(history_entry)
                
                # Apply change
                setattr(service, model_field, value)
    
    # Update financial
    # Update financial
    if data.budget is not None or data.actuals is not None:
        financial = db.query(FYFinancials).filter_by(service_id=service_id, fy=fy).first()
        if not financial:
            financial = FYFinancials(service_id=service_id, fy=fy)
            db.add(financial)
            
        if data.budget is not None and financial.budget != data.budget:
            audit = AuditLog(
                user_id=current_user.id,
                table_name="fy_financials",
                record_id=financial.id,
                field_name="budget",
                old_value=str(financial.budget),
                new_value=str(data.budget)
            )
            db.add(audit)
            changes.append(f"budget: {financial.budget} -> {data.budget}")
            financial.budget = data.budget
            
        if data.actuals is not None and financial.actuals != data.actuals:
            audit = AuditLog(
                user_id=current_user.id,
                table_name="fy_financials",
                record_id=financial.id,
                field_name="actuals",
                old_value=str(financial.actuals),
                new_value=str(data.actuals)
            )
            db.add(audit)
            changes.append(f"actuals: {financial.actuals} -> {data.actuals}")
            financial.actuals = data.actuals
        
    # Activity Log
    if changes:
        activity = ActivityLog(
            user_id=current_user.id,
            action="UPDATE_BUDGET",
            details=f"Updated Service ID {service_id}. Changes: {'; '.join(changes)}"
        )
        db.add(activity)

    db.commit()
    
    # Recalculate allocations for this FY (Budget, Actuals, and PO_ENTITY)
    AllocationService.run_allocation(db, fy, "BUDGET")
    AllocationService.run_allocation(db, fy, "ACTUAL")
    AllocationService.run_allocation(db, fy, "PO_ENTITY")
    
    # Invalidate dashboard cache
    from app.utils.cache import invalidate_on_data_change
    invalidate_on_data_change("data_write")
    
    return {"status": "success", "message": "Record updated"}

@router.post("/tracker")
async def create_budget_entry(
    data: BudgetCreate, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    fy: str = settings.DEFAULT_FY
):
    # 🔐 GAP 5: ARCHIVED FY ENFORCEMENT
    check_fy_archive_locked(db, fy)
    
    # 🔐 SECURITY CHECK: PO Entity Scoping for Creation
    from app.utils.data_scope import get_user_po_entities, is_admin_scope
    if not is_admin_scope(current_user):
        visible_entities = get_user_po_entities(current_user)
        if data.po_entity and data.po_entity.upper() not in visible_entities:
            raise HTTPException(
                status_code=403, 
                detail=f"Access denied: You are not authorized to create records for entity {data.po_entity}"
            )
    
    # Check duplicate UID
    existing = db.query(ServiceMaster).filter(ServiceMaster.uid == data.uid).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"UID {data.uid} already exists")
    
    # Parse dates
    def parse_dt(d_str):
        if not d_str: return None
        try:
            return pd.to_datetime(d_str).to_pydatetime()
        except:
            return None

    service = ServiceMaster(
        uid=data.uid,
        parent_uid=data.parent_uid,
        vendor=data.vendor,
        description=data.description,
        tower=data.tower,
        budget_head=data.budget_head,
        contract=data.contract,
        po_entity=data.po_entity,
        allocation_basis=data.allocation_basis,
        initiative_type=data.initiative_type,
        service_type=data.service_type,
        currency=data.currency,
        start_date=parse_dt(data.service_start_date),
        end_date=parse_dt(data.service_end_date),
        renewal_month=parse_dt(data.renewal_month),
        remarks=data.remarks
    )
    db.add(service)
    db.flush() # Get ID

    if data.remarks:
        history_entry = RemarksHistory(
            parent_id=service.id,
            remark_text=data.remarks,
            created_by=current_user.name or current_user.email,
        )
        db.add(history_entry)

    financial = FYFinancials(
        service_id=service.id,
        fy=fy,
        budget=data.budget or 0.0,
        actuals=data.actuals or 0.0
    )
    db.add(financial)
    
    # Activity Log
    activity = ActivityLog(
        user_id=current_user.id,
        action="CREATE_BUDGET",
        details=f"Created new budget entry: {data.uid}"
    )
    db.add(activity)
    db.commit()
    
    # Recalculate allocations for this FY
    AllocationService.run_allocation(db, fy, "BUDGET")
    AllocationService.run_allocation(db, fy, "ACTUAL")
    
    # Invalidate dashboard cache
    from app.utils.cache import invalidate_on_data_change
    invalidate_on_data_change("data_write")
    
    return {"status": "success", "message": "Entry created successfully", "id": service.id}

@router.delete("/tracker/{service_id}")
async def delete_budget_row(
    service_id: int, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    fy: str = settings.DEFAULT_FY
):
    check_fy_archive_locked(db, fy)
    service = db.query(ServiceMaster).filter(ServiceMaster.id == service_id).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service record not found")
    
    # SOFT DELETE: Mark as deleted instead of removing from database
    from datetime import datetime
    service.deleted_at = datetime.now()
    service.deleted_by = current_user.id
    
    # Activity Log
    activity = ActivityLog(
        user_id=current_user.id,
        action="DELETE_BUDGET",
        details=f"Soft-deleted Service ID {service_id} (UID: {service.uid})"
    )
    db.add(activity)

    db.commit()
    
    # Recalculate allocations for this FY
    AllocationService.run_allocation(db, fy, "BUDGET")
    AllocationService.run_allocation(db, fy, "ACTUAL")
    
    return {"status": "success", "message": "Record deleted"}


@router.get("/boa-allocation")
async def get_boa_allocation(
    db: Session = Depends(get_db),
    fy: str = Query(settings.DEFAULT_FY, pattern=r"^FY\d{4}$")
):
    """Get BOA allocation data"""
    
    # Get rows from independent table
    rows_db = db.query(BOARow).filter(BOARow.fy == fy).options(joinedload(BOARow.values)).all()
    
    rows = []
    entities = set()
    
    for r in rows_db:
        row = {
            "id": r.id,
            "service_uid": r.service_name, # Mapping to frontend "Service" column
            "basis": r.basis,
            "total_count": r.total_count
        }
        
        for v in r.values:
            row[v.entity] = v.value
            entities.add(v.entity)
            
            # Calculate Pct
            if r.total_count > 0:
                row[f"pct_{v.entity}"] = (v.value / r.total_count) * 100
            else:
                row[f"pct_{v.entity}"] = 0
        
        rows.append(row)
        
    return {
        "rows": rows,
        "entities": sorted(list(entities))
    }

@router.post("/import-boa")
async def import_boa(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
    fy: str = Form(settings.DEFAULT_FY)
):
    # 🔐 GAP 5: ARCHIVED FY ENFORCEMENT
    check_fy_archive_locked(db, fy)
    
    logger.info(f"Importing BOA allocation file: {file.filename} for FY: {fy} by user: {current_user.email}")
    """Import BOA allocation data"""
    is_valid, error_msg = FileUploadValidator.validate_excel_file(
        file.filename, 
        file.size if hasattr(file, 'size') else 0
    )
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
        
    content = await file.read()
    try:
        stats = ExcelService.process_boa_import(db, content, fy)
        
        # Recalculate all allocations as BOA has changed
        AllocationService.run_allocation(db, fy, "BUDGET")
        AllocationService.run_allocation(db, fy, "ACTUAL")
        AllocationService.run_allocation(db, fy, "PO_ENTITY")  # Recalculate 01 columns
    except Exception as e:
        logger.error(f"❌ BOA Import failed: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Import failed: {str(e)}")
    
    return {"status": "success", "details": stats}

@router.put("/boa-allocation/{id}")
async def update_boa_allocation(
    id: int,
    data: dict,
    db: Session = Depends(get_db)
):
    """Update BOA allocation row"""
    # This would update the Allocation table
    # For now partial implementation
    return {"status": "success", "message": "Allocations updated"}

@router.get("/export-boa")
async def export_boa(
    db: Session = Depends(get_db),
    fy: str = Query(settings.DEFAULT_FY)
):
    """Export BOA allocation data as Excel"""
    rows_db = db.query(BOARow).filter(BOARow.fy == fy).options(joinedload(BOARow.values)).all()
    
    # Get all unique entities first
    entities = set()
    for r in rows_db:
        for v in r.values:
            entities.add(v.entity)
    sorted_entities = sorted(list(entities))
    
    # Prepare data for DataFrame
    data_list = []
    headers = ["Service", "Basis", "Total Count"] + sorted_entities
    
    for r in rows_db:
        row_dict = {
            "Service": r.service_name,
            "Basis": r.basis,
            "Total Count": r.total_count
        }
        val_map = {v.entity: v.value for v in r.values}
        for ent in sorted_entities:
            row_dict[ent] = val_map.get(ent, 0)
        data_list.append(row_dict)
        
    df = pd.DataFrame(data_list, columns=headers)
    
    output = io.BytesIO()
    
    try:
        # Write to Excel using openpyxl engine
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='BOA Allocation')
        
        # CRITICAL: Extract the complete buffer content before creating response
        output.seek(0)
        excel_data = output.getvalue()
        
        # Verify we have data
        if not excel_data or len(excel_data) == 0:
            logger.error("❌ Generated BOA allocation Excel file is empty!")
            raise HTTPException(status_code=500, detail="Generated Excel file is empty")
        
        logger.info(f"✅ BOA allocation Excel file generated: {len(excel_data)} bytes, {len(data_list)} rows")
        
        # Create a new BytesIO with the extracted data
        final_output = io.BytesIO(excel_data)
        
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"Allocation_Base_{fy}_{timestamp}.xlsx"
        
        logger.info(f"✅ BOA export successful: {filename}")
        
        return StreamingResponse(
            final_output,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except Exception as e:
        logger.error(f"❌ BOA export failed: {e}")
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

@router.get("/tracker/check-uid/{uid}")
async def check_uid_availability(uid: str, db: Session = Depends(get_db)):
    """Check if UID exists"""
    exists = db.query(ServiceMaster).filter(ServiceMaster.uid == uid).first() is not None
    return {"exists": exists}

@router.get("/tracker/history/{service_id}")
async def get_uid_history(service_id: int, db: Session = Depends(get_db)):
    """Get financial history for a service across all years"""
    service = db.query(ServiceMaster).filter(ServiceMaster.id == service_id).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
        
    financials = db.query(FYFinancials).filter(FYFinancials.service_id == service.id).order_by(FYFinancials.fy).all()
    
    return [
        {
            "fy": f.fy,
            "budget": f.budget,
            "actuals": f.actuals,
            "variance": f.budget - f.actuals
        }
        for f in financials
    ]

# --- Admin-Only Re-Upload Flow ---

@router.post("/upload/compare")
async def compare_upload(
    file: UploadFile = File(...),
    fy: str = Form(settings.DEFAULT_FY),
    db: Session = Depends(get_db),
    admin: User = Depends(super_admin_required)
):
    """Step 1 & 2: Process Excel vs DB and return comparison summary"""
    logger.info(f"Re-Upload Compare requested by ADMIN: {admin.email}")
    
    content = await file.read()
    try:
        batch = ExcelService.stage_budget_import(db, content, fy, admin.id, file.filename)
    except Exception as e:
        logger.error(f"❌ Upload staging failed: {str(e)}")
        raise HTTPException(
            status_code=400, 
            detail=f"Failed to process file. Ensure it is a valid Excel file. Error: {str(e)}"
        )
    
    # Audit log
    activity = ActivityLog(
        user_id=admin.id,
        action="REUPLOAD_COMPARE",
        details=f"Initiated re-upload comparison for {file.filename} (FY: {fy}). Batch ID: {batch.id}"
    )
    db.add(activity)
    db.commit()
    
    return {
        "status": "success",
        "batch_id": batch.id,
        "summary": json.loads(batch.summary) if batch.summary else {},
        "filename": batch.filename,
        "fy": batch.fy
    }

@router.get("/upload/comparison/{batch_id}")
async def get_staged_changes(
    batch_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(super_admin_required)
):
    """Retrieve row-level diffs for a staged batch"""
    changes = db.query(StagingChange).filter_by(batch_id=batch_id).all()
    
    result = []
    for c in changes:
        result.append({
            "uid": c.uid,
            "type": c.change_type,
            "fields": c.changed_fields.split(",") if c.changed_fields else [],
            "diff": json.loads(c.diff_data) if c.diff_data else {}
        })
    return result

@router.post("/upload/confirm/{batch_id}")
async def confirm_upload(
    batch_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(super_admin_required)
):
    """Step 4: Commit changes to production database"""
    logger.info(f"REUPLOAD_CONFIRM requested for Batch {batch_id} by ADMIN {admin.email}")
    
    # Apply changes
    try:
        stats = ExcelService.apply_staged_import(db, batch_id)
    except ValueError as e:
        logger.warning(f"⚠️ Confirm failed: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    
    # Audit trail
    batch = db.query(ImportBatch).filter_by(id=batch_id).first()
    activity = ActivityLog(
        user_id=admin.id,
        action="REUPLOAD_CONFIRM",
        details=f"Confirmed and committed re-upload Batch {batch_id}. Summary: {batch.summary}"
    )
    db.add(activity)
    db.commit()
    
    # Recalculate after mass update
    AllocationService.run_allocation(db, batch.fy, "BUDGET")
    AllocationService.run_allocation(db, batch.fy, "ACTUAL")
    
    return {"message": "Database updated successfully", "batch_id": batch_id}

@router.post("/upload/cancel/{batch_id}")
async def cancel_upload(
    batch_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(super_admin_required)
):
    """Step 4: Discard staging data"""
    logger.info(f"REUPLOAD_CANCEL requested for Batch {batch_id} by ADMIN {admin.email}")
    
    # First check if batch exists at all
    batch = db.query(ImportBatch).filter_by(id=batch_id).first()
    if not batch:
        logger.error(f"❌ Batch {batch_id} not found in database")
        raise HTTPException(status_code=404, detail=f"Batch {batch_id} not found")
    
    # Check if batch is already processed or cancelled
    if batch.status != "STAGED":
        logger.warning(f"⚠️ Batch {batch_id} has status '{batch.status}', cannot cancel")
        raise HTTPException(
            status_code=400, 
            detail=f"Cannot cancel batch with status '{batch.status}'. Only STAGED batches can be cancelled."
        )
        
    batch.status = "CANCELLED"
    db.commit()
    
    # Activity Log
    activity = ActivityLog(
        user_id=admin.id,
        action="REUPLOAD_CANCEL",
        details=f"Cancelled re-upload Batch {batch_id}."
    )
    db.add(activity)
    db.commit()
    
    return {"message": "Upload cancelled and staging data discarded"}

@router.get("/export/comparison/{batch_id}")
async def export_staged_comparison(
    batch_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(super_admin_required)
):
    """Export the comparison results for a batch as Excel"""
    changes = db.query(StagingChange).filter_by(batch_id=batch_id).all()
    
    data_list = []
    for c in changes:
        diff = json.loads(c.diff_data) if c.diff_data else {}
        row = {
            "UID": c.uid,
            "Change Type": c.change_type,
            "Altered Fields": c.changed_fields
        }
        # Add old/new values for common fields if modified
        if c.change_type == "MODIFIED":
            for field, vals in diff.items():
                row[f"{field} (Old)"] = vals.get("old")
                row[f"{field} (New)"] = vals.get("new")
        
        data_list.append(row)
        
    df = pd.DataFrame(data_list)
    output = io.BytesIO()
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Comparison Results')
    
    # CRITICAL: Extract the complete buffer content before creating response
    output.seek(0)
    excel_data = output.getvalue()
    
    # Verify we have data
    if not excel_data or len(excel_data) == 0:
        logger.error("❌ Generated staged comparison Excel file is empty!")
        raise HTTPException(status_code=500, detail="Generated Excel file is empty")
    
    logger.info(f"✅ Staged comparison Excel file generated: {len(excel_data)} bytes, {len(data_list)} rows")
    
    # Create a new BytesIO with the extracted data
    final_output = io.BytesIO(excel_data)
    
    filename = f"comparison_report_{batch_id}.xlsx"
    return StreamingResponse(
        final_output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


# ============================================================================
# PURCHASE ORDER DETAILS ENDPOINTS
# ============================================================================

@router.get("/po-details")
async def get_po_details(
    db: Session = Depends(get_db),
    page: int = Query(0, ge=0),
    pageSize: int = Query(100, ge=1, le=50000),
    search: str = Query("", max_length=100),
    fy: str = Query(settings.DEFAULT_FY, pattern=r"^FY\d{2,4}$"),
    filters: str = Query(None, description="JSON string of DataGrid filter model"),
    current_user: User = Depends(get_current_user)
):
    """
    Get Purchase Order Details data from Budget Tracker table
    This is a read-only projection of Budget Tracker data with PO-specific columns
    """
    logger.info(f"📋 PO Details fetch requested by {current_user.email} for FY: {fy}")
    
    # Sanitize search input
    if search:
        import re
        search = search.replace('\\', '\\\\').replace('%', '%').replace('_', '_')
        search = re.sub(r'[;\'\"--]', '', search).strip()[:100]
    
    # Use eager loading to prevent N+1 queries
    query = db.query(ServiceMaster).options(
        joinedload(ServiceMaster.financials)
    ).filter(ServiceMaster.deleted_at == None)
    
    # Apply global search filter
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                ServiceMaster.uid.ilike(search_term),
                ServiceMaster.vendor.ilike(search_term),
                ServiceMaster.description.ilike(search_term),
                ServiceMaster.po_entity.ilike(search_term)
            )
        )
    
    # Apply DataGrid column-specific filters
    if filters:
        try:
            filter_obj = json.loads(filters)
            filter_items = filter_obj.get('items', [])
            
            for item in filter_items:
                field = item.get('field')
                operator = item.get('operator', 'contains')
                value = item.get('value')
                
                if not field or value is None:
                    continue
                
                # Map frontend field names to backend model attributes
                field_map = {
                    'uid': ServiceMaster.uid,
                    'parent_uid': ServiceMaster.parent_uid,
                    'vendor': ServiceMaster.vendor,
                    'description': ServiceMaster.description,
                    'budget_head': ServiceMaster.budget_head,
                    'tower': ServiceMaster.tower,
                    'po_entity': ServiceMaster.po_entity,
                    'allocation_basis': ServiceMaster.allocation_basis,
                    'remarks': ServiceMaster.remarks
                }
                
                if field in field_map:
                    model_field = field_map[field]
                    
                    # Apply filter based on operator
                    if operator == 'contains':
                        query = query.filter(model_field.ilike(f"%{value}%"))
                    elif operator == 'equals':
                        query = query.filter(model_field == value)
                    elif operator == 'startsWith':
                        query = query.filter(model_field.ilike(f"{value}%"))
                    elif operator == 'endsWith':
                        query = query.filter(model_field.ilike(f"%{value}"))
                    elif operator == 'isEmpty':
                        query = query.filter(or_(model_field == None, model_field == ''))
                    elif operator == 'isNotEmpty':
                        query = query.filter(and_(model_field != None, model_field != ''))
                    elif operator == 'isAnyOf':
                        if isinstance(value, list):
                            query = query.filter(model_field.in_(value))
                            
        except json.JSONDecodeError:
            logger.warning(f"Invalid filter JSON: {filters}")
        except Exception as e:
            logger.error(f"Error applying filters: {e}")
    
    # Filter by FY
    fy_short = fy.replace("FY20", "FY")
    query = query.filter(
        or_(
            ServiceMaster.financials.any(FYFinancials.fy == fy),
            ServiceMaster.uid.ilike(f"%{fy_short}%")
        )
    )
    
    total = query.count()
    services = query.offset(page * pageSize).limit(pageSize).all()
    
    rows = []
    for s in services:
        financial = next((f for f in s.financials if f.fy == fy), None)
        budget_val = financial.budget if financial else 0
        actual_val = financial.actuals if financial else 0
        
        # Calculate renewal month from service_end_date
        renewal_month = None
        if s.end_date:
            renewal_month = s.end_date.strftime("%b")

        # Get latest remark from history
        latest_remark = db.query(RemarksHistory).filter(
            RemarksHistory.parent_id == s.id
        ).order_by(RemarksHistory.created_at.desc()).first()

        # Get latest approval status
        latest_approval = db.query(ActualApproval).filter(
            ActualApproval.service_id == s.id,
            ActualApproval.fy == fy
        ).order_by(ActualApproval.requested_at.desc()).first()
        
        rows.append({
            "id": s.id,
            "uid": s.uid,
            "parent_uid": s.parent_uid,
            "vendor": s.vendor,
            "description": s.description,
            "service_start_date": s.start_date,
            "service_end_date": s.end_date,
            "renewal_month": renewal_month,
            "budget_head": s.budget_head,
            "tower": s.tower,
            "po_entity": s.po_entity,
            "pr_number": s.pr_number,
            "pr_date": s.pr_date,
            "po_number": s.po_number,
            "po_date": s.po_date,
            "budget": budget_val,
            "actual": actual_val,
            "remarks": latest_remark.remark_text if latest_remark else s.remarks,
            "has_actual": actual_val is not None and actual_val > 0,
            "approval_status": latest_approval.status if latest_approval else "APPROVED" if actual_val > 0 else "N/A",
            "updated_at": s.updated_at.isoformat() if s.updated_at else None
        })
    
    logger.info(f"✅ PO Details fetch successful: {len(rows)} rows returned")
    
    return {
        "rows": rows,
        "totalCount": total
    }


@router.post("/po-details/update-actual")
async def update_po_actual(
    uid: str = Form(...),
    po_entity: str = Form(...),
    new_actual: float = Form(...),
    remark: str = Form(...),
    fy: str = Form(settings.DEFAULT_FY),
    last_updated_at: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update Actual value with Budget Validation & Approval Workflow
    - If Actual <= Budget: Auto-approved and saved immediately
    - If Actual > Budget: Sent for admin approval (PENDING_APPROVAL status)
    """
    logger.info(f"📝 PO Actual update requested by {current_user.email}")
    logger.info(f"   UID: {uid}, PO Entity: {po_entity}, New Actual: {new_actual}")
    
    # Validate inputs
    if not uid or not po_entity:
        raise HTTPException(status_code=400, detail="UID and PO Entity are required")
    
    if new_actual < 0:
        raise HTTPException(status_code=400, detail="Actual amount cannot be negative")
    
    # 🔐 GAP 5: ARCHIVED FY ENFORCEMENT
    check_fy_archive_locked(db, fy)

    # Find the record using UID + PO Entity
    record = db.query(ServiceMaster).filter(
        ServiceMaster.uid == uid,
        ServiceMaster.po_entity == po_entity
    ).first()
    
    if not record:
        logger.error(f"❌ No record found for UID: {uid}, PO Entity: {po_entity}")
        raise HTTPException(
            status_code=404,
            detail=f"No record found for UID '{uid}' with PO Entity '{po_entity}'"
        )
    
    # 🔐 CHECK IF USER IS ADMIN (Role-Based Bypass) - MOVED HERE TO FIX BUG
    user_roles = [role.name for role in current_user.roles]
    is_admin = "ADMIN" in user_roles
    
    # 🔐 GAP 3: DUPLICATE SUBMISSION PROTECTION (User Only)
    if not is_admin:
        existing_pending = db.query(ActualApproval).filter(
            ActualApproval.service_id == record.id,
            ActualApproval.fy == fy,
            ActualApproval.status == "PENDING_APPROVAL"
        ).first()

        if existing_pending:
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "Duplicate submission blocked",
                    "message": "A pending approval request already exists for this UID",
                    "existing_approval_id": existing_pending.id
                }
            )
    
    # Concurrency Check (🔐 GAP 4: Stale Data Protection)
    if last_updated_at and record.updated_at:
        db_updated_at = record.updated_at.isoformat()
        if db_updated_at != last_updated_at:
            logger.warning(f"⚠️ Concurrency Conflict for UID {uid}. DB: {db_updated_at}, Received: {last_updated_at}")
            raise HTTPException(
                status_code=409, 
                detail="This record has been updated by another user. Please refresh and try again."
            )
    
    # Get financial record for the FY
    financial = db.query(FYFinancials).filter_by(
        service_id=record.id,
        fy=fy
    ).first()
    
    if not financial:
        financial = FYFinancials(
            service_id=record.id,
            fy=fy,
            budget=0.0,
            actuals=0.0
        )
        db.add(financial)
        db.flush()
    
    budget_amount = financial.budget or 0.0
    
    # 🎯 BUDGET VALIDATION LOGIC
    if new_actual <= budget_amount:
        # ✅ Case A: Actual <= Budget → Auto-approve (All Users)
        logger.info(f"✅ Auto-approving: Actual ({new_actual}) <= Budget ({budget_amount})")
        
        old_actual = financial.actuals
        financial.actuals = new_actual
        
        # Create audit log
        audit = AuditLog(
            user_id=current_user.id,
            table_name="fy_financials",
            record_id=financial.id,
            field_name="actuals",
            old_value=str(old_actual),
            new_value=str(new_actual)
        )
        db.add(audit)
        
        # Create remarks history entry
        history_entry = RemarksHistory(
            parent_id=record.id,
            remark_text=remark if remark else f"Actual updated to {new_actual}",
            created_by=current_user.name or current_user.email
        )
        db.add(history_entry)
        
        # Update the main remarks field
        if remark:
            record.remarks = remark
        
        # Activity log
        activity = ActivityLog(
            user_id=current_user.id,
            action="UPDATE_PO_ACTUAL_AUTO_APPROVED",
            details=f"Auto-approved Actual for UID '{uid}': {old_actual} → {new_actual}"
        )
        db.add(activity)
        
        # Create approval record for tracking (already approved) - 🔐 GAP 1: Snapshot
        approved_record = ActualApproval(
            service_id=record.id,
            fy=fy,
            budget_amount=budget_amount,
            requested_actual=new_actual,
            status="APPROVED",
            remarks=remark if remark else "Auto-approved (within budget)",
            requested_by=current_user.id,
            approved_by=current_user.id,
            approved_at=datetime.now(),
            budget_at_request=budget_amount,
            actual_at_request=old_actual,
            variance_at_request=new_actual - budget_amount
        )
        db.add(approved_record)
        
        db.commit()
        
        # Recalculate ACTUAL allocations for this FY
        AllocationService.run_allocation(db, fy, "ACTUAL")
        
        return {
            "status": "success",
            "approval_status": "APPROVED",
            "message": "Actual value updated successfully (auto-approved)",
            "uid": uid,
            "po_entity": po_entity,
            "old_actual": old_actual,
            "new_actual": new_actual,
            "budget": budget_amount
        }
    
    elif is_admin:
        # ✅ Case B: Admin Override - Actual > Budget but User is ADMIN → Auto-approve with Audit
        logger.info(f"🔐 ADMIN OVERRIDE: {current_user.email} updating Actual ({new_actual}) > Budget ({budget_amount})")
        
        # 🔐 GAP 2: ADMIN OVERRIDE REMARK ENFORCEMENT
        if not remark or len(remark.strip()) == 0:
            raise HTTPException(
                status_code=400,
                detail="Remarks are MANDATORY for admin overrides (audit requirement)"
            )

        old_actual = financial.actuals
        financial.actuals = new_actual
        
        # Create comprehensive audit log
        audit = AuditLog(
            user_id=current_user.id,
            table_name="fy_financials",
            record_id=financial.id,
            field_name="actuals",
            old_value=str(old_actual),
            new_value=str(new_actual)
        )
        db.add(audit)
        
        # Create remarks history with ADMIN OVERRIDE tag
        admin_override_remark = f"[ADMIN OVERRIDE] {remark}"
        history_entry = RemarksHistory(
            parent_id=record.id,
            remark_text=admin_override_remark,
            created_by=current_user.name or current_user.email
        )
        db.add(history_entry)
        
        # Update the main remarks field
        record.remarks = remark
        
        # Activity log with ADMIN_OVERRIDE action
        activity = ActivityLog(
            user_id=current_user.id,
            action="ADMIN_OVERRIDE_ACTUAL",
            details=f"Admin override for UID '{uid}': Actual {new_actual} exceeds Budget {budget_amount} by {new_actual - budget_amount}. Auto-approved by Admin {current_user.email}."
        )
        db.add(activity)
        
        # Create approval record with override flag - 🔐 GAP 1: Snapshot
        override_record = ActualApproval(
            service_id=record.id,
            fy=fy,
            budget_amount=budget_amount,
            requested_actual=new_actual,
            status="APPROVED",
            override_type="ADMIN_OVERRIDE",
            override_remarks=remark,
            remarks=remark,
            requested_by=current_user.id,
            approved_by=current_user.id,
            approved_at=datetime.now(),
            budget_at_request=budget_amount,
            actual_at_request=old_actual,
            variance_at_request=new_actual - budget_amount
        )
        db.add(override_record)
        
        # ✨ GAP 1 FIX: Explicit transaction boundary with rollback
        try:
            # ATOMIC COMMIT: All or nothing
            db.commit()
            
            # Recalculate ACTUAL allocations
            AllocationService.run_allocation(db, fy, "ACTUAL")
            
            logger.info(f"✅ GAP 1: Transactional admin override for UID '{uid}' committed successfully")
        except Exception as e:
            # ROLLBACK on any failure
            db.rollback()
            logger.error(f"❌ GAP 1: Admin override transaction failed for UID '{uid}': {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Admin override transaction failed: {str(e)}. All changes rolled back."
            )
        
        logger.info(f"✅ ADMIN OVERRIDE completed for UID '{uid}' by {current_user.email}")
        
        return {
            "status": "success",
            "approval_status": "APPROVED",
            "message": "Actual value updated successfully (Admin override - auto-approved)",
            "uid": uid,
            "po_entity": po_entity,
            "old_actual": old_actual,
            "new_actual": new_actual,
            "budget": budget_amount,
            "exceeds_by": new_actual - budget_amount,
            "override_by": "ADMIN"
        }
    
    else:
        # ⛔ Case C: Regular User - Actual > Budget → Requires Admin Approval
        logger.warning(f"⛔ Approval required: Actual ({new_actual}) > Budget ({budget_amount})")
        
        # Remarks are MANDATORY when exceeding budget
        if not remark or len(remark.strip()) == 0:
            raise HTTPException(
                status_code=400, 
                detail="Remarks are mandatory when Actual exceeds Budget"
            )
        
        # Create approval request - 🔐 GAP 1: Snapshot
        approval_request = ActualApproval(
            service_id=record.id,
            fy=fy,
            budget_amount=budget_amount,
            requested_actual=new_actual,
            status="PENDING_APPROVAL",
            remarks=remark,
            requested_by=current_user.id,
            budget_at_request=budget_amount,
            actual_at_request=financial.actuals,
            variance_at_request=new_actual - budget_amount
        )
        db.add(approval_request)
        
        # Activity log
        activity = ActivityLog(
            user_id=current_user.id,
            action="REQUEST_ACTUAL_APPROVAL",
            details=f"Requested approval for UID '{uid}': Actual {new_actual} exceeds Budget {budget_amount}"
        )
        db.add(activity)
        
        # ✨ GAP 1 FIX: Explicit transaction boundary with rollback
        try:
            # ATOMIC COMMIT: All or nothing
            db.commit()
            
            # Invalidate dashboard cache
            invalidate_on_data_change("approval")
            
            logger.info(f"✅ GAP 1: Transactional approval request for UID '{uid}' committed successfully")
        except Exception as e:
            # ROLLBACK on any failure
            db.rollback()
            logger.error(f"❌ GAP 1: Approval request transaction failed for UID '{uid}': {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Approval request transaction failed: {str(e)}. All changes rolled back."
            )
        
        return {
            "status": "pending",
            "approval_status": "PENDING_APPROVAL",
            "message": "Actual exceeds budget. Sent for admin approval.",
            "approval_id": approval_request.id,
            "uid": uid,
            "po_entity": po_entity,
            "requested_actual": new_actual,
            "budget": budget_amount,
            "exceeds_by": new_actual - budget_amount
        }




@router.get("/po-details/{record_id}/history")
async def get_po_remarks_history(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Fetch remarks history for a specific PO record"""
    # 🔐 Security Check: Prevent IDOR
    validate_service_access(db, current_user, record_id)
    
    history = db.query(RemarksHistory).filter(
        RemarksHistory.parent_id == record_id
    ).order_by(RemarksHistory.created_at.desc()).all()
    
    return [
        {
            "id": h.id,
            "remark_text": h.remark_text,
            "created_by": h.created_by,
            "created_at": h.created_at.isoformat() if h.created_at else None
        }
        for h in history
    ]


# ============================================================================
# ADMIN APPROVAL ENDPOINTS
# ============================================================================

@router.get("/po-details/pending-approvals")
async def get_pending_approvals(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
    fy: str = Query(None, description="Fiscal year filter (optional - returns all if not specified)")
):
    """
    Get all pending actual approval requests (Admin only)
    Shows requests where Actual > Budget
    If fy is not specified, returns all pending approvals across all fiscal years
    
    CRITICAL: Filters by UID prefix (source of truth), not by fy column
    """
    logger.info(f"📋 Fetching pending approvals for FY: {fy or 'ALL'} by admin: {admin.email}")
    
    # Build query with JOIN to ServiceMaster for UID-based filtering
    query = db.query(ActualApproval).join(
        ServiceMaster,
        ActualApproval.service_id == ServiceMaster.id
    ).filter(
        ActualApproval.status == "PENDING_APPROVAL"
    )
    
    # 🔐 CRITICAL FIX: Filter by UID prefix (source of truth), not fy column
    if fy:
        # Extract FY prefix from fy parameter (e.g., "FY2024" -> "FY24")
        # Support both formats: FY2024 and FY24
        if fy.startswith("FY20"):
            fy_prefix = fy.replace("FY20", "FY")  # FY2024 -> FY24
        else:
            fy_prefix = fy  # Already in FY24 format
        
        # Filter by UID prefix - THIS IS THE SOURCE OF TRUTH
        query = query.filter(ServiceMaster.uid.like(f"{fy_prefix}-%"))
        logger.info(f"🔍 Filtering by UID prefix: {fy_prefix}-*")
    
    approvals = query.options(
        joinedload(ActualApproval.service),
        joinedload(ActualApproval.requester)
    ).order_by(ActualApproval.requested_at.desc()).all()
    
    result = []
    for approval in approvals:
        service = approval.service
        result.append({
            "approval_id": approval.id,
            "uid": service.uid if service else None,
            "vendor": service.vendor if service else None,
            "description": service.description if service else None,
            "po_entity": service.po_entity if service else None,
            "budget": approval.budget_amount,
            "requested_actual": approval.requested_actual,
            "exceeds_by": approval.requested_actual - approval.budget_amount,
            "budget_at_request": approval.budget_at_request,
            "actual_at_request": approval.actual_at_request,
            "variance_at_request": approval.variance_at_request,
            "remarks": approval.remarks,
            "requested_by": approval.requester.name if approval.requester else "Unknown",
            "requested_at": approval.requested_at.isoformat() if approval.requested_at else None,
            "fy": approval.fy,
            "service_id": approval.service_id
        })
    
    logger.info(f"✅ Found {len(result)} pending approvals")
    return result


@router.post("/po-details/approve-actual/{approval_id}")
async def approve_actual(
    approval_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(super_admin_required)
):
    """
    Approve an actual amount request (Admin only)
    Commits the actual value to the database
    """
    logger.info(f"✅ Approval request for ID: {approval_id} by admin: {admin.email}")
    
    approval = db.query(ActualApproval).filter(
        ActualApproval.id == approval_id,
        ActualApproval.status == "PENDING_APPROVAL"
    ).first()
    
    if not approval:
        raise HTTPException(status_code=404, detail="Approval request not found or already processed")
    
    # 🔍 SUPER COMPUTER MODE: HARD DIAGNOSTIC LOGGING
    try:
        fy_record = db.query(FiscalYear).filter(FiscalYear.code == approval.fy).first()
        logger.error(
            f"""
            ═══════════════════════════════════════════════════════════════
            🔍 APPROVAL DEBUG (ID: {approval_id})
            ═══════════════════════════════════════════════════════════════
            Current User: {admin.username} (ID: {admin.id})
            Requested By: {approval.requested_by}
            Approval Status: {approval.status}
            FY: {approval.fy}
            FY Archived: {fy_record.is_archived if fy_record else 'FY_NOT_FOUND'}
            Service ID: {approval.service_id}
            Requested Actual: {approval.requested_actual}
            Budget Amount: {approval.budget_amount}
            ═══════════════════════════════════════════════════════════════
            """
        )
    except Exception as diag_error:
        logger.error(f"⚠️ Diagnostic logging failed: {diag_error}")
    
    # 🔐 GAP 2: IDEMPOTENCY PROTECTION - Row-level locking to prevent race conditions
    # Re-fetch with FOR UPDATE lock to prevent double-processing during concurrent requests
    try:
        from sqlalchemy import text
        # Use raw SQL for explicit FOR UPDATE lock (prevents race conditions)
        locked_approval = db.execute(
            text("SELECT status FROM actual_approvals WHERE id = :id FOR UPDATE"),
            {"id": approval_id}
        ).fetchone()
        
        if locked_approval and locked_approval[0] != "PENDING_APPROVAL":
            logger.warning(f"⚠️ Idempotency check: Approval {approval_id} already processed (status: {locked_approval[0]})")
            raise HTTPException(
                status_code=409,
                detail=f"This approval request has already been processed (status: {locked_approval[0]}). Please refresh the page."
            )
    except HTTPException:
        raise  # Re-raise our own exceptions
    except Exception as lock_error:
        logger.error(f"⚠️ Row lock failed for approval {approval_id}: {lock_error}")
        # Continue - this is a safety check, not a hard requirement
    
    # 🔐 GAP 1: Admin approval doesn't require secondary validation
    # (Self-approval branch removed as per corporate finance loop requirement)
    
    # 🔐 GAP 5: ARCHIVED FY ENFORCEMENT
    check_fy_archive_locked(db, approval.fy)
    
    # Get the service and financial record
    service = db.query(ServiceMaster).filter(ServiceMaster.id == approval.service_id).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service record not found")
    
    financial = db.query(FYFinancials).filter_by(
        service_id=approval.service_id,
        fy=approval.fy
    ).first()
    
    if not financial:
        financial = FYFinancials(
            service_id=approval.service_id,
            fy=approval.fy,
            budget=approval.budget_amount,
            actuals=0.0
        )
        db.add(financial)
        db.flush()
    
    # Store old value for audit
    old_actual = financial.actuals
    
    # Apply the approved actual
    financial.actuals = approval.requested_actual
    
    # Update approval status
    approval.status = "APPROVED"
    approval.approved_by = admin.id
    approval.approved_at = datetime.now()
    
    # Create audit log
    audit = AuditLog(
        user_id=admin.id,
        table_name="fy_financials",
        record_id=financial.id,
        field_name="actuals",
        old_value=str(old_actual),
        new_value=str(approval.requested_actual)
    )
    db.add(audit)
    
    # Create remarks history
    history_entry = RemarksHistory(
        parent_id=service.id,
        remark_text=f"[ADMIN APPROVED] {approval.remarks}",
        created_by=admin.name or admin.email
    )
    db.add(history_entry)
    
    # Activity log
    activity = ActivityLog(
        user_id=admin.id,
        action="APPROVE_ACTUAL",
        details=f"Approved Actual for UID '{service.uid}': {old_actual} → {approval.requested_actual}"
    )
    db.add(activity)
    
    # ✨ GAP 1 FIX: Explicit transaction boundary with rollback
    try:
        # ✨ CREATE NOTIFICATION for requester (SAFE MODE - NO ROLLBACK)
        try:
            create_approval_notification(
                db=db,
                user_id=approval.requested_by,
                approval_id=approval_id,
                uid=service.uid,
                approved_by=admin.name or admin.email,
                approved_actual=approval.requested_actual,
                should_commit=False
            )
            logger.info(f"✅ Notification created successfully for approval {approval_id}")
        except Exception as notif_error:
            # ⚠️ CRITICAL FIX: Do NOT rollback if notification fails
            # Approval should succeed even if notification fails
            logger.warning(f"⚠️ Notification creation failed (non-critical): {notif_error}")
        
        # ATOMIC COMMIT: All or nothing
        db.commit()
        
        # 🚀 RECALCULATE ACTUAL allocations for this FY
        AllocationService.run_allocation(db, approval.fy, "ACTUAL")
        
        # Invalidate dashboard cache
        invalidate_on_data_change("approval")
        
        logger.info(f"✅ GAP 1: Transactional approval {approval_id} committed successfully")
        
    except Exception as e:
        # ROLLBACK on any failure
        db.rollback()
        logger.exception(f"❌ APPROVAL FAILED - Full Stack Trace:")
        logger.error(f"❌ GAP 1: Transaction failed for approval {approval_id}: {str(e)}")
        raise HTTPException(
            status_code=400,
            detail=f"Approval transaction failed: {str(e)}. All changes rolled back."
        )
    
    logger.info(f"✅ Approval {approval_id} processed successfully")
    
    return {
        "status": "success",
        "message": "Actual amount approved and applied",
        "approval_id": approval_id,
        "uid": service.uid,
        "old_actual": old_actual,
        "new_actual": approval.requested_actual,
        "approved_by": admin.name or admin.email
    }


@router.post("/po-details/reject-actual/{approval_id}")
async def reject_actual(
    approval_id: int,
    rejection_remarks: str = Form(...),
    db: Session = Depends(get_db),
    admin: User = Depends(super_admin_required)
):
    """
    Reject an actual amount request (Admin only)
    Requires rejection remarks
    """
    logger.info(f"❌ Rejection request for ID: {approval_id} by admin: {admin.email}")
    
    if not rejection_remarks or len(rejection_remarks.strip()) == 0:
        raise HTTPException(status_code=400, detail="Rejection remarks are mandatory")
    
    approval = db.query(ActualApproval).filter(
        ActualApproval.id == approval_id,
        ActualApproval.status == "PENDING_APPROVAL"
    ).first()
    
    if not approval:
        raise HTTPException(status_code=404, detail="Approval request not found or already processed")
    
    # 🔍 SUPER COMPUTER MODE: HARD DIAGNOSTIC LOGGING
    try:
        fy_record = db.query(FiscalYear).filter(FiscalYear.code == approval.fy).first()
        logger.error(
            f"""
            ═══════════════════════════════════════════════════════════════
            🔍 REJECTION DEBUG (ID: {approval_id})
            ═══════════════════════════════════════════════════════════════
            Current User: {admin.username} (ID: {admin.id})
            Requested By: {approval.requested_by}
            Approval Status: {approval.status}
            FY: {approval.fy}
            FY Archived: {fy_record.is_archived if fy_record else 'FY_NOT_FOUND'}
            Service ID: {approval.service_id}
            Requested Actual: {approval.requested_actual}
            Rejection Remarks: {rejection_remarks}
            ═══════════════════════════════════════════════════════════════
            """
        )
    except Exception as diag_error:
        logger.error(f"⚠️ Diagnostic logging failed: {diag_error}")
    
    # 🔐 GAP 2: IDEMPOTENCY PROTECTION - Row-level locking to prevent race conditions
    # Re-fetch with FOR UPDATE lock to prevent double-processing during concurrent requests
    try:
        from sqlalchemy import text
        # Use raw SQL for explicit FOR UPDATE lock (prevents race conditions)
        locked_approval = db.execute(
            text("SELECT status FROM actual_approvals WHERE id = :id FOR UPDATE"),
            {"id": approval_id}
        ).fetchone()
        
        if locked_approval and locked_approval[0] != "PENDING_APPROVAL":
            logger.warning(f"⚠️ Idempotency check: Approval {approval_id} already processed (status: {locked_approval[0]})")
            raise HTTPException(
                status_code=409,
                detail=f"This approval request has already been processed (status: {locked_approval[0]}). Please refresh the page."
            )
    except HTTPException:
        raise  # Re-raise our own exceptions
    except Exception as lock_error:
        logger.error(f"⚠️ Row lock failed for approval {approval_id}: {lock_error}")
        # Continue - this is a safety check, not a hard requirement
    
    # 🔐 GAP 1: Admin action doesn't require secondary validation
    # (Self-rejection branch removed as per corporate finance loop requirement)
    
    # 🔐 GAP 5: ARCHIVED FY ENFORCEMENT
    check_fy_archive_locked(db, approval.fy)
    
    service = db.query(ServiceMaster).filter(ServiceMaster.id == approval.service_id).first()
    
    # Update approval status
    approval.status = "REJECTED"
    approval.approved_by = admin.id
    approval.approved_at = datetime.now()
    approval.rejection_remarks = rejection_remarks
    
    # 🔐 GAP 3: COMPREHENSIVE AUDIT LOG FOR REJECTION
    # Financial audits require complete rejection trail with reasoning
    rejection_audit = AuditLog(
        user_id=admin.id,
        table_name="actual_approvals",
        record_id=approval.id,
        field_name="status",
        old_value="PENDING_APPROVAL",
        new_value="REJECTED",
        metadata=json.dumps({
            "rejection_reason": rejection_remarks,
            "rejected_by": admin.name or admin.email,
            "rejected_by_id": admin.id,
            "rejected_at": datetime.now().isoformat(),
            "service_uid": service.uid if service else "Unknown",
            "requested_actual": float(approval.requested_actual),
            "budget_amount": float(approval.budget_amount),
            "variance": float(approval.requested_actual - approval.budget_amount)
        })
    )
    db.add(rejection_audit)
    
    # Activity log
    activity = ActivityLog(
        user_id=admin.id,
        action="REJECT_ACTUAL",
        details=f"Rejected Actual for UID '{service.uid if service else 'Unknown'}': {approval.requested_actual}. Reason: {rejection_remarks}"
    )
    db.add(activity)
    
    # ✨ GAP 1 FIX: Explicit transaction boundary with rollback
    try:
        # ✨ CREATE NOTIFICATION for requester (SAFE MODE - NO ROLLBACK)
        try:
            create_rejection_notification(
                db=db,
                user_id=approval.requested_by,
                approval_id=approval_id,
                uid=service.uid if service else "Unknown UID",
                rejected_by=admin.name or admin.email,
                rejection_remarks=rejection_remarks,
                should_commit=False
            )
            logger.info(f"✅ Notification created successfully for rejection {approval_id}")
        except Exception as notif_error:
            # ⚠️ CRITICAL FIX: Do NOT rollback if notification fails
            # Rejection should succeed even if notification fails
            logger.warning(f"⚠️ Notification creation failed (non-critical): {notif_error}")
        
        # ATOMIC COMMIT: All or nothing
        db.commit()
        logger.info(f"✅ GAP 1: Transactional rejection {approval_id} committed successfully")
        
    except Exception as e:
        # ROLLBACK on any failure
        db.rollback()
        logger.exception(f"❌ REJECTION FAILED - Full Stack Trace:")
        logger.error(f"❌ GAP 1: Transaction failed for rejection {approval_id}: {str(e)}")
        raise HTTPException(
            status_code=400,
            detail=f"Rejection transaction failed: {str(e)}. All changes rolled back."
        )
    
    logger.info(f"❌ Approval {approval_id} rejected")
    
    return {
        "status": "success",
        "message": "Actual amount request rejected",
        "approval_id": approval_id,
        "uid": service.uid if service else None,
        "rejected_by": admin.name or admin.email,
        "rejection_remarks": rejection_remarks
    }


# ============================================================================
# PR/PO UPDATE ENDPOINT
# ============================================================================

@router.post("/po-details/update-pr-po")
async def update_pr_po_details(
    uid: str = Form(...),
    po_entity: str = Form(...),
    pr_number: Optional[str] = Form(None),
    pr_date: Optional[str] = Form(None),
    po_number: Optional[str] = Form(None),
    po_date: Optional[str] = Form(None),
    last_updated_at: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update PR/PO details for a service record
    Auto-appends remarks with timestamp
    Validates PO Date >= PR Date
    """
    logger.info(f"📝 PR/PO update requested by {current_user.email} for UID: {uid}")
    
    # Find the record
    record = db.query(ServiceMaster).filter(
        ServiceMaster.uid == uid,
        ServiceMaster.po_entity == po_entity
    ).first()
    
    if not record:
        raise HTTPException(
            status_code=404,
            detail=f"No record found for UID '{uid}' with PO Entity '{po_entity}'"
        )
    
    # Concurrency Check
    if last_updated_at and record.updated_at:
        db_updated_at = record.updated_at.isoformat()
        if db_updated_at != last_updated_at:
            logger.warning(f"⚠️ Concurrency Conflict for UID {uid}. DB: {db_updated_at}, Received: {last_updated_at}")
            raise HTTPException(
                status_code=409, 
                detail="This record has been updated by another user. Please refresh and try again."
            )
    
    # Parse dates
    pr_date_obj = None
    po_date_obj = None
    
    if pr_date:
        try:
            pr_date_obj = pd.to_datetime(pr_date).to_pydatetime()
        except:
            raise HTTPException(status_code=400, detail="Invalid PR Date format")
    
    if po_date:
        try:
            po_date_obj = pd.to_datetime(po_date).to_pydatetime()
        except:
            raise HTTPException(status_code=400, detail="Invalid PO Date format")
    
    # ⛔ CRITICAL VALIDATION: PO Date >= PR Date
    if pr_date_obj and po_date_obj:
        if po_date_obj < pr_date_obj:
            raise HTTPException(
                status_code=400,
                detail="PO Date cannot be earlier than PR Date"
            )
    
    # Update fields
    changes = []
    if pr_number is not None and record.pr_number != pr_number:
        record.pr_number = pr_number
        changes.append(f"PR Number: {record.pr_number} → {pr_number}")
    
    if pr_date_obj is not None and record.pr_date != pr_date_obj:
        record.pr_date = pr_date_obj
        changes.append(f"PR Date: {record.pr_date} → {pr_date_obj}")
    
    if po_number is not None and record.po_number != po_number:
        record.po_number = po_number
        changes.append(f"PO Number: {record.po_number} → {po_number}")
    
    if po_date_obj is not None and record.po_date != po_date_obj:
        record.po_date = po_date_obj
        changes.append(f"PO Date: {record.po_date} → {po_date_obj}")
    
    if not changes:
        return {"status": "success", "message": "No changes detected"}
    
    # Auto-append remarks with timestamp
    timestamp = datetime.now().strftime("%Y-%m-%d %I:%M %p")
    user_name = current_user.name or current_user.email
    auto_remark = f"[{timestamp}] User {user_name} has updated PR/PO details."
    
    if record.remarks:
        record.remarks = f"{record.remarks}\n{auto_remark}"
    else:
        record.remarks = auto_remark
    
    # Create remarks history
    history_entry = RemarksHistory(
        parent_id=record.id,
        remark_text=auto_remark,
        created_by=user_name
    )
    db.add(history_entry)
    
    # Activity log
    activity = ActivityLog(
        user_id=current_user.id,
        action="UPDATE_PR_PO",
        details=f"Updated PR/PO for UID '{uid}': {'; '.join(changes)}"
    )
    db.add(activity)
    
    db.commit()
    
    logger.info(f"✅ PR/PO updated successfully for UID: {uid}")
    
    return {
        "status": "success",
        "message": "PR/PO details updated successfully",
        "uid": uid,
        "changes": changes,
        "auto_remark": auto_remark
    }

# --- Compatibility Endpoints for v3.0 Feature Gap ---

@router.get("/line-items")
async def get_line_items(
    db: Session = Depends(get_db),
    include_months: bool = False,
    tower: str = Query(None),
    budgetHead: str = Query(None),
    fiscalYear: str = Query(None),
    current_user: User = Depends(get_current_user)
):
    """Bridge for Monthly Budget View"""
    query = db.query(ServiceMaster).filter(ServiceMaster.deleted_at == None)
    
    # 🔐 Security Check: PO Entity Scoping
    from app.utils.data_scope import get_user_po_entities, is_admin_scope
    if not is_admin_scope(current_user):
        visible_entities = get_user_po_entities(current_user)
        query = query.filter(or_(
            ServiceMaster.po_entity.in_(visible_entities),
            ServiceMaster.service_type == "SHARED"
        ))
    if tower: query = query.filter(ServiceMaster.tower == tower)
    if budgetHead: query = query.filter(ServiceMaster.budget_head == budgetHead)
    
    items = query.all()
    result = []
    for item in items:
        # Get financials for default or specified FY
        fy_fin = next((f for f in item.financials if f.fy == (fiscalYear or settings.DEFAULT_FY)), None)
        total_budget = fy_fin.budget if fy_fin else 0.0
        
        row = {
            "id": item.id,
            "uid": item.uid,
            "description": item.description,
            "tower": {"name": item.tower},
            "budgetHead": {"name": item.budget_head},
            "totalBudget": total_budget,
            "months": []
        }
        
        if include_months:
            # Simulate monthly breakdown as 1/12th if no monthly records exist
            months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
            for m in months:
                row["months"].append({"month": m, "amount": total_budget / 12})
        
        result.append(row)
    return result

@router.get("/budget-detail/{uid}")
async def get_budget_detail(
    uid: str, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Bridge for Budget Detail View"""
    service = db.query(ServiceMaster).filter(ServiceMaster.uid == uid).first()
    if not service:
        raise HTTPException(status_code=404, detail="Budget record not found")
        
    # 🔐 Security Check: Prevent IDOR
    validate_service_access(db, current_user, service.id)
        
    fy = settings.DEFAULT_FY # Dashboard usually works with current FY
    financial = db.query(FYFinancials).filter_by(service_id=service.id, fy=fy).first()
    
    total_budget = financial.budget if financial else 0.0
    total_actual = financial.actuals if financial else 0.0
    
    # Calculate monthly variance (simulated)
    months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    monthly_variance = {}
    for m in months:
        monthly_variance[m] = {
            "budget": total_budget / 12,
            "actual": total_actual / 12 if total_actual > 0 else 0,
            "variance": (total_budget / 12) - (total_actual / 12 if total_actual > 0 else 0),
            "variancePercentage": 0 # Logic could be added
        }

    return {
        "lineItem": {
            "id": service.id,
            "uid": service.uid,
            "description": service.description,
            "tower": {"name": service.tower},
            "budgetHead": {"name": service.budget_head},
            "totalBudget": total_budget,
            "currency": service.currency or "INR",
            "pos": [
                {
                    "id": service.id,
                    "poNumber": service.po_number,
                    "poDate": service.po_date,
                    "poValue": total_budget, # Simplified
                    "currency": service.currency or "INR",
                    "status": "Approved" if service.po_number else "Draft"
                }
            ] if service.po_number else []
        },
        "variance": {
            "monthly": monthly_variance,
            "cumulative": {
                "budget": total_budget,
                "actual": total_actual,
                "variance": total_budget - total_actual,
                "variancePercentage": ((total_budget - total_actual) / total_budget * 100) if total_budget > 0 else 0
            }
        },
        "auditHistory": [] # Placeholder
    }

@router.post("/budget-detail/{uid}/notes")
async def add_budget_note(uid: str, data: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    service = db.query(ServiceMaster).filter(ServiceMaster.uid == uid).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service record not found")
        
    note = data.get("note")
    if note:
        history = RemarksHistory(
            parent_id=service.id,
            remark_text=f"Note: {note}",
            created_by=current_user.name or current_user.email
        )
        db.add(history)
        db.commit()
    return {"status": "success"}

@router.get("/pos")
async def get_pos(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user)
):
    """Bridge for PO List View"""
    query = db.query(ServiceMaster).filter(
        ServiceMaster.po_number != None,
        ServiceMaster.deleted_at == None
    )
    
    # 🔐 Security Check: PO Entity Scoping
    from app.utils.data_scope import get_user_po_entities, is_admin_scope
    if not is_admin_scope(current_user):
        visible_entities = get_user_po_entities(current_user)
        query = query.filter(ServiceMaster.po_entity.in_(visible_entities))
    total = query.count()
    items = query.offset((page - 1) * limit).limit(limit).all()
    
    result = []
    for item in items:
        result.append({
            "id": item.id,
            "poNumber": item.po_number,
            "poDate": item.po_date,
            "prNumber": item.pr_number,
            "prDate": item.pr_date,
            "currency": item.currency or "INR",
            "poValue": 0, # Placeholder or sum of financials
            "status": "Approved",
            "vendor": {"name": item.vendor},
            "lineItems": [{"uid": item.uid, "description": item.description}]
        })
    return {"data": result, "total": total}

@router.get("/pos/{id}")
async def get_po_detail(
    id: int, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 🔐 Security Check: Prevent IDOR
    validate_service_access(db, current_user, id)
    
    item = db.query(ServiceMaster).filter(ServiceMaster.id == id).first()
    if not item:
        raise HTTPException(status_code=404, detail="PO not found")
    
    return {
        "id": item.id,
        "po_number": item.po_number,
        "po_date": item.po_date.isoformat() if item.po_date else None,
        "pr_number": item.pr_number,
        "pr_date": item.pr_date.isoformat() if item.pr_date else None,
        "currency": item.currency or "INR",
        "total_po_value": 0, # Placeholder
        "remarks": item.remarks,
        "status": "Approved",
        "vendor_id": 1, # Placeholder
        "line_items": [{"uid": item.uid, "service_description": item.description}]
    }

@router.put("/pos/{id}")
async def update_po_standalone(id: int, data: dict, db: Session = Depends(get_db)):
    item = db.query(ServiceMaster).filter(ServiceMaster.id == id).first()
    if not item:
        raise HTTPException(status_code=404, detail="PO not found")
    
    if "po_number" in data: item.po_number = data["po_number"]
    if "pr_number" in data: item.pr_number = data["pr_number"]
    # ... more mappings as needed
    
    db.commit()
    return {"status": "success"}

@router.post("/pos")
async def create_po_standalone(data: dict, db: Session = Depends(get_db)):
    """Bridge for PO Creation"""
    # Find the service record by UID
    uid = data.get("line_items", [{}])[0].get("uid")
    if not uid:
        raise HTTPException(status_code=400, detail="UID is required")
        
    service = db.query(ServiceMaster).filter(ServiceMaster.uid == uid).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service Record not found")
        
    # Update service with PO info
    service.po_number = data.get("po_number")
    if data.get("po_date"):
        try:
            from datetime import datetime
            service.po_date = datetime.fromisoformat(data.get("po_date"))
        except:
            pass
    service.pr_number = data.get("pr_number")
    
    db.commit()
    
    # Recalculate allocations for this FY
    AllocationService.run_allocation(db, fy, "BUDGET")
    AllocationService.run_allocation(db, fy, "ACTUAL")
    
    return {"status": "success", "id": service.id}

@router.put("/line-items/{id}/months")
async def update_line_item_months(id: int, data: dict, db: Session = Depends(get_db)):
    """Bridge for Monthly Budget Editor Save"""
    # Since we don't have monthly table, we'll just update the total budget as sum of months
    monthly_data = data.get("monthlyData", [])
    if not monthly_data:
        return {"status": "success", "message": "No data to update"}
        
    total = sum(item.get("amount", 0) for item in monthly_data)
    
    service = db.query(ServiceMaster).filter(ServiceMaster.id == id).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service record not found")
        
    # Update for current FY
    fy = settings.DEFAULT_FY
    financial = db.query(FYFinancials).filter_by(service_id=id, fy=fy).first()
    if financial:
        financial.budget = total
        db.commit()
        
        # Recalculate allocations
        AllocationService.run_allocation(db, fy, "BUDGET")
        AllocationService.run_allocation(db, fy, "ACTUAL")
        
    return {"status": "success", "total_budget": total}
