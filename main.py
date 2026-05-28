import asyncio
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from database import Base, engine
from app import models
from app.routers import auth as auth_router
from app.routers import companies as companies_router
from app.routers import reviews as reviews_router
from app.routers import billing as billing_router
from app.routers import billing_demo as billing_demo_router
from app.security import get_current_user
from app.workers.scheduler import start_background_tasks, get_notifications

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"
STATIC_DIR = FRONTEND_DIR / "static"
TEMPLATES_DIR = FRONTEND_DIR / "templates"


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    loop = asyncio.get_event_loop()
    start_background_tasks(loop)
    yield


app = FastAPI(title="OmniVox API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Роуты API
app.include_router(auth_router.router)
app.include_router(companies_router.router)
app.include_router(reviews_router.router)
app.include_router(billing_router.router)
app.include_router(billing_demo_router.router)


@app.get("/api/v1/notifications")
def my_notifications(user: models.User = Depends(get_current_user), clear: bool = False):
    return get_notifications(user.id, clear=clear)


@app.get("/api/v1/health")
def health():
    return {"ok": True, "service": "OmniVox"}


# Статика и шаблоны
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

templates = Jinja2Templates(directory=str(TEMPLATES_DIR)) if TEMPLATES_DIR.exists() else None


@app.get("/")
def index():
    f = TEMPLATES_DIR / "index.html"
    if f.exists():
        return FileResponse(str(f))
    return JSONResponse({"message": "OmniVox API. Frontend not built."})


@app.get("/auth")
def auth_page():
    f = TEMPLATES_DIR / "auth.html"
    if f.exists():
        return FileResponse(str(f))
    return JSONResponse({"error": "not found"}, status_code=404)


@app.get("/dashboard")
def dashboard_page():
    f = TEMPLATES_DIR / "dashboard.html"
    if f.exists():
        return FileResponse(str(f))
    return JSONResponse({"error": "not found"}, status_code=404)
