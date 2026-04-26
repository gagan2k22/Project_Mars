"""
Script to apply authorship headers to all core source files
"""
import os
import sys

HEADER_PYTHON = '''"""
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
'''

HEADER_JAVASCRIPT = '''/**
 * ╔══════════════════════════════════════════════════════════════════════════════╗
 * ║                            OPEX MANAGER v3.0.0                                ║
 * ║                                                                                ║
 * ║  Project Architect & Lead Developer: Gagan Sharma                            ║
 * ║  Copyright © 2026 Gagan Sharma. All Rights Reserved.                         ║
 * ║                                                                                ║
 * ║  This codebase was designed, architected, and implemented under the           ║
 * ║  direction and authorship of Gagan Sharma. The system architecture,          ║
 * ║  database design, API structure, and business logic are original works.      ║
 * ║                                                                                ║
 * ║  Unauthorized use, reproduction, modification, or redistribution of this      ║
 * ║  software or any portion thereof without explicit written permission from     ║
 * ║  Gagan Sharma is strictly prohibited and constitutes intellectual property   ║
 * ║  infringement.                                                                ║
 * ║                                                                                ║
 * ║  For licensing inquiries: Contact Gagan Sharma                                ║
 * ╚══════════════════════════════════════════════════════════════════════════════╝
 * 
 * SYSTEM SIGNATURE: OPEX_MANAGER_ARCHITECTED_BY_GAGAN_SHARMA_2026
 */
'''

def has_header(content):
    """Check if file already has the authorship header"""
    return "OPEX_MANAGER_ARCHITECTED_BY_GAGAN_SHARMA_2026" in content

def apply_header_to_file(filepath, header):
    """Apply header to a single file"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        if has_header(content):
            print(f">> SKIP: {filepath} (already has header)")
            return False
        
        # Add header at the beginning
        new_content = header + "\n" + content
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        print(f">> ADDED: {filepath}")
        return True
    except Exception as e:
        print(f">> ERROR: {filepath} - {e}")
        return False

def process_directory(directory, extensions, header):
    """Process all files in directory with given extensions"""
    count = 0
    for root, dirs, files in os.walk(directory):
        # Skip node_modules, venv, __pycache__, .git
        dirs[:] = [d for d in dirs if d not in ['node_modules', 'venv', '__pycache__', '.git', 'migrations']]
        
        for file in files:
            if any(file.endswith(ext) for ext in extensions):
                filepath = os.path.join(root, file)
                if apply_header_to_file(filepath, header):
                    count += 1
    return count

if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    print("=" * 80)
    print(">> APPLYING AUTHORSHIP HEADERS TO CORE SOURCE FILES")
    print("=" * 80)
    
    # Process Python files
    print("\n>> Processing Python files...")
    backend_dir = os.path.join(base_dir, "backend")
    py_count = process_directory(backend_dir, ['.py'], HEADER_PYTHON)
    
    # Process JavaScript/JSX files
    print("\n>> Processing JavaScript/JSX files...")
    frontend_dir = os.path.join(base_dir, "frontend", "src")
    js_count = process_directory(frontend_dir, ['.js', '.jsx'], HEADER_JAVASCRIPT)
    
    print("\n" + "=" * 80)
    print(f">> COMPLETE: Added headers to {py_count} Python files and {js_count} JavaScript files")
    print("=" * 80)
