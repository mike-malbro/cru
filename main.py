#!/usr/bin/env python3
"""
AEMON - CRU Account Entry Point

Main entry point for the CRU account AEMON pipeline.
Runs in Blender using --background --python command.
"""

import os
import sys
import logging
import time
import subprocess
import platform
import json
import shutil
from datetime import datetime
from pathlib import Path

# Add src to path for modular imports
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

# Check if we're running in Blender
try:
    import bpy
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False

def find_blender():
    """Find Blender executable (aligned with Aemon series_runner resolution order)."""
    configured = os.getenv("AEMON_BLENDER_BIN")
    candidates = [configured, shutil.which("blender")]

    if platform.system() == "Darwin":
        candidates.extend([
            "/Applications/Blender 4.2.app/Contents/MacOS/Blender",
            "/Applications/Blender 4.1.app/Contents/MacOS/Blender",
            "/Applications/Blender 4.0.app/Contents/MacOS/Blender",
            "/Applications/Blender 3.app/Contents/MacOS/Blender",
            "/Applications/Blender28.app/Contents/MacOS/Blender",
            "/Applications/Blender35.app/Contents/MacOS/Blender",
            "/Applications/Blender.app/Contents/MacOS/Blender",
        ])
    elif platform.system() == "Windows":
        candidates.extend([
            "C:\\Program Files\\Blender Foundation\\Blender 4.2\\blender.exe",
            "C:\\Program Files\\Blender Foundation\\Blender 4.1\\blender.exe",
            "C:\\Program Files\\Blender Foundation\\Blender 4.0\\blender.exe",
            "C:\\Program Files\\Blender Foundation\\Blender 3.0\\blender.exe",
            "C:\\Program Files\\Blender Foundation\\Blender 2.8\\blender.exe",
            "C:\\Program Files\\Blender Foundation\\Blender 3.5\\blender.exe",
        ])
    else:
        candidates.extend([
            "/usr/bin/blender",
            "/usr/local/bin/blender",
            "/opt/blender/blender",
        ])

    for candidate in candidates:
        if not candidate:
            continue
        path = Path(candidate).expanduser()
        if path.exists():
            return str(path)
    return None

def run_in_blender():
    """Run this script in Blender"""
    blender_path = find_blender()
    if not blender_path:
        print("❌ Blender not found!")
        return False
    
    print(f"✅ Found Blender: {blender_path}")
    print("🚀 Running AEMON CRU in Blender...")
    
    # Create a simple Blender script
    blender_script = '''
import bpy
import sys
import os

# Add src to path for imports
src_path = os.path.join(os.getcwd(), "src")
sys.path.insert(0, src_path)

print("=== AEMON CRU BLENDER SCRIPT START ===")
print(f"bpy version: {bpy.app.version_string}")
print(f"bpy.data available: {bpy.data is not None}")
print(f"bpy.context available: {bpy.context is not None}")

try:
    # Import and run aemon logic
    from aemon.utilities.main_utilities.aemon_orchestrator import AemonOrchestrator
    
    print("Creating CRU orchestrator...")
    orchestrator = AemonOrchestrator(account_id="cru")
    
    print("Running CRU pipeline...")
    success = orchestrator.run_aemon_pipeline()
    
    if success:
        print("✅ AEMON CRU PIPELINE COMPLETE")
    else:
        print("❌ AEMON CRU PIPELINE FAILED")
        
except Exception as e:
    print(f"❌ Error in Blender script: {e}")
    import traceback
    traceback.print_exc()

print("=== AEMON CRU BLENDER SCRIPT END ===")
'''
    
    # Write the script to a temporary file
    script_file = "aemon_cru_blender_script.py"
    with open(script_file, "w") as f:
        f.write(blender_script)
    
    # Build command
    cmd = [blender_path, '--background', '--python', script_file]
    
    print(f"Command: {' '.join(cmd)}")
    print()
    
    # Run the command with better error handling
    try:
        print("🚀 Starting Blender subprocess...")
        print(f"Working directory: {os.getcwd()}")
        print(f"Command: {' '.join(cmd)}")
        
        # Use Popen for better control and real-time output
        process = subprocess.Popen(
            cmd, 
            cwd=os.getcwd(), 
            stdout=subprocess.PIPE, 
            stderr=subprocess.STDOUT, 
            text=True,
            bufsize=1,
            universal_newlines=True,
            preexec_fn=None if os.name == 'nt' else os.setsid  # Create new process group on Unix
        )
        
        print("📡 Reading Blender output in real-time...")
        output_lines = []
        
        # Read output line by line with timeout
        import select
        import signal
        
        def timeout_handler(signum, frame):
            print("\n⏰ Process timeout - terminating Blender...")
            if process.poll() is None:
                process.terminate()
                time.sleep(2)
                if process.poll() is None:
                    process.kill()
            raise TimeoutError("Blender process timed out")
        
        # Set timeout to 30 minutes (1800 seconds)
        signal.signal(signal.SIGALRM, timeout_handler)
        signal.alarm(1800)
        
        try:
            while True:
                output = process.stdout.readline()
                if output == '' and process.poll() is not None:
                    break
                if output:
                    line = output.strip()
                    print(line)  # Print in real-time
                    output_lines.append(line)
                    sys.stdout.flush()  # Ensure output is visible
            
            # Wait for process to complete
            return_code = process.wait()
            
        except TimeoutError:
            print("❌ Blender process timed out after 30 minutes")
            return False
        finally:
            signal.alarm(0)  # Cancel the alarm
        
        print(f"\n🏁 Blender process completed with return code: {return_code}")
        
        # Print final output summary
        print("=== BLENDER OUTPUT SUMMARY ===")
        for line in output_lines[-20:]:  # Show last 20 lines
            print(line)
        
        # Clean up
        if os.path.exists(script_file):
            os.remove(script_file)
            print(f"🧹 Cleaned up script file: {script_file}")
        
        return return_code == 0
        
    except KeyboardInterrupt:
        print("\n⚠️ Process interrupted by user")
        if 'process' in locals():
            process.terminate()
        return False
        
    except Exception as e:
        print(f"❌ Error running Blender subprocess: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """
    Main entry point for AEMON CRU.
    
    Initializes the engine and runs the complete pipeline for CRU account.
    """
    # Set up signal handlers for graceful shutdown
    import signal
    
    def signal_handler(signum, frame):
        print(f"\n⚠️ Received signal {signum} - shutting down gracefully...")
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # If not in Blender, run in Blender
    if not IN_BLENDER:
        print("🎬 AEMON CRU - Running in Blender")
        print("=" * 40)
        success = run_in_blender()
        if success:
            print("✅ AEMON CRU completed successfully!")
        else:
            print("❌ AEMON CRU failed!")
        return
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler("logs/cru/aemon_cru.log", mode='a'),
            logging.StreamHandler()
        ]
    )
    
    logger = logging.getLogger(__name__)
    
    print("🚀 AEMON CRU - Advanced Engine for Mathematical Object Networks")
    print("CRU Account Pipeline")
    print("=" * 60)
    
    logger.info("🚀 AEMON CRU - Advanced Engine for Mathematical Object Networks")
    logger.info("CRU Account Pipeline")
    
    try:
        # Load module configuration
        print("📊 Loading module configuration...")
        with open("model_inputs.json", "r") as f:
            module_config = json.load(f)
        
        # Check which modules are active
        active_modules = []
        for module_id, module_data in module_config["modules"].items():
            if module_data.get("active", False):
                active_modules.append(module_id)
        
        print(f"✅ Active modules: {', '.join(active_modules)}")
        logger.info(f"Active modules: {', '.join(active_modules)}")
        
        # Run the aemon logic in Blender
        print("🔐 Running AEMON CRU in Blender...")
        success = run_in_blender()
        
        if success:
            print("✅ AEMON CRU PIPELINE COMPLETE")
            logger.info("✅ AEMON CRU PIPELINE COMPLETE")
        else:
            print("❌ AEMON CRU PIPELINE FAILED")
            logger.error("❌ AEMON CRU PIPELINE FAILED")
            
    except Exception as e:
        print(f"❌ Error in main: {e}")
        logger.error(f"❌ Error in main: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()







