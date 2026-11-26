from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


# Token olmadan kendi randevularını görmeye çalışınca 401 döndüğünü test eder
def test_my_appointments_requires_token():
    response = client.get("/appointments/me")
    assert response.status_code == 401