import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

PG_CONNECTION_STRING = os.getenv("PG_CONNECTION_STRING")

BASE_DIR = Path(".")  # current directory
PARENT_DIR = BASE_DIR.parent
DATA_DIR = PARENT_DIR / "data"
