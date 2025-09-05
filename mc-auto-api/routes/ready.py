from fastapi import APIRouter, HTTPException
from minecraftautomatorapi import db_utils as du
import logging
logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/api/v1/healthz")
def health_check():
    return {"status": "ok"}


@router.get("/api/v1/readyz")
def ready_check():
    conn = du.connect_to_db()
    if conn:
        conn.cursor().execute("SELECT 1")
        return {"status": "ready"}
    return HTTPException(status_code=503, detail="db unavailable")