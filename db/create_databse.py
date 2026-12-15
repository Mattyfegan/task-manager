import sys
from pathlib import Path

# Allow "python db/create_databse.py" from any working directory.
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from db import database  # noqa: E402  (import must follow the sys.path setup)

database.init_db()
print(f"created {database.DB_PATH}")
