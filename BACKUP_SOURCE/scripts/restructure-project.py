import os
import shutil
from pathlib import Path

def create_dirs(base_path, directories):
    for d in directories:
        p = Path(base_path) / d
        p.mkdir(parents=True, exist_ok=True)
        print(f"Created directory: {p}")

def move_files(moves):
    for src, dst in moves.items():
        src_path = Path(src)
        dst_path = Path(dst)
        
        if not src_path.exists():
            print(f"Skipping (not found): {src}")
            continue
            
        # Ensure destination directory exists
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            if src_path.is_dir():
                # If destination exists and is a directory, move contents instead of directory itself
                # or handle renaming
                shutil.move(str(src_path), str(dst_path))
            else:
                shutil.move(str(src_path), str(dst_path))
            print(f"Moved: {src} -> {dst}")
        except Exception as e:
            print(f"Error moving {src} to {dst}: {e}")

def main():
    base_dir = Path(os.getcwd())
    print(f"Starting project restructuring in {base_dir}")

    # 1. Define new directory structure
    new_dirs = [
        "backend/app/api/v1/endpoints",
        "backend/app/core",
        "backend/app/models",
        "backend/app/services",
        "backend/app/utils",
        "backend/app/migrations",
        "backend/tests/unit",
        "backend/tests/integration",
        "backend/tests/e2e",
        "backend/scripts/migration",
        "backend/scripts/maintenance",
        "backend/scripts/development",
        "backend/data/database",
        "backend/data/backups",
        "backend/data/uploads",
        "backend/data/exports",
        "backend/logs",
        "docs/user-guide",
        "docs/developer",
        "docs/deployment",
        "docs/security",
        "docs/architecture",
        "docs/api",
        "scripts/setup",
        "scripts/deployment",
        "scripts/maintenance",
        "scripts/development",
        "docker",
        "k8s",
        "tests/e2e",
        "tests/performance",
        ".github/workflows"
    ]

    create_dirs(base_dir, new_dirs)

    # 2. Define moves
    moves = {
        # Backend app reorganization
        "backend/app/routers": "backend/app/api/v1/endpoints",
        "backend/app/database.py": "backend/app/core/database.py",
        "backend/app/utils/config.py": "backend/app/core/config.py",
        "backend/app/utils/security.py": "backend/app/core/security.py",
        "backend/app/utils/logger.py": "backend/app/core/logger.py",
        
        # Backend scripts reorganization
        "backend/scripts/export_sqlite_to_postgres.py": "backend/scripts/migration/export_sqlite_to_postgres.py",
        "backend/scripts/create_postgres_schema.py": "backend/scripts/migration/create_postgres_schema.py",
        "backend/scripts/import_to_postgres.py": "backend/scripts/migration/import_to_postgres.py",
        "backend/scripts/verify_postgres_migration.py": "backend/scripts/migration/verify_postgres_migration.py",
        "backend/scripts/seed.py": "backend/scripts/development/seed.py",
        "backend/scripts/setup_test_users.py": "backend/scripts/development/setup_test_users.py",
        "backend/scripts/create_tables.py": "backend/scripts/development/create_tables.py",
        
        # Backend data reorganization
        "backend/opex.db": "backend/data/database/opex.db",
        "backend/opex.db-shm": "backend/data/database/opex.db-shm",
        "backend/opex.db-wal": "backend/data/database/opex.db-wal",
        "backend/backups": "backend/data/backups",
        "backend/uploads": "backend/data/uploads",
        
        # Root scripts setup
        "migrate-to-postgres.ps1": "scripts/setup/migrate-to-postgres.ps1",
        "restore-dependencies.bat": "scripts/setup/restore-dependencies.bat",
        "setup-redis.bat": "scripts/setup/setup-redis.bat",
        "update-dependencies.bat": "scripts/setup/update-dependencies.bat",
        
        # Root scripts deployment
        "deploy.sh": "scripts/deployment/deploy.sh",
        "docker-logs.bat": "scripts/deployment/docker-logs.bat",
        "docker-start.bat": "scripts/deployment/docker-start.bat",
        "docker-stop.bat": "scripts/deployment/docker-stop.bat",
        "application.spec": "scripts/maintenance/application.spec",
        "application.bat": "scripts/maintenance/application.bat",
        "application.exe": "scripts/maintenance/application.exe",
        
        # Root scripts maintenance
        "apply_headers.py": "scripts/maintenance/apply_headers.py",
        "organize_docs.py": "scripts/maintenance/organize_docs.py",
        "launcher.py": "scripts/maintenance/launcher.py",
        "manage.bat": "scripts/maintenance/manage.bat",
        "start-server.bat": "scripts/maintenance/start-server.bat",
        "build": "scripts/maintenance/build_artifacts",
        "dist": "scripts/maintenance/build_artifacts",
        
        # Root scripts development
        "check_db_fy.py": "scripts/development/check_db_fy.py",
        "debug_query.py": "scripts/development/debug_query.py",
        "dump_logs.py": "scripts/development/dump_logs.py",
        "test_all_apis.py": "scripts/development/test_all_apis.py",
        "test_tracker_api.py": "scripts/development/test_tracker_api.py",
        "test_tracker_large.py": "scripts/development/test_tracker_large.py",
        "test_upload.py": "scripts/development/test_upload.py",
        "test-login.bat": "scripts/development/test-login.bat",
        "Default credentials.txt": "scripts/development/Default credentials.txt",
        "fast-run.bat": "scripts/development/fast-run.bat",
        "restart_servers.ps1": "scripts/development/restart_servers.ps1",
        
        # Documentation
        "CODE_OWNERSHIP_HEADER.txt": "docs/architecture/CODE_OWNERSHIP_HEADER.txt",
        "DOCUMENTATION_CONSOLIDATION_SUMMARY.md": "docs/architecture/DOCUMENTATION_CONSOLIDATION_SUMMARY.md",
        "DOCUMENTATION_INDEX.md": "docs/README.md",
        "SECURITY_ACTIVATION_PLAN.md": "docs/security/SECURITY_ACTIVATION_PLAN.md",
        "ZERO_DATA_LOSS_VERIFICATION.md": "docs/architecture/ZERO_DATA_LOSS_VERIFICATION.md",
        "ZERO_DATA_LOSS_IMPLEMENTATION_PLAN.md": "docs/architecture/ZERO_DATA_LOSS_IMPLEMENTATION_PLAN.md",
        ".gemini": "docs/internal",
        ".env.example": "backend/.env.example",
        ".env.production.example": "backend/.env.production.example"
    }

    move_files(moves)

    # 3. Create missing __init__.py files
    init_files = [
        "backend/app/api/__init__.py",
        "backend/app/api/v1/__init__.py",
        "backend/app/api/v1/endpoints/__init__.py",
        "backend/app/core/__init__.py",
    ]
    
    for init in init_files:
        p = Path(base_dir) / init
        if not p.exists():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.touch()
            print(f"Created init file: {p}")

    # 4. Create the main router file
    router_file = Path(base_dir) / "backend/app/api/v1/router.py"
    if not router_file.exists():
        with open(router_file, "w") as f:
            f.write("# Main API Router v1\n")
            f.write("from fastapi import APIRouter\n")
            f.write("from app.api.v1.endpoints import auth, budgets, reports, master, ui, audit, users, imports, notifications, admin\n\n")
            f.write("api_router = APIRouter()\n\n")
            f.write("api_router.include_router(auth.router, prefix='/auth', tags=['auth'])\n")
            f.write("api_router.include_router(budgets.router, prefix='/budgets', tags=['budgets'])\n")
            f.write("api_router.include_router(reports.router, prefix='/reports', tags=['reports'])\n")
            f.write("api_router.include_router(master.router, prefix='/master', tags=['master'])\n")
            f.write("api_router.include_router(ui.router, prefix='/ui', tags=['ui'])\n")
            f.write("api_router.include_router(audit.router, prefix='/audit', tags=['audit'])\n")
            f.write("api_router.include_router(users.router, prefix='/users', tags=['users'])\n")
            f.write("api_router.include_router(imports.router, prefix='/imports', tags=['imports'])\n")
            f.write("api_router.include_router(notifications.router, prefix='/notifications', tags=['notifications'])\n")
            f.write("api_router.include_router(admin.router, prefix='/admin', tags=['admin'])\n")
        print(f"Created router file: {router_file}")

    print("Restructuring completed.")

if __name__ == "__main__":
    main()
