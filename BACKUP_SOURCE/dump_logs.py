from sqlalchemy import create_engine, text
import json

engine = create_engine('sqlite:///backend/opex.db')
with engine.connect() as conn:
    result = conn.execute(text('SELECT * FROM import_logs ORDER BY id DESC LIMIT 10'))
    rows = [dict(zip(result.keys(), row)) for row in result]
    print(json.dumps(rows, indent=2, default=str))
