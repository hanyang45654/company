import sys, os
os.chdir(r"D:\PythonProject\公司项目")
sys.path.insert(0, r"D:\PythonProject\公司项目")
import uvicorn
uvicorn.run("api.main:app", host="127.0.0.1", port=8000, reload=False)
