@router.get("/tracker/net/export")
async def export_net_budget(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    fy: str = Query(settings.DEFAULT_FY, pattern=r"^FY\d{4}$"),
    search: str = Query("", max_length=100),
    filters: str = Query(None, description="JSON string of DataGrid filter model")
):
    """
    Export Net Budget data with all 01, 02 columns as Excel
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
    
    # Fetch all allocations
    allocations = db.query(NetBudgetAllocation).filter(
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type.in_(["BUDGET", "PO_ENTITY"]),
        NetBudgetAllocation.uid.in_(uids)
    ).all()

    # Get all column names
    entity_cols = db.query(NetBudgetAllocation.target_column).filter(
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type.in_(["BUDGET", "PO_ENTITY"])
    ).distinct().all()
    all_col_names = sorted([c[0] for c in entity_cols])

    # Map allocations
    alloc_map = { uid: {"distributions": {}} for uid in uids }
    for a in allocations:
        if a.uid in alloc_map:
            alloc_map[a.uid]["distributions"][a.target_column] = a.allocated_amount

    # Build export data
    scale_factor = 100000 if fy == "FY2025" else 1
    data_list = []
    
    for s in services_db:
        financial = next((f for f in s.financials if f.fy == fy), None)
        gross_budget = (financial.budget if financial else 0.0) * scale_factor
        
        data = alloc_map.get(s.uid, {"distributions": {}})
        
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
        
        # Add all entity columns
        for col in all_col_names:
            amt = data["distributions"].get(col, 0.0)
            scaled_amt = amt * scale_factor
            # Convert column name to readable format: 01_JPM_CORPORATE -> 01 - JPM Corporate
            col_display = col.replace("_", " - ", 1).replace("_", " ").title()
            row[col_display] = scaled_amt
            
        data_list.append(row)
    
    logger.info(f"[EXPORT] Prepared {len(data_list)} rows with {len(all_col_names)} entity columns")
    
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
