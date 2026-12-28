import os
from fastapi import Depends
from typing import Annotated, Generator
from app.models import Base

# для sqlalchemy
from sqlalchemy import create_engine, URL
from sqlalchemy.orm import Session

# Файл нужен для инициализации моделей

# postgresql+psycopg://user:password@host:port/dbname[?key=value&key=value...]
DATABASE_URL =  URL.create(
    "postgresql+psycopg",
    username=os.getenv('POSTGRES_USER'),
    password=os.getenv('POSTGRES_PASSWORD'),  # plain (unescaped) text
    host="localhost",
    database=os.getenv('POSTGRES_DB'),
)
sync_engine = create_engine(DATABASE_URL, echo=True)

def get_db() -> Generator[Session]:
    with Session(sync_engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_db)]

# TODO: пока что создание моделей таким образом (дальше на Alembic перейду)
Base.metadata.create_all(sync_engine)
