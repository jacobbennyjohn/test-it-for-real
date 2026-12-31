"""Puts the app together. Run it with: uvicorn booknook.main:create_app --factory"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler, request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from booknook import api, db, testing, web
from booknook.clock import Clock
from booknook.rules import RuleError
from booknook.settings import Settings


def _is_api(request: Request) -> bool:
    return request.url.path == "/api" or request.url.path.startswith("/api/")


def _api_error(status: int, code: str, message: str, headers=None) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status, headers=headers)


async def on_rule_error(request: Request, error: RuleError):
    if _is_api(request):
        return _api_error(error.status, error.code, error.message)
    if error.code == "not_signed_in":
        return web.redirect("/sign-in")
    return _error_page(request, error.status, error.message)


async def on_http_error(request: Request, error: HTTPException):
    if _is_api(request):
        code = {404: "not_found", 405: "method_not_allowed"}.get(error.status_code, "error")
        return _api_error(error.status_code, code, str(error.detail), error.headers)
    if request.url.path.startswith("/test/"):
        return await http_exception_handler(request, error)
    message = "There is no page here." if error.status_code == 404 else str(error.detail)
    return _error_page(request, error.status_code, message)


async def on_invalid_request(request: Request, error: RequestValidationError):
    if _is_api(request):
        fields = ", ".join(str(part) for part in error.errors()[0]["loc"])
        return _api_error(422, "invalid_request", f"{fields}: {error.errors()[0]['msg']}")
    if request.url.path.startswith("/test/"):
        return await request_validation_exception_handler(request, error)
    return _error_page(request, 404, "There is no page here.")


def _error_page(request: Request, status: int, message: str):
    user = web.current_user(request)
    return web.render(request, "error.html", user, status=status, message=message)


def create_app(settings: Settings | None = None, clock: Clock | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    clock = clock or Clock()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        db.prepare(settings.database_url, clock.today())
        yield

    app = FastAPI(title="Book Nook", lifespan=lifespan, docs_url=None, redoc_url=None)
    app.state.settings = settings
    app.state.clock = clock
    app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
    app.include_router(api.router)
    app.include_router(web.router)
    if settings.test_mode:
        app.include_router(testing.router)
    app.add_exception_handler(RuleError, on_rule_error)
    app.add_exception_handler(HTTPException, on_http_error)
    app.add_exception_handler(RequestValidationError, on_invalid_request)
    return app
