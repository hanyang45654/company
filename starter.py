import os, sys, subprocess
os.chdir(r"D:\PythonProject\公司项目")
sys.path.insert(0, r"D:\PythonProject\公司项目")
proc = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", "api.main:app", "--host", "127.0.0.1", "--port", "8000"],
    cwd=r"D:\PythonProject\公司项目",
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL
)
print(f"Started server PID: {proc.pid}")
