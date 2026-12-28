import os
from pathlib import Path

from sqlmodel import Session, SQLModel, create_engine

DEFAULT_DATABASE = Path(__file__).parent / "tickets.db"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DATABASE}")

# FastAPI may use a session from more than one thread, which SQLite blocks by default.
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})


def create_tables():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
