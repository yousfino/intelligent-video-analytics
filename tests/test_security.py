from fastapi import FastAPI
from fastapi.testclient import TestClient
from video_analytics.api.security import router, SecurityMiddleware, sessions, attempts

def test_operator_auth(monkeypatch):
    monkeypatch.setenv("IVA_AUTH_ENABLED","true")
    monkeypatch.setenv("IVA_ADMIN_PASSWORD","test-password-123456")
    sessions.clear()
    attempts.clear()
    app = FastAPI()
    app.include_router(router)
    app.add_middleware(SecurityMiddleware)
    @app.get("/private")
    def private():
        return {"ok":True}
    with TestClient(app) as client:
        assert client.get("/private").status_code == 401
        assert client.post("/auth/login",json={"password":"wrong"}).status_code == 401
        assert client.post("/auth/login",json={"password":"test-password-123456"}).status_code == 200
        assert client.get("/private").status_code == 200
        assert client.post("/auth/logout",headers={"Origin":"https://example.com"}).status_code == 403
        assert client.post("/auth/logout").status_code == 200
        assert client.get("/private").status_code == 401
