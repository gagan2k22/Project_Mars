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

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
import sys
import os

# Add parent dir to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import Base, engine
from app.models.schemas import ServiceMaster, BOARow, BudgetHeadMaster

SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

print("--- Database Stats ---")
try:
    services = db.query(ServiceMaster).count()
    print(f"ServiceMaster Rows (Tracker): {services}")

    boa = db.query(BOARow).count()
    print(f"BOARow Rows (Allocation Base): {boa}")

    heads = db.query(BudgetHeadMaster).count()
    print(f"BudgetHeadMaster Rows: {heads}")

    # Check for recent data
    if services > 0:
        last = db.query(ServiceMaster).order_by(ServiceMaster.id.desc()).first()
        print(f"Last Service Entry: {last.uid} - {last.service}")

except Exception as e:
    print(f"Error: {e}")
finally:
    db.close()
