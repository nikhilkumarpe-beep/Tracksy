from fastapi import FastAPI, Depends, Request
from app.auth import RoleChecker, UserRole
from app.models import User
from sqlalchemy import select
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from contextlib import asynccontextmanager
from app.config import settings
from app.database import engine, Base
from app.routers import auth, orders, fleet, tracking, alerts, analytics, disruptions
from app.services.delay_detector import start_scheduler, stop_scheduler

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        if settings.TRACKSY_DEMO:
            from app.seed import seed_data
            await seed_data()
        else:
            if "SECRET_KEY" not in settings.model_fields_set or len(settings.SECRET_KEY.strip()) < 32:
                raise RuntimeError("Set a persistent SECRET_KEY of at least 32 characters")
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
                demo_users = ("admin@tracksy.io", "driver@demo.com", "supplier@demo.com", "customer@demo.com")
                if await conn.scalar(select(User.id).where(User.email.in_(demo_users)).limit(1)):
                    raise RuntimeError("Demo accounts detected. Use a separate database.")
        start_scheduler()
        yield
    finally:
        stop_scheduler()
        await engine.dispose()


app = FastAPI(
    title=settings.PROJECT_NAME,
    lifespan=lifespan,
    docs_url="/docs",
    openapi_url="/openapi.json"
)

# Mount static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Templates
templates = Jinja2Templates(directory="app/templates")

templates.env.globals["demo_mode"] = settings.TRACKSY_DEMO

admin_only = [Depends(RoleChecker([UserRole.ADMIN]))]
app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["auth"])
app.include_router(orders.router, prefix=f"{settings.API_V1_STR}/orders", tags=["orders"])
app.include_router(fleet.router, dependencies=admin_only, prefix=f"{settings.API_V1_STR}/fleet", tags=["fleet"])
app.include_router(tracking.router, prefix=f"{settings.API_V1_STR}/tracking", tags=["tracking"])
app.include_router(alerts.router, dependencies=admin_only, prefix=f"{settings.API_V1_STR}/alerts", tags=["alerts"])
app.include_router(analytics.router, dependencies=admin_only, prefix=f"{settings.API_V1_STR}/analytics", tags=["analytics"])
app.include_router(disruptions.router, dependencies=admin_only, prefix=f"{settings.API_V1_STR}/disruptions", tags=["disruptions"])

# Root routes for templates
@app.get("/")
async def root():
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/login")

@app.get("/login")
async def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html")

@app.get("/admin/dashboard")
async def admin_dashboard(request: Request):
    return templates.TemplateResponse(request, "admin/dashboard.html")

@app.get("/admin/orders")
async def admin_orders(request: Request):
    return templates.TemplateResponse(request, "admin/orders.html")

@app.get("/admin/fleet")
async def admin_fleet(request: Request):
    return templates.TemplateResponse(request, "admin/fleet.html")

@app.get("/admin/analytics")
async def admin_analytics(request: Request):
    return templates.TemplateResponse(request, "admin/analytics.html")

@app.get("/supplier/dashboard")
async def supplier_dashboard(request: Request):
    return templates.TemplateResponse(request, "supplier/dashboard.html")

@app.get("/supplier/new-order")
async def supplier_new_order(request: Request):
    return templates.TemplateResponse(request, "supplier/new_order.html")

@app.get("/customer/dashboard")
async def customer_dashboard(request: Request):
    return templates.TemplateResponse(request, "customer/home.html")


@app.get("/track/{tracking_id}")
async def customer_tracking(request: Request, tracking_id: str):
    return templates.TemplateResponse(request, "customer/live.html", { "tracking_id": tracking_id})

@app.get("/driver/dashboard")
async def driver_dashboard(request: Request):
    return templates.TemplateResponse(request, "driver/dashboard.html")

@app.get("/driver/navigation")
async def driver_navigation(request: Request):
    return templates.TemplateResponse(request, "driver/navigation.html")


@app.get("/health/ready", include_in_schema=False)
async def readiness():
    from sqlalchemy import text
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))
    return {"status": "ready"}
