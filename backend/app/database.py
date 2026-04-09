"""
database.py - Conexión a PostgreSQL con SQLAlchemy.

Crea el engine, la sesión, y la base declarativa
que usan todos los modelos.
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import get_settings

settings = get_settings()

# Engine: conexión al PostgreSQL
# pool_pre_ping=True verifica que la conexión esté viva antes de usarla
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    echo=True if settings.app_env == "development" else False,
)

# SessionLocal: fábrica de sesiones para cada request
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base: todos los modelos heredan de acá
Base = declarative_base()


def get_db():
    """
    Dependency injection para FastAPI.
    Abre una sesión por request y la cierra al terminar.
    Uso: def mi_endpoint(db: Session = Depends(get_db))
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
