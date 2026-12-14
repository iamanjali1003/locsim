"""HTTP layer: a small JSON API for the web UI, and the UI itself (static files built from frontend/).

The server only listens on 127.0.0.1 and refuses requests that could come from other web pages
(an unexpected Host header, a foreign Origin, or a non-JSON body), so no website can drive your phone.
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Callable, Optional

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from locsim.models import UserError, describe_error
from locsim.service import LocationService

WEB_DIR = Path(__file__).parent / "web"  # output of `npm run build` in frontend/
logger = logging.getLogger("locsim")


class Coordinates(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class DeviceRef(BaseModel):
    id: str


class ActionRef(BaseModel):
    action: str


def create_app(service: LocationService, port: int, on_ready: Optional[Callable[[], None]] = None) -> FastAPI:
    allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    allowed_origins = {f"http://{host}" for host in allowed_hosts}

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        await service.start()
        if on_ready:
            on_ready()
        try:
            yield
        finally:
            logger.info("Shutting down…")
            await service.shutdown()

    app = FastAPI(title="LocSim", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        if request.headers.get("host") not in allowed_hosts:  # blocks DNS rebinding
            return JSONResponse({"detail": "Forbidden host."}, status_code=403)
        if request.method != "GET":  # blocks cross-site requests
            origin = request.headers.get("origin")
            if origin is not None and origin not in allowed_origins:
                return JSONResponse({"detail": "Cross-origin request refused."}, status_code=403)
            if not request.headers.get("content-type", "").startswith("application/json"):
                return JSONResponse({"detail": "Expected application/json."}, status_code=415)
        try:
            return await call_next(request)
        except Exception as error:  # unexpected bug: report it instead of a bare 500
            logger.exception("Unexpected error")
            message = f"Unexpected error: {describe_error(error)}"
            service.log(message, "error")
            return JSONResponse({"detail": message}, status_code=500)

    @app.exception_handler(UserError)
    async def user_error(_request: Request, error: UserError):
        service.log(str(error), "error")
        return JSONResponse({"detail": str(error)}, status_code=400)

    # ------------------------------------------------------------------ API

    @app.get("/api/status")
    async def status():
        return service.status()

    @app.post("/api/devices/refresh")
    async def refresh():
        await service.refresh(force=True)
        return service.status()

    @app.post("/api/devices/select")
    async def select(body: DeviceRef):
        await service.select(body.id)
        return service.status()

    @app.post("/api/devices/action")
    async def action(body: ActionRef):
        await service.run_action(body.action)
        return service.status()

    @app.post("/api/location")
    async def set_location(body: Coordinates):
        await service.set_location(body.latitude, body.longitude)
        return service.status()

    @app.post("/api/location/restore")
    async def restore():
        await service.restore()
        return service.status()

    # ------------------------------------------------------------------ web UI

    if (WEB_DIR / "index.html").is_file():
        app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
    else:

        @app.get("/", response_class=HTMLResponse)
        async def ui_not_built():
            return (
                "<h1>LocSim</h1><p>The web UI hasn't been built yet. Run "
                "<code>npm install &amp;&amp; npm run build</code> in <code>frontend/</code>.</p>"
            )

    return app
