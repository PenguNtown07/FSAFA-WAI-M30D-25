@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (
    set PY=py -3
) else (
    set PY=python
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    %PY% -m venv .venv
    if errorlevel 1 goto error
)

if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo.
        echo A private .env file has been created from .env.example.
        echo Open .env in Notepad and paste your Gemini key after GEMINI_API_KEY=
        echo Save the file, then close Notepad to continue.
        start /wait notepad ".env"
    )
)

echo Installing or updating required packages...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error

echo Starting the Financial Research Assistant...
".venv\Scripts\python.exe" -m streamlit run app.py
if errorlevel 1 goto error
goto end

:error
echo.
echo There was a problem installing dependencies or starting the app.
echo Check that Python 3.10+ and an internet connection are available.
pause

:end
endlocal
