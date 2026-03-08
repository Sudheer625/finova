import os
import tempfile

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


def resolve_database_path():
    # Serverless/container platforms often need temp-disk defaults unless overridden.
    if os.environ.get("VERCEL") or os.environ.get("RENDER"):
        return os.environ.get("DATABASE_PATH", os.path.join(tempfile.gettempdir(), "database.db"))
    return os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "database.db"))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-secret")
    DATABASE = resolve_database_path()
    BABEL_DEFAULT_LOCALE = "en"
    BABEL_SUPPORTED_LOCALES = ["en", "te"]
    BABEL_TRANSLATION_DIRECTORIES = os.path.join(BASE_DIR, "translations")
    TESTING = False
