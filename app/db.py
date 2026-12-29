import os
from fastapi import Depends
from typing import Annotated, Generator
from app.models import Base

# для sqlalchemy
from sqlalchemy import create_engine, URL
from sqlalchemy.orm import Session

def validate_database_envs() -> None:
    """Валидация обязательных env для подключения к PostgreSQL"""
    target_envs = ['POSTGRES_USER', 'POSTGRES_PASSWORD', 'POSTGRES_HOST', 'POSTGRES_DB']
    settings_valid = all(os.getenv(env_name) for env_name in target_envs)
    if not settings_valid:
        raise RuntimeError("Не заданы обязательные переменные PostgreSQL")

validate_database_envs()

# postgresql+psycopg://user:password@host:port/dbname[?key=value&key=value...]
DATABASE_URL =  URL.create(
    "postgresql+psycopg",
    username=os.getenv('POSTGRES_USER'),
    password=os.getenv('POSTGRES_PASSWORD'),  # plain (unescaped) text
    host=os.getenv('POSTGRES_HOST'),
    database=os.getenv('POSTGRES_DB'),
)
sync_engine = create_engine(DATABASE_URL, echo=True)

def get_db() -> Generator[Session]:
    with Session(sync_engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_db)]
