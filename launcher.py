import os
import subprocess
import sys
import webbrowser

def main():
    print("========================================================")
    print("  OPEX MANAGER - AUTO INSTALLER & EXECUTABLE LAUNCHER (VERSION 2)")
    print("========================================================")
    
    base_dir = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    if getattr(sys, 'frozen', False):
        base_dir = os.path.dirname(sys.executable)
    os.chdir(base_dir)

    print("[1/6] Checking required environments...")
    # Check Python
    try:
        subprocess.check_output(["python", "--version"], shell=True)
    except Exception:
        print("[!] Python is not installed or not in PATH.")
        if os.path.exists("python-3.11.9-amd64.exe"):
            print("Attempting to install Python...")
            subprocess.call(["python-3.11.9-amd64.exe", "/quiet", "InstallAllUsers=1", "PrependPath=1"])
        else:
            input("Press Enter to exit...")
            sys.exit(1)

    # Check Node.js
    try:
        subprocess.check_output("npm -v", shell=True)
    except Exception:
        print("[!] Node.js (npm) is not installed. Please install Node.js.")
        input("Press Enter to exit...")
        sys.exit(1)

    print("[2/6] Setting up Docker & Redis...")
    if os.path.exists("docker-start.bat"):
        subprocess.call(["docker-start.bat"], shell=True)
    if os.path.exists("setup-redis.bat"):
        subprocess.call(["setup-redis.bat"], shell=True)

    print("[3/6] Installing root dependencies...")
    subprocess.call(["npm", "install", "--silent"], shell=True)

    print("[4/6] Installing backend dependencies...")
    subprocess.call(["python", "-m", "pip", "install", "-r", "backend/requirements.txt", "--quiet"], shell=True)

    print("[5/6] Installing frontend dependencies...")
    os.chdir("frontend")
    subprocess.call(["npm", "install", "--legacy-peer-deps", "--silent"], shell=True)
    os.chdir("..")

    print("[6/6] Starting application and opening browser...")
    webbrowser.open("http://localhost:5173")
    
    try:
        subprocess.call(["npm", "run", "dev"], shell=True)
    except KeyboardInterrupt:
        pass

if __name__ == "__main__":
    main()
