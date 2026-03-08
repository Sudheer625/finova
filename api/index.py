from pathlib import Path
import sys

# Ensure project root is importable when running as a Vercel serverless function.
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import create_app  # noqa: E402

app = create_app()
