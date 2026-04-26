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
backend/app/routers/reports.py
Reporting and Dashboard endpoints
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.schemas import FYFinancials, ServiceMaster

router = APIRouter()

@router.get("/dashboard")
async def get_dashboard_summary(db: Session = Depends(get_db)):
    """
    Fetch high-level financial summary
    """
    stats = db.query(
        func.sum(FYFinancials.budget).label("total_budget"),
        func.sum(FYFinancials.actuals).label("total_actuals")
    ).first()
    
    # Tower-wise spend
    tower_stats = db.query(
        ServiceMaster.tower,
        func.sum(FYFinancials.actuals).label("spend")
    ).join(FYFinancials).group_by(ServiceMaster.tower).all()
    
    # Vendor-wise spend
    vendor_stats = db.query(
        ServiceMaster.vendor,
        func.sum(FYFinancials.actuals).label("spend")
    ).join(FYFinancials).group_by(ServiceMaster.vendor).all()

    return {
        "summary": {
            "budget": stats.total_budget or 0,
            "actuals": stats.total_actuals or 0,
            "variance": (stats.total_budget or 0) - (stats.total_actuals or 0),
            "utilization": round(((stats.total_actuals or 0) / (stats.total_budget or 1)) * 100, 1) if stats.total_budget else 0
        },
        "towerWise": [{"tower": ts.tower, "budget": ts.spend} for ts in tower_stats],
        "vendorWise": [{"vendor": vs.vendor, "actuals": vs.spend} for vs in vendor_stats],
        "monthlyTrend": [] # Mocked for now
    }
