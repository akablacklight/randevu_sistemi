from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


# İşletme listesinin başarıyla döndüğünü test eder
def test_list_businesses():
    response = client.get("/businesses")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


# Olmayan bir işletme istenince 404 döndüğünü test eder
def test_business_not_found():
    response = client.get("/businesses/999")
    assert response.status_code == 404