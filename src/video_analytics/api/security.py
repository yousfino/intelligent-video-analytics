"""Opt-in local operator authentication, including streaming and WebSocket routes."""
import os
import secrets
import time
import threading
from starlette.responses import JSONResponse
from starlette.requests import Request
from starlette.datastructures import Headers
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/auth")
COOKIE = "iva_session"
sessions = {}
lock = threading.Lock()
attempts = {}
TTL = 8 * 3600
PUBLIC = {"/health", "/live", "/ready", "/prometheus", "/database/health", "/auth/login", "/auth/session"}

def enabled():
    return os.getenv("IVA_AUTH_ENABLED", "false").lower() == "true"

def valid(token):
    with lock:
        return bool(token and sessions.get(token, 0) > time.monotonic())

class Login(BaseModel):
    password: str = Field(max_length=256)

@router.post("/login")
def login(value: Login, request: Request):
    if not enabled():
        return {"authenticated": True}
    expected = os.getenv("IVA_ADMIN_PASSWORD", "")
    if len(expected) < 16:
        raise HTTPException(503, "Authentication not configured")
    peer = request.client.host if request.client else "local"
    now = time.monotonic()
    with lock:
        for k in list(attempts):
            if attempts[k][1] <= now:
                del attempts[k]
        count, until = attempts.get(peer, (0, now + 60))
        if count >= 5:
            raise HTTPException(429, "Retry in one minute")
        if not secrets.compare_digest(value.password.encode(), expected.encode()):
            attempts[peer] = (count + 1, until)
            raise HTTPException(401, "Invalid credentials")
        attempts.pop(peer, None)
        for k in list(sessions):
            if sessions[k] <= now:
                del sessions[k]
        if len(sessions) >= 100:
            raise HTTPException(429, "Session capacity reached")
        token = secrets.token_urlsafe(32)
        sessions[token] = now + TTL
    response = JSONResponse({"authenticated": True})
    response.set_cookie(COOKIE, token, httponly=True, samesite="strict", max_age=TTL, secure=os.getenv("IVA_SECURE_COOKIE","false").lower()=="true")
    return response

@router.get("/session")
def session(request: Request):
    return {"enabled":enabled(), "authenticated":not enabled() or valid(request.cookies.get(COOKIE))}

@router.post("/logout")
def logout(request: Request):
    with lock:
        sessions.pop(request.cookies.get(COOKIE), None)
    response = JSONResponse({"authenticated":False})
    response.delete_cookie(COOKIE)
    return response

class SecurityMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket") or not enabled():
            return await self.app(scope, receive, send)
        headers = Headers(scope=scope)
        origin = headers.get("origin")
        allowed = {"http://localhost:8088","http://127.0.0.1:8088","http://localhost:8000","http://127.0.0.1:8000"}
        if scope["type"] == "websocket":
            from starlette.requests import HTTPConnection
            token = HTTPConnection(scope).cookies.get(COOKIE)
            if origin not in allowed or not valid(token):
                return await send({"type":"websocket.close","code":1008})
            async def checked_send(message):
                if not valid(token):
                    raise RuntimeError("Session expired")
                await send(message)
            return await self.app(scope, receive, checked_send)
        request = Request(scope)
        if request.method not in ("GET","HEAD","OPTIONS") and origin and origin not in allowed:
            return await JSONResponse({"detail":"Origin denied"},403)(scope,receive,send)
        token = request.cookies.get(COOKIE)
        if scope["path"] not in PUBLIC and not valid(token):
            return await JSONResponse({"detail":"Authentication required"},401)(scope,receive,send)
        async def checked_send(message):
            if scope["path"] not in PUBLIC and scope["path"] != "/auth/logout" and message["type"] == "http.response.body" and not valid(token):
                await send({"type":"http.response.body","body":b"","more_body":False})
                raise RuntimeError("Session expired")
            await send(message)
        await self.app(scope,receive,checked_send)
