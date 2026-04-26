import sqlite3
import os

db_path = "opex.db"
if os.path.exists(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT uid, service_type, allocation_basis, po_entity FROM service_master LIMIT 10")
    rows = cursor.fetchall()
    print("UID | Service Type | Allocation Basis | PO Entity")
    for r in rows:
        print(f"{r[0]} | {r[1]} | {r[2]} | {r[3]}")
    conn.close()
else:
    print(f"DB not found at {db_path}")
