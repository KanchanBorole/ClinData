"""Launch the dashboard with python run.py."""
import subprocess
import sys

if __name__ == "__main__":
    raise SystemExit(subprocess.call([sys.executable, "-m", "streamlit", "run", "streamlit_app.py"]))
