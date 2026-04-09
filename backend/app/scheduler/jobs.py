"""
scheduler/jobs.py - Tareas automaticas del sistema.

Configura APScheduler para ejecutar el pipeline completo
todos los dias a la hora definida en config.

Pipeline diario:
1. Recolectar datos (APIs)
2. Analizar mercado
3. Generar predicciones
4. Crear informe diario
"""

import asyncio
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime

from app.config import get_settings
from app.database import SessionLocal
from app.services.data_collector import run_full_collection
from app.services.analysis_engine import run_full_analysis
from app.services.prediction_engine import run_full_predictions
from app.services.report_generator import generate_daily_report

settings = get_settings()
scheduler = BackgroundScheduler()


async def daily_pipeline_async():
    """
    Pipeline completo (version async).
    Usado cuando se llama desde FastAPI (ya hay event loop).
    """
    print(f"\n{'='*60}")
    print(f" PIPELINE DIARIO INICIADO - {datetime.utcnow()}")
    print(f"{'='*60}")

    db = SessionLocal()

    try:
        # Paso 1: Recolectar datos
        collection_result = await run_full_collection(db)

        if collection_result["total"] == 0:
            print("ERROR: No se obtuvieron datos. Pipeline abortado.")
            return collection_result

        # Paso 2: Analizar mercado
        analysis_result = run_full_analysis(db)

        # Paso 3: Generar predicciones
        prediction_result = run_full_predictions(
            analysis_result.get("assets", []),
            db,
        )

        # Paso 4: Generar informe diario
        report = generate_daily_report(analysis_result, prediction_result, db)

        print(f"\n{'='*60}")
        print(f"OK: PIPELINE COMPLETADO - {datetime.utcnow()}")
        print(f"   Datos: {collection_result['total']} activos")
        print(f"   Analisis: {analysis_result['total_analyzed']} activos")
        print(f"   Predicciones: {prediction_result['predictions_total']}")
        print(f"   Informe: {report.date} - {report.market_status}")
        print(f"{'='*60}\n")

        return collection_result

    except Exception as e:
        print(f"ERROR: ERROR EN PIPELINE: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
        return {"total": 0, "error": str(e)}
    finally:
        db.close()


def daily_pipeline():
    """
    Pipeline completo (version sync para scheduler).
    Crea su propio event loop.
    """
    asyncio.run(daily_pipeline_async())


def start_scheduler():
    """
    Inicia el scheduler con la tarea diaria.
    Se llama desde main.py al iniciar la app.
    """
    scheduler.add_job(
        daily_pipeline,
        trigger=CronTrigger(
            hour=settings.daily_analysis_hour,
            minute=settings.daily_analysis_minute,
        ),
        id="daily_pipeline",
        name="Pipeline diario de analisis",
        replace_existing=True,
    )

    scheduler.start()
    print(
        f"[Scheduler] Activo: pipeline diario a las "
        f"{settings.daily_analysis_hour}:{settings.daily_analysis_minute:02d} UTC"
    )


def stop_scheduler():
    """Para el scheduler limpiamente."""
    if scheduler.running:
        scheduler.shutdown()
        print("[Scheduler] Detenido")
