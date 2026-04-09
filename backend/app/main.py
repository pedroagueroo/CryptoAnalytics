"""
main.py - Entry point del backend.

Configura FastAPI, registra rutas, inicia el scheduler,
y crea las tablas de la DB al arrancar.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime

from app.config import get_settings
from app.database import engine, Base
from app.scheduler.jobs import start_scheduler, stop_scheduler

# Importar todos los modelos para que SQLAlchemy los registre
from app.models.market_data import MarketData   # noqa
from app.models.prediction import Prediction     # noqa
from app.models.report import Report             # noqa
from app.models.trade import Trade               # noqa

# Importar routers
from app.routes.market import router as market_router
from app.routes.predictions import router as predictions_router
from app.routes.reports import router as reports_router
from app.routes.trades import router as trades_router
from app.routes.analysis import router as analysis_router

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifecycle de la app:
    - Startup: crea tablas + inicia scheduler
    - Shutdown: para scheduler
    """
    # --- STARTUP ---
    print("[Start] Iniciando Trading System Backend...")

    # Crear tablas si no existen
    Base.metadata.create_all(bind=engine)
    print("[OK] Base de datos lista")

    # Iniciar scheduler
    start_scheduler()

    yield

    # --- SHUTDOWN ---
    stop_scheduler()
    print("[Done] Backend detenido")


# --- APP ---
app = FastAPI(
    title="Trading Analysis System",
    description=(
        "Sistema de análisis de mercados financieros. "
        "Recolecta datos, genera análisis, predicciones e informes diarios."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# --- CORS ---
# Permite que el frontend React se conecte
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",      # React dev
        "http://localhost:5173",      # Vite dev
        "https://tu-dominio.vercel.app",  # Producción (cambiar)
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- RUTAS ---
app.include_router(market_router)
app.include_router(predictions_router)
app.include_router(reports_router)
app.include_router(trades_router)
app.include_router(analysis_router)


# --- HEALTH CHECK ---
@app.get("/health", tags=["System"])
def health_check():
    """Verificar que el sistema está funcionando."""
    return {
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat(),
        "environment": settings.app_env,
        "version": "1.0.0",
    }


@app.get("/", tags=["System"])
def root():
    """Endpoint raíz con info del sistema."""
    return {
        "name": "Trading Analysis System",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
        "endpoints": {
            "market_data": "/market-data",
            "analysis": "/analysis",
            "predictions": "/predictions",
            "reports": "/reports",
            "trades": "/trades",
        },
    }


# --- TRIGGER MANUAL ---
# Para ejecutar el pipeline sin esperar al scheduler
@app.post("/pipeline/run", tags=["System"])
async def trigger_pipeline():
    """
    Ejecuta el pipeline manualmente.
    Util para testing y para forzar una actualizacion.
    """
    from app.scheduler.jobs import daily_pipeline_async

    try:
        result = await daily_pipeline_async()
        return {"status": "Pipeline ejecutado correctamente", "data": result}
    except Exception as e:
        return {"status": "error", "detail": str(e)}
