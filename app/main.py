from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.routers import project, sprint, user, task, user_story
from app.routers import auth
from app.routers import role as role_router
from app.models import user as user_model
from app.models import project as project_model
from app.models import sprint as sprint_model
from app.models import task as task_model
from app.models import user_story as user_story_model
from app.models import role as role_model
from app.core.config import CORS_ORIGINS
import logging

logger = logging.getLogger("plannr")

app = FastAPI(title="Plannr Backend API", version="1.0.0")

# Configure CORS
# NOTE: allow_origins cannot be ["*"] when allow_credentials=True —
# browsers always block that combination. Use explicit origins instead.
_allow_credentials = "*" not in CORS_ORIGINS
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Exception handlers
# ---------------------------------------------------------------------------

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Return a consistent JSON shape for all HTTPExceptions."""
    logger.warning("HTTPException %s: %s — %s", exc.status_code, exc.detail, request.url)
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "status_code": exc.status_code},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Return a 422 with a readable list of field-level validation errors."""
    errors = [
        {"field": ".".join(str(loc) for loc in e["loc"]), "msg": e["msg"]}
        for e in exc.errors()
    ]
    logger.warning("Validation error on %s: %s", request.url, errors)
    return JSONResponse(
        status_code=422,
        content={"detail": errors, "status_code": 422},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Catch-all — log the full traceback and return a safe 500."""
    logger.exception("Unhandled exception on %s", request.url)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred.", "status_code": 500},
    )


# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(auth.router)
app.include_router(project.router)
app.include_router(sprint.router)
app.include_router(user.router)
app.include_router(task.router)
app.include_router(user_story.router)
app.include_router(role_router.router)

@app.get("/")
def root():
  return {"message": "Welcome to the Plannr Backend API"}