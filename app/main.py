from fastapi import FastAPI
from app.database import get_connection
from app.routers import services, staff, availability, appointments, auth, businesses


app = FastAPI(title="Randevu Platformu")

app.include_router(services.router)
app.include_router(staff.router)
app.include_router(availability.router)
app.include_router(appointments.router)
app.include_router(auth.router)
app.include_router(businesses.router)


@app.get("/")
def root():
    return {"message": "Randevu Platformu çalışıyor"}

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/health/db")
def health_db():
    with get_connection() as connection:
        row = connection.execute("SELECT 1").fetchone()
    return {"database": "ok", "result": row[0]}






