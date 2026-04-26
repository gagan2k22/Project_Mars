"""
Documentation Cleanup and Consolidation Script
Organizes and archives old .md files
"""

import os
import shutil
from datetime import datetime

# Files to KEEP in root
KEEP_IN_ROOT = [
    'README.md',
    'DOCUMENTATION_INDEX.md',
]

# Files to MOVE to docs/archive (historical/temporary documentation)
ARCHIVE_FILES = [
    'BUDGET_TRACKER_EXPORT_FIX.md',
    'CHANGES_COMPLETED.md',
    'CODE_REVIEW_AND_FIXES.md',
    'CODE_REVIEW_SUMMARY.md',
    'COMPARISON_EXPORT_FIX.md',
    'CRITICAL_FIXES_COMPLETED.md',
    'EL_CAPITAN_FINAL_SUMMARY.md',
    'EXECUTION_COMPLETE_SUMMARY.md',
    'EXPORT_EMPTY_RESPONSE_DEBUG.md',
    'EXPORT_FIX_VERIFICATION.md',
    'FINAL_100_PERCENT_COMPLETE.md',
    'PAGINATION_FIX_SUMMARY.md',
    'QUICK_START_FIXED.md',
    'QUICK_START_SECURITY.md',
    'RESTART_BACKEND_NOW.md',
    'RESTORATION_COMPLETE.md',
    'RUN_MIGRATION_FIRST.md',
    'SECURITY_FIXES_APPLIED.md',
    'SERVER_SIDE_FILTERING_COMPLETE.md',
    'VERIFICATION_CHECKLIST.md',
]

# Files to MOVE to docs/ (active documentation)
MOVE_TO_DOCS = [
    ('SECURITY.md', 'docs/SECURITY.md'),
    ('CODE_OWNERSHIP.md', 'docs/ARCHITECTURE.md'),  # Rename
    ('PERFORMANCE_OPTIMIZATION_REPORT.md', 'docs/PERFORMANCE.md'),  # Rename
    ('PRODUCTION_SAFETY_COMPLETE_GUIDE.md', 'docs/PRODUCTION_GUIDE.md'),  # Rename
    ('EL_CAPITAN_FINAL_REPORT.md', 'docs/OPTIMIZATION_REPORT.md'),  # Rename
    ('MIGRATION_LIFECYCLE.md', None),  # Delete (consolidated into MIGRATION_GUIDE.md)
    ('QUICK_START.md', None),  # Delete (consolidated into GETTING_STARTED.md)
]

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    archive_dir = os.path.join(base_dir, 'docs', 'archive')
    docs_dir = os.path.join(base_dir, 'docs')
    
    # Ensure directories exist
    os.makedirs(archive_dir, exist_ok=True)
    os.makedirs(docs_dir, exist_ok=True)
    
    print("=" * 80)
    print(">> DOCUMENTATION CLEANUP AND CONSOLIDATION")
    print("=" * 80)
    
    # Archive old files
    print("\n>> Archiving historical documentation...")
    archived_count = 0
    for filename in ARCHIVE_FILES:
        src = os.path.join(base_dir, filename)
        if os.path.exists(src):
            dst = os.path.join(archive_dir, filename)
            shutil.move(src, dst)
            print(f"   Archived: {filename}")
            archived_count += 1
    
    # Move/rename active documentation
    print("\n>> Organizing active documentation...")
    moved_count = 0
    deleted_count = 0
    for src_name, dst_path in MOVE_TO_DOCS:
        src = os.path.join(base_dir, src_name)
        if os.path.exists(src):
            if dst_path is None:
                # Delete (already consolidated)
                os.remove(src)
                print(f"   Deleted (consolidated): {src_name}")
                deleted_count += 1
            else:
                # Move/rename
                dst = os.path.join(base_dir, dst_path)
                shutil.move(src, dst)
                print(f"   Moved: {src_name} -> {dst_path}")
                moved_count += 1
    
    # Create archive index
    print("\n>> Creating archive index...")
    create_archive_index(archive_dir)
    
    # Summary
    print("\n" + "=" * 80)
    print(f">> COMPLETE:")
    print(f"   - {archived_count} files archived")
    print(f"   - {moved_count} files moved/renamed")
    print(f"   - {deleted_count} files deleted (consolidated)")
    print(f"   - {len(KEEP_IN_ROOT)} files kept in root")
    print("=" * 80)
    
    # List final structure
    print("\n>> Final documentation structure:")
    print("   Root:")
    for f in KEEP_IN_ROOT:
        print(f"     - {f}")
    print("   docs/:")
    for f in os.listdir(docs_dir):
        if f.endswith('.md'):
            print(f"     - {f}")
    print(f"   docs/archive/: {archived_count} files")

def create_archive_index(archive_dir):
    """Create an index file for archived documentation"""
    index_content = f"""# 📚 Archived Documentation

**Last Updated**: {datetime.now().strftime('%Y-%m-%d')}

This directory contains historical documentation files that have been consolidated into the main documentation.

## 📁 Contents

These files are kept for historical reference and audit purposes:

"""
    
    # List all archived files
    files = sorted([f for f in os.listdir(archive_dir) if f.endswith('.md')])
    for filename in files:
        index_content += f"- `{filename}`\n"
    
    index_content += """
## ℹ️ Note

All information from these files has been consolidated into the main documentation:
- `docs/GETTING_STARTED.md` - Setup and quick start
- `docs/MIGRATION_GUIDE.md` - Database migrations
- `docs/SECURITY.md` - Security documentation
- `docs/PRODUCTION_GUIDE.md` - Production deployment
- `docs/PERFORMANCE.md` - Performance optimization
- `docs/ARCHITECTURE.md` - System architecture

---

**System Signature**: `OPEX_MANAGER_ARCHITECTED_BY_GAGAN_SHARMA_2026`
"""
    
    index_path = os.path.join(archive_dir, 'README.md')
    with open(index_path, 'w', encoding='utf-8') as f:
        f.write(index_content)
    
    print(f"   Created: docs/archive/README.md")

if __name__ == "__main__":
    main()
