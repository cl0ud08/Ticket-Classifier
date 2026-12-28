import os
from pathlib import Path

from sqlalchemy.pool import NullPool
from sqlmodel import Session, SQLModel, create_engine

DEFAULT_DATABASE = Path(__file__).parent / "tickets.db"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DATABASE}")

# FastAPI may use a session from more than one thread, which SQLite blocks by default.
# Requests keep a connection during the AI call, so do not limit how many can be open (NullPool).
engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}, poolclass=NullPool
)


def create_tables():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
