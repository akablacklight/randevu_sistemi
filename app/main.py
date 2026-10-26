from fastapi import FastAPI
from app.database import get_connection

app = FastAPI(title="Randevu Platformu")

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/health/db")
def health_db():
    with get_connection() as connection:
        row = connection.execute("SELECT 1").fetchone()
    return {"database": "ok", "result": row[0]}
