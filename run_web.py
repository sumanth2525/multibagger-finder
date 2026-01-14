"""
Run Web Dashboard - Starts both API server and web frontend
"""

import subprocess
import sys
import os
import time
import webbrowser
from pathlib import Path

def check_dependencies():
    """Check if required dependencies are installed"""
    try:
        import fastapi
        import uvicorn
        return True
    except ImportError:
        print("⚠️  Missing dependencies. Installing...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], 
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print("✅ Dependencies installed")
            return True
        except Exception as e:
            print(f"❌ Failed to install dependencies: {e}")
            print("   Please run manually: pip install -r requirements.txt")
            return False

def start_api_server():
    """Start FastAPI server"""
    print("🚀 Starting FastAPI server...")
    api_dir = Path(__file__).parent / "src" / "api"
    original_dir = os.getcwd()
    
    if not api_dir.exists():
        print(f"❌ API directory not found: {api_dir}")
        return None
    
    try:
        os.chdir(api_dir)
        
        # Start uvicorn server in background
        if sys.platform == "win32":
            # Windows: Start in new console window
            process = subprocess.Popen(
                ["start", "cmd", "/k", f"python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload"],
                shell=True,
                creationflags=subprocess.CREATE_NEW_CONSOLE
            )
        else:
            # Linux/Mac: Start in background
            process = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
        
        # Wait for server to start
        time.sleep(5)
        
        # Test if server is running
        import urllib.request
        try:
            urllib.request.urlopen("http://localhost:8000/", timeout=2)
            print("✅ API server started on http://localhost:8000")
            return process
        except:
            print("⚠️  API server may still be starting...")
            print("✅ API server process started (check http://localhost:8000/docs)")
            return process
            
    except Exception as e:
        print(f"❌ Error starting API server: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        os.chdir(original_dir)

def start_web_server():
    """Start simple HTTP server for frontend"""
    print("🌐 Starting web server for frontend...")
    
    frontend_dir = Path(__file__).parent / "frontend"
    original_dir = os.getcwd()
    
    if not frontend_dir.exists():
        print(f"❌ Frontend directory not found: {frontend_dir}")
        return None
    
    if not (frontend_dir / "index.html").exists():
        print(f"❌ index.html not found in {frontend_dir}")
        return None
    
    try:
        os.chdir(frontend_dir)
        
        # Start HTTP server
        if sys.platform == "win32":
            # Windows: Start in new console window
            process = subprocess.Popen(
                ["start", "cmd", "/k", f"python -m http.server 8080"],
                shell=True,
                creationflags=subprocess.CREATE_NEW_CONSOLE
            )
        else:
            # Linux/Mac: Start in background
            process = subprocess.Popen(
                [sys.executable, "-m", "http.server", "8080"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
        
        time.sleep(3)
        
        # Test if server is running
        import urllib.request
        try:
            urllib.request.urlopen("http://localhost:8080/", timeout=2)
            print("✅ Web server started on http://localhost:8080")
            return process
        except:
            print("⚠️  Web server may still be starting...")
            print("✅ Web server process started (check http://localhost:8080)")
            return process
            
    except Exception as e:
        print(f"❌ Error starting web server: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        os.chdir(original_dir)

def open_browser():
    """Open browser to dashboard"""
    time.sleep(2)
    print("🌍 Opening browser...")
    webbrowser.open("http://localhost:8080")

def main():
    """Main function to run web dashboard"""
    print("=" * 60)
    print("Multibagger Finder - Web Dashboard")
    print("=" * 60)
    print()
    
    # Quick system check
    print("Running quick system check...")
    try:
        import fastapi
        import uvicorn
        print("✅ Dependencies OK")
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("   Run: pip install -r requirements.txt")
        return
    
    # Check files
    api_file = Path(__file__).parent / "src" / "api" / "main.py"
    frontend_file = Path(__file__).parent / "frontend" / "index.html"
    
    if not api_file.exists():
        print(f"❌ API file not found: {api_file}")
        return
    
    if not frontend_file.exists():
        print(f"❌ Frontend file not found: {frontend_file}")
        return
    
    print("✅ Files OK")
    print()
    
    # Start API server
    print("Starting servers...")
    api_process = start_api_server()
    if not api_process:
        print("\n❌ Failed to start API server")
        print("   Check terminal output in the API window for errors")
        print("   Common issues:")
        print("   - Database connection error (check .env file)")
        print("   - Port 8000 already in use")
        print("   - Missing dependencies")
        return
    
    # Start web server
    web_process = start_web_server()
    if not web_process:
        print("\n❌ Failed to start web server")
        print("   Common issues:")
        print("   - Port 8080 already in use")
        print("   - frontend/index.html not found")
        return
    
    # Open browser
    open_browser()
    
    print()
    print("=" * 60)
    print("✅ Web Dashboard Started!")
    print("=" * 60)
    print()
    print("📊 Dashboard: http://localhost:8080")
    print("🔌 API: http://localhost:8000")
    print("📖 API Docs: http://localhost:8000/docs")
    print()
    print("Servers are running in separate windows.")
    print("Check those windows for any error messages.")
    print()
    print("Press Enter to exit this script (servers keep running)...")
    
    try:
        input()
    except KeyboardInterrupt:
        pass
    
    print("\n✅ Script exited. Servers are still running.")
    print("   Close the server windows to stop them.")

if __name__ == "__main__":
    main()

