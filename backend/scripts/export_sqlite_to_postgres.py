"""
Smart SQLite to PostgreSQL export with schema matching
Automatically skips columns that don't exist in target schema
"""
import sqlite3
import json
import psycopg2
from datetime import datetime
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))
from app.utils.config import settings

def get_postgres_schema():
    """Get PostgreSQL table schemas"""
    conn = psycopg2.connect(settings.DATABASE_URL)
    cursor = conn.cursor()
    
    schemas = {}
    
    # Get all tables
    cursor.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
    """)
    tables = [row[0] for row in cursor.fetchall()]
    
    # Get columns for each table
    for table in tables:
        cursor.execute(f"""
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_name = '{table}'
            ORDER BY ordinal_position
        """)
        schemas[table] = {row[0]: row[1] for row in cursor.fetchall()}
    
    conn.close()
    return schemas

def export_sqlite_data():
    """Export SQLite data matching PostgreSQL schema"""
    
    # Paths
    sqlite_db = Path(__file__).parent.parent / "opex.db"
    output_file = Path(__file__).parent / "sqlite_export.sql"
    
    print("🔄 Starting Smart SQLite export...")
    print(f"📂 Source: {sqlite_db}")
    print(f"📂 Output: {output_file}")
    
    if not sqlite_db.exists():
        print(f"❌ SQLite database not found: {sqlite_db}")
        return None, 0
    
    # Get PostgreSQL schema
    print("📋 Loading PostgreSQL schema...")
    pg_schemas = get_postgres_schema()
    print(f"✅ Found {len(pg_schemas)} tables in PostgreSQL")
    
    # Connect to SQLite
    conn = sqlite3.connect(str(sqlite_db))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Get all tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    tables = [row[0] for row in cursor.fetchall()]
    
    print(f"📊 Found {len(tables)} tables in SQLite")
    
    total_rows = 0
    export_data = {}
    skipped_columns = {}
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("-- Smart SQLite to PostgreSQL Export\n")
        f.write(f"-- Generated: {datetime.now().isoformat()}\n")
        f.write("-- Schema-matched export\n\n")
        
        f.write("BEGIN;\n\n")
        
        for table in tables:
            if table not in pg_schemas:
                print(f"\n⚠️ Skipping table: {table} (not in PostgreSQL schema)")
                continue
                
            print(f"\n📋 Exporting table: {table}")
            
            # Get SQLite table schema
            cursor.execute(f"PRAGMA table_info({table})")
            sqlite_cols = {row[1]: row[2] for row in cursor.fetchall()}
            
            # Match columns with PostgreSQL
            pg_cols = pg_schemas[table]
            matched_cols = [col for col in sqlite_cols.keys() if col in pg_cols]
            skipped = [col for col in sqlite_cols.keys() if col not in pg_cols]
            
            if skipped:
                skipped_columns[table] = skipped
                print(f"   ⚠️ Skipping columns: {', '.join(skipped)}")
            
            # Boolean column detection
            boolean_patterns = ['is_', 'has_', 'can_', 'should_', 'will_']
            boolean_keywords = ['active', 'deleted', 'locked', 'approved', 'archived', 'enabled', 'disabled', 'verified', 'confirmed', 'published']
            boolean_cols = {col for col in matched_cols if any(col.startswith(p) for p in boolean_patterns) or col in boolean_keywords}
            
            # Get row count
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            row_count = cursor.fetchone()[0]
            print(f"   Rows: {row_count}")
            print(f"   Columns: {len(matched_cols)}/{len(sqlite_cols)}")
            
            if row_count == 0:
                f.write(f"-- Table {table}: 0 rows (skipped)\n\n")
                continue
            
            # Export data with matched columns only
            cols_str = ', '.join([f'"{c}"' for c in matched_cols])
            cursor.execute(f"SELECT {cols_str} FROM {table}")
            rows = cursor.fetchall()
            
            export_data[table] = row_count
            total_rows += row_count
            
            # Write INSERT statements
            f.write(f"-- Table: {table} ({row_count} rows, {len(matched_cols)} columns)\n")
            
            for row in rows:
                values = []
                for i, col in enumerate(matched_cols):
                    val = row[i]
                    if val is None:
                        values.append('NULL')
                    elif col in boolean_cols and isinstance(val, int):
                        # Convert SQLite boolean (0/1) to PostgreSQL boolean
                        values.append('true' if val else 'false')
                    elif isinstance(val, (int, float)):
                        values.append(str(val))
                    elif isinstance(val, str):
                        # Escape single quotes
                        escaped = val.replace("'", "''")
                        values.append(f"'{escaped}'")
                    else:
                        # Handle other types
                        escaped = str(val).replace("'", "''")
                        values.append(f"'{escaped}'")
                
                cols_insert = ', '.join([f'"{c}"' for c in matched_cols])
                vals_str = ', '.join(values)
                f.write(f'INSERT INTO "{table}" ({cols_insert}) VALUES ({vals_str});\n')
            
            f.write("\n")
        
        f.write("COMMIT;\n")
    
    conn.close()
    
    # Write summary
    summary_file = Path(__file__).parent / "export_summary.json"
    with open(summary_file, 'w') as f:
        json.dump({
            'export_date': datetime.now().isoformat(),
            'total_tables': len(export_data),
            'total_rows': total_rows,
            'tables': export_data,
            'skipped_columns': skipped_columns
        }, f, indent=2)
    
    print("\n" + "="*60)
    print("✅ Export completed successfully!")
    print(f"📊 Total tables: {len(export_data)}")
    print(f"📊 Total rows: {total_rows}")
    if skipped_columns:
        print(f"⚠️ Skipped columns in {len(skipped_columns)} tables")
    print(f"📂 SQL file: {output_file}")
    print(f"📂 Summary: {summary_file}")
    print("="*60)
    
    return output_file, total_rows

if __name__ == "__main__":
    export_sqlite_data()
