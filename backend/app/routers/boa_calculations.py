from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.schemas import BudgetCalculation, BOAAllocation, ServiceMaster, PivotTowerSummary
from app.utils.security import get_current_user
from typing import List, Optional

router = APIRouter()

ENTITIES = [
    'jpm_corporate', 'jphi_corporate', 'biosys_bengaluru', 'biosys_noida',
    'biosys_greater_noida', 'biosys_api', 'jgl_dosage', 'jgl_ibp', 'cadista_dosage',
    'jdi_radio_pharma', 'jdi_radiopharmacies', 'jhs_gp_cmo', 'jhs_llc_cmo',
    'jhs_llc_allergy', 'ingrevia', 'jil_jacpl', 'jfl', 'consumer', 'jti', 'jogpl', 'enpro'
]

ENTITY_LABELS = {
    'jpm_corporate': 'JPM Corporate',
    'jphi_corporate': 'JPHI Corporate',
    'biosys_bengaluru': 'Biosys - Bengaluru',
    'biosys_noida': 'Biosys - Noida',
    'biosys_greater_noida': 'Biosys - Greater Noida',
    'biosys_api': 'Pharmova - API',
    'jgl_dosage': 'JGL - Dosage',
    'jgl_ibp': 'JGL - IBP',
    'cadista_dosage': 'Cadista - Dosage',
    'jdi_radio_pharma': 'JDI - Radio Pharmaceuticals',
    'jdi_radiopharmacies': 'JDI - Radiopharmacies',
    'jhs_gp_cmo': 'JHS GP CMO',
    'jhs_llc_cmo': 'JHS LLC - CMO',
    'jhs_llc_allergy': 'JHS LLC - Allergy',
    'ingrevia': 'Ingrevia',
    'jil_jacpl': 'JIL - JACPL',
    'jfl': 'JFL',
    'consumer': 'Consumer',
    'jti': 'JTI',
    'jogpl': 'JOGPL',
    'enpro': 'Enpro'
}

def safe_getattr(model, col_name: str):
    """Safely retrieves SQLAlchemy column attribute avoiding SQL injection mapping."""
    if col_name not in ENTITIES:
        raise ValueError(f"Invalid column identifier: {col_name}")
    return getattr(model, col_name)

# ==============================================================================
# CALCULATIONS ENHANCED ROUTES
# ==============================================================================

@router.get("/calculations")
def get_calculations(
    period: Optional[str] = None,
    uid: Optional[str] = None,
    tower: Optional[str] = None,
    entity: Optional[str] = None,
    search: Optional[str] = None,
    page: int = 1,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    query = db.query(BudgetCalculation)
    
    if period: query = query.filter(BudgetCalculation.period == period)
    if uid: query = query.filter(BudgetCalculation.uid == uid)
    if tower: query = query.filter(BudgetCalculation.tower == tower)
    if entity: query = query.filter(BudgetCalculation.po_entity == entity)
    
    if search:
        s = f"%{search}%"
        query = query.filter(
            BudgetCalculation.uid.like(s) |
            BudgetCalculation.vendor.like(s) |
            BudgetCalculation.service_description.like(s)
        )
        
    lim = min(limit, 500)
    offset = (max(page, 1) - 1) * lim
    total = query.count()
    
    rows = query.order_by(BudgetCalculation.period, BudgetCalculation.tower, BudgetCalculation.vendor).offset(offset).limit(lim).all()
    
    return {
        "data": rows,
        "total": total,
        "page": page,
        "limit": lim,
        "pages": (total + lim - 1) // lim
    }

@router.get("/calculations/summary")
def get_calculations_summary(period: Optional[str] = None, db: Session = Depends(get_db)):
    periods = [period] if period else ['FY27 Budget', 'FY26 Budget', 'FY26 Actual', 'FY25 Actual']
    result = {}
    
    for p in periods:
        aggs = [func.sum(BudgetCalculation.total_budget).label("grand_total")]
        for e in ENTITIES:
            aggs.append(func.round(func.sum(safe_getattr(BudgetCalculation, e)), 2).label(e))
            
        row = db.query(*aggs).filter(BudgetCalculation.period == p).first()
        totals = dict(row._mapping) if row else {e: 0.0 for e in ENTITIES + ['grand_total']}
        
        # Tower distribution
        tower_data = db.query(
            BudgetCalculation.tower,
            func.round(func.sum(BudgetCalculation.total_budget), 2).label('total'),
            func.count().label('contracts')
        ).filter(BudgetCalculation.period == p).group_by(BudgetCalculation.tower).order_by(func.sum(BudgetCalculation.total_budget).desc()).all()
        
        result[p] = {
            "totals": totals,
            "byTower": [dict(t._mapping) for t in tower_data]
        }
        
    return result

@router.get("/calculations/entity-view/{uid}")
def get_calculations_entity_view(uid: str, db: Session = Depends(get_db)):
    rows = db.query(BudgetCalculation).filter(BudgetCalculation.uid == uid).order_by(BudgetCalculation.period).all()
    if not rows:
        raise HTTPException(status_code=404, detail="Not found")
        
    contract = db.query(ServiceMaster).filter(ServiceMaster.uid == uid).first()
    return {"contract": contract, "calculations": rows}

@router.get("/calculations/entity-spend")
def get_calculations_entity_spend(db: Session = Depends(get_db)):
    aggs = [BudgetCalculation.period]
    for e in ENTITIES:
        aggs.append(func.round(func.sum(safe_getattr(BudgetCalculation, e)), 2).label(e))
        
    result = db.query(*aggs).group_by(BudgetCalculation.period).order_by(BudgetCalculation.period).all()
    return [dict(r._mapping) for r in result]

@router.get("/calculations/yoy-by-entity")
def get_calculations_yoy_by_entity(db: Session = Depends(get_db)):
    periods = ['FY25 Actual', 'FY26 Budget', 'FY26 Actual', 'FY27 Budget']
    result = []
    
    for idx, e in enumerate(ENTITIES):
        row = {"entity": ENTITY_LABELS[e], "entity_key": e}
        for p in periods:
            key = p.replace(' ', '_').lower()
            val = db.query(func.round(func.sum(safe_getattr(BudgetCalculation, e)), 2)).filter(BudgetCalculation.period == p).scalar()
            row[key] = val or 0.0
        result.append(row)
        
    return result

# ==============================================================================
# BOA ENHANCED ROUTES
# ==============================================================================

@router.get("/boa")
def get_boa(period: Optional[str] = None, db: Session = Depends(get_db)):
    if period:
        rows = db.query(BOAAllocation).filter(BOAAllocation.period == period).order_by(BOAAllocation.vendor_service).all()
    else:
        rows = db.query(BOAAllocation).order_by(BOAAllocation.period, BOAAllocation.vendor_service).all()
        
    periods = db.query(BOAAllocation.period).distinct().order_by(BOAAllocation.period).all()
    
    return {
        "data": rows,
        "periods": [p[0] for p in periods]
    }

@router.get("/boa/entity-comparison")
def get_boa_entity_comparison(basis: Optional[str] = None, db: Session = Depends(get_db)):
    if not basis:
        bases = db.query(BOAAllocation.vendor_service).filter(BOAAllocation.period == "FY27B").distinct().order_by(BOAAllocation.vendor_service).all()
        return {"bases": [b[0] for b in bases]}
        
    rows = db.query(BOAAllocation).filter(BOAAllocation.vendor_service == basis).order_by(BOAAllocation.period).all()
    return rows

@router.get("/boa/summary")
def get_boa_summary(db: Session = Depends(get_db)):
    aggs = [BOAAllocation.period]
    for e in ENTITIES:
        aggs.append(func.round(func.sum(safe_getattr(BOAAllocation, e)), 2).label(e))
    aggs.append(func.count().label('basis_count'))
    
    result = db.query(*aggs).group_by(BOAAllocation.period).order_by(BOAAllocation.period).all()
    return [dict(r._mapping) for r in result]

@router.get("/boa/headcount-trend")
def get_boa_headcount_trend(db: Session = Depends(get_db)):
    rows = db.query(
        BOAAllocation.period,
        BOAAllocation.vendor_service,
        BOAAllocation.total_count,
        BOAAllocation.basis_of_allocation
    ).filter(BOAAllocation.basis_of_allocation.in_(['Employee Count', 'Mailbox', 'EndPoints', 'End Points'])).order_by(
        BOAAllocation.basis_of_allocation, BOAAllocation.period
    ).all()
    
    return [dict(r._mapping) for r in rows]

# ==============================================================================
# PIVOT TOWER SUMMARY (REPORTING FIX)
# ==============================================================================

@router.get("/pivot-summary")
def get_pivot_summary(db: Session = Depends(get_db)):
    rows = db.query(PivotTowerSummary).order_by(PivotTowerSummary.fy27_budget.desc()).all()
    return [{"tower": r.tower, "fy26_actual": r.fy26_actual, "fy27_budget": r.fy27_budget, 
             "existing_budget": r.existing_budget, "new_initiatives": r.new_initiatives, 
             "increase_existing": r.increase_existing, "total_pct_increase": r.total_pct_increase} for r in rows]

