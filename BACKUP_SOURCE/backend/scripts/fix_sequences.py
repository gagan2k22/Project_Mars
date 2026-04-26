"""
Fix PostgreSQL Sequences After Migration
Resets all auto-increment sequences to prevent duplicate key errors
"""
import psycopg2
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from app.utils.config import settings

def fix_sequences():
    """Reset all PostgreSQL sequences to current max IDs"""
    
    conn = psycopg2.connect(settings.DATABASE_URL)
    cursor = conn.cursor()
    
    print("🔧 Fixing PostgreSQL Sequences...")
    print("")
    
    # Get all tables with serial/identity columns
    cursor.execute("""
        SELECT 
            table_name,
            column_name,
            pg_get_serial_sequence(table_name, column_name) as sequence_name
        FROM information_schema.columns
        WHERE table_schema = 'public'
        AND column_default LIKE 'nextval%'
        ORDER BY table_name;
    """)
    
    sequences = cursor.fetchall()
    
    fixed_count = 0
    for table_name, column_name, sequence_name in sequences:
        if sequence_name:
            try:
                # Get current max ID
                cursor.execute(f'SELECT MAX({column_name}) FROM "{table_name}"')
                max_id = cursor.fetchone()[0]
                
                if max_id is not None:
                    # Reset sequence to max_id
                    cursor.execute(f"SELECT setval('{sequence_name}', {max_id})")
                    print(f"✅ {table_name}.{column_name}: sequence reset to {max_id}")
                    fixed_count += 1
                else:
                    print(f"⚠️ {table_name}.{column_name}: table is empty, skipping")
                    
            except Exception as e:
                print(f"❌ {table_name}.{column_name}: {e}")
    
    conn.commit()
    conn.close()
    
    print("")
    print(f"🎉 Fixed {fixed_count} sequences!")
    print("")

if __name__ == "__main__":
    fix_sequences()
