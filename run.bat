```bat
@echo off

title DocuMind Launcher

:: Start FastAPI Backend
start "DocuMind Backend" cmd /k "cd /d C:\Users\vivek\Desktop\Projects\documind && uv run fastapi dev"

:: Start Streamlit Frontend
start "DocuMind Frontend" cmd /k "cd /d C:\Users\vivek\Desktop\Projects\documind\frontend && uv run streamlit run app.py"

exit
```