from .connection import Base, engine, DATABASE_PATH
from . import models  # noqa: F401
from .migrations import run_migrations


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    run_migrations()


if __name__ == "__main__":
    init_db()
    print("Database tables initialized successfully at", DATABASE_PATH)
