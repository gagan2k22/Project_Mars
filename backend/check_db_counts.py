from app.database import SessionLocal
from app.models.schemas import ServiceMaster, FYFinancials

db = SessionLocal()
try:
    total = db.query(ServiceMaster).count()
    fy24 = db.query(ServiceMaster).filter(ServiceMaster.financials.any(FYFinancials.fy == 'FY2024')).count()
    fy25 = db.query(ServiceMaster).filter(ServiceMaster.financials.any(FYFinancials.fy == 'FY2025')).count()
    fy26 = db.query(ServiceMaster).filter(ServiceMaster.financials.any(FYFinancials.fy == 'FY2026')).count()
    
    print(f"Total Services: {total}")
    print(f"FY2024 records: {fy24}")
    print(f"FY2025 records: {fy25}")
    print(f"FY2026 records: {fy26}")
finally:
    db.close()
