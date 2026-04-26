from sqlalchemy import create_engine, text
import json

engine = create_engine('sqlite:///backend/opex.db')
with engine.connect() as conn:
    print("--- FY counts in fy_financials ---")
    result = conn.execute(text('SELECT fy, COUNT(*) FROM fy_financials GROUP BY fy'))
    print(result.fetchall())
    
    print("\n--- Sample UIDs from service_master ---")
    result = conn.execute(text('SELECT uid FROM service_master LIMIT 5'))
    print(result.fetchall())
