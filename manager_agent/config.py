from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
GENERATED_AGENTS_DIR = PROJECT_ROOT / "generated_agents"
MEMORY_DB_PATH = DATA_DIR / "user_memory.db"


def ensure_directories() -> None:
    """Create required project directories if missing."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    GENERATED_AGENTS_DIR.mkdir(parents=True, exist_ok=True)
