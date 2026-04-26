import subprocess
import os
import sys

def main():
    """
    OPEX Manager - Native Windows Launcher
    This executable wraps application.bat for a professional deployment experience.
    """
    # Get the directory where the EXE is located
    if getattr(sys, 'frozen', False):
        # Running as compiled EXE
        base_dir = os.path.dirname(sys.executable)
    else:
        # Running as script
        base_dir = os.path.dirname(os.path.abspath(__file__))
    
    bat_path = os.path.join(base_dir, "application.bat")
    
    if os.path.exists(bat_path):
        # Execute the batch file in the same console
        # Use shell=True to handle the .bat extension correctly on Windows
        try:
            subprocess.call([bat_path], shell=True)
        except Exception as e:
            print(f"Failed to launch application: {e}")
            input("Press Enter to close...")
    else:
        print(f"Error: Could not find '{bat_path}'")
        print("Please ensure application.bat is in the same folder as this executable.")
        input("Press Enter to close...")

if __name__ == "__main__":
    main()
