@echo off
echo Creating virtual environment (.venv)...
python -m venv .venv

echo Activating environment and installing packages...
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt

echo Setup complete! Your environment is ready.
pause
