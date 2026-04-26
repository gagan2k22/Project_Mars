from sqlalchemy import create_engine, text, or_
from sqlalchemy.orm import Session, sessionmaker, joinedload
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

from app.database import engine
from app.models.schemas import ServiceMaster, FYFinancials

SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

fy = "FY2025"
fy_short = fy.replace("FY20", "FY")

print(f"Checking for fy={fy}, fy_short={fy_short}")

query = db.query(ServiceMaster).options(joinedload(ServiceMaster.financials))
query = query.filter(
    or_(
        ServiceMaster.financials.any(FYFinancials.fy == fy),
        ServiceMaster.uid.ilike(f"%{fy_short}%")
    )
)

count = query.count()
print(f"Total count from SQLAlchemy query: {count}")

if count > 0:
    first = query.first()
    print(f"First UID: {first.uid}")
    print(f"Financials: {[f.fy for f in first.financials]}")
else:
    print("No rows found!")
    # Check why
    sample = db.query(ServiceMaster).first()
    if sample:
        print(f"Sample UID: {sample.uid}")
        print(f"Sample Financials: {[f.fy for f in sample.financials]}")
    else:
        print("ServiceMaster table is empty!")
