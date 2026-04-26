import os
import re
from pathlib import Path

def update_file_content(file_path, mappings):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        new_content = content
        for pattern, replacement in mappings.items():
            new_content = re.sub(pattern, replacement, new_content)
            
        if new_content != content:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            print(f"Updated imports in: {file_path}")
            return True
    except Exception as e:
        print(f"Error updating {file_path}: {e}")
    return False

def main():
    base_dir = Path(os.getcwd())
    print(f"Starting import updates in {base_dir}")

    # Regex patterns for Python imports
    # Note: Using \b for word boundaries and handling both 'from app.X import Y' and 'import app.X'
    python_mappings = {
        r'from app\.database': r'from app.core.database',
        r'import app\.database': r'import app.core.database',
        
        r'from app\.utils\.config': r'from app.core.config',
        r'import app\.utils\.config': r'import app.core.config',
        
        r'from app\.utils\.security': r'from app.core.security',
        r'import app\.utils\.security': r'import app.core.security',
        
        r'from app\.utils\.logger': r'from app.core.logger',
        r'import app\.utils\.logger': r'import app.core.logger',
        
        r'from app\.routers': r'from app.api.v1.endpoints',
        r'import app\.routers': r'import app.api.v1.endpoints',
        
        # Handle specific models/schemas if needed
        # r'from app\.models\.schemas': r'from app.models.schemas', # No change needed based on plan
    }

    # Files to scan
    backend_dir = base_dir / "backend"
    py_files = list(backend_dir.glob("**/*.py"))
    
    # Root scripts that might have imports
    root_py_files = list(base_dir.glob("*.py"))
    
    all_files = py_files + root_py_files

    updated_count = 0
    for file_path in all_files:
        if "__pycache__" in str(file_path):
            continue
        if update_file_content(file_path, python_mappings):
            updated_count += 1

    # Special case for main.py to use the new router if suitable, 
    # but for now we'll just let the regex handle the import path update.
    # main.py change: from app.routers import ... -> from app.api.v1.endpoints import ...

    print(f"Import updates completed. {updated_count} files updated.")

if __name__ == "__main__":
    main()
