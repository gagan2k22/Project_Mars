from app.database import SessionLocal
from app.models.schemas import ServiceMaster, FYFinancials

db = SessionLocal()
try:
    print("Sample FY2024 UIDs:")
    fy24_services = db.query(ServiceMaster).filter(ServiceMaster.financials.any(FYFinancials.fy == 'FY2024')).limit(10).all()
    for s in fy24_services:
        print(f"UID: {s.uid}")
finally:
    db.close()
