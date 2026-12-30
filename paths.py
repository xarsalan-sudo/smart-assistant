import os
from pathlib import Path

DATA_DIR = Path(os.environ["LOCALAPPDATA"]) / "SmartAssistant"
DATA_DIR.mkdir(exist_ok=True)