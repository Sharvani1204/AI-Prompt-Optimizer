import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = os.environ.get("PROMPTOPT_DB_PATH", str(ROOT_DIR / "promptopt.db"))
DEFAULT_POSTGRES_URL = "postgresql+psycopg2://promptopt:promptopt@localhost:5432/promptopt"
DATABASE_URL = os.environ.get("DATABASE_URL", DEFAULT_POSTGRES_URL)

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
