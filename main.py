"""Account manager FastAPI entrypoint."""

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from api.accounts import router as accounts_router
from api.actions import router as actions_router
from api.config import router as config_router
from api.platforms import router as platforms_router
from api.proxies import router as proxies_router
from api.tasks import router as tasks_router
from core.db import init_db
from core.registry import load_all

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIST_DIR = BASE_DIR / "frontend" / "dist"
AUTO_START_SOLVER = os.getenv("AUTO_START_SOLVER", "true").lower() in {
    "1",
    "true",
    "yes",
    "on",
}

app = FastAPI(title="Account Manager", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(accounts_router, prefix="/api")
app.include_router(tasks_router, prefix="/api")
app.include_router(platforms_router, prefix="/api")
app.include_router(proxies_router, prefix="/api")
app.include_router(config_router, prefix="/api")
app.include_router(actions_router, prefix="/api")


@app.on_event("startup")
def on_startup():
    init_db()
    load_all()
    print("[OK] Database initialized")

    from core.registry import list_platforms

    print(f"[OK] Loaded platforms: {[p['name'] for p in list_platforms()]}")

    from core.scheduler import scheduler

    scheduler.start()
    if AUTO_START_SOLVER:
        from services.solver_manager import start_async

        start_async()
    else:
        print("[Solver] AUTO_START_SOLVER=false, skip local solver startup")


@app.on_event("shutdown")
def on_shutdown():
    from core.scheduler import scheduler

    scheduler.stop()
    if AUTO_START_SOLVER:
        from services.solver_manager import stop

        stop()


@app.get("/api/solver/status")
def solver_status():
    from services.solver_manager import is_running

    return {"running": is_running()}


@app.post("/api/solver/restart")
def solver_restart():
    from services.solver_manager import start_async, stop

    stop()
    start_async()
    return {"message": "solver restarted"}


@app.get("/healthz", include_in_schema=False)
def healthcheck():
    return {"status": "ok"}


def _resolve_dist_file(full_path: str) -> Path | None:
    if not full_path:
        return FRONTEND_DIST_DIR / "index.html"

    candidate = (FRONTEND_DIST_DIR / full_path).resolve()
    try:
        candidate.relative_to(FRONTEND_DIST_DIR.resolve())
    except ValueError:
        return None
    return candidate


@app.get("/", include_in_schema=False)
@app.get("/{full_path:path}", include_in_schema=False)
def serve_frontend(full_path: str = ""):
    if full_path == "api" or full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not found")

    index_file = FRONTEND_DIST_DIR / "index.html"
    if not index_file.exists():
        return JSONResponse(
            status_code=503,
            content={
                "message": "Frontend dist not found. Run `npm run build` in `frontend/`."
            },
        )

    requested_file = _resolve_dist_file(full_path)
    if requested_file and requested_file.is_file():
        return FileResponse(requested_file)
    return FileResponse(index_file)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
