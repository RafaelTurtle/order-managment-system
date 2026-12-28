from app.main import sync_engine
from app.models import Base

# Файл нужен для инициализации моделей

# TODO: пока что создание моделей таким образом (дальше на Alembic перейду)
Base.metadata.create_all(sync_engine)
