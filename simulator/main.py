import asyncio
import base64
import random
import time
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from simulator.config import settings
from simulator.state_store import F5StateStore
from simulator.routers import auth, virtual_servers, pools, nodes, system, simulator_admin

# Global singleton state store
state_store = F5StateStore()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup log
    print(f"[*] Starting {settings.APP_NAME} v{settings.VERSION}")
    print(f"[*] Auth Required: {settings.AUTH_REQUIRED} (User: {settings.DEFAULT_USERNAME})")
    print(f"[*] Port: {settings.PORT} | SSL: {settings.SSL_ENABLED}")
    yield
    print(f"[*] Stopping {settings.APP_NAME}")

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="Full-featured Mock F5 BIG-IP iControl REST API for local offline development, testing, and CI/CD.",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Enable CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def f5_traffic_and_auth_middleware(request: Request, call_next):
    # 1. Fault Injection & Latency Simulation
    fault = state_store.fault_config
    if fault.get("enabled", False):
        pattern = fault.get("target_endpoint_pattern")
        if not pattern or pattern in request.url.path:
            # Latency delay
            delay_ms = fault.get("simulate_delay_ms", 0)
            if delay_ms > 0:
                await asyncio.sleep(delay_ms / 1000.0)

            # Failure rate check
            fail_pct = fault.get("failure_rate_pct", 0)
            if fail_pct > 0 and random.randint(1, 100) <= fail_pct:
                err_code = fault.get("error_status_code", 500)
                return JSONResponse(
                    status_code=err_code,
                    content={
                        "code": err_code,
                        "message": f"Simulated fault injection error ({err_code}) on {request.url.path}",
                        "errorStack": []
                    }
                )
    elif settings.LATENCY_MS > 0:
        await asyncio.sleep(settings.LATENCY_MS / 1000.0)

    # 2. Authentication validation
    path = request.url.path
    bypass_paths = [
        "/docs", "/redoc", "/openapi.json", "/healthz",
        "/mgmt/shared/authn/login", "/mgmt/simulator"
    ]
    should_bypass = any(path.startswith(bp) for bp in bypass_paths)

    if settings.AUTH_REQUIRED and not should_bypass and request.method != "OPTIONS":
        auth_header = request.headers.get("Authorization", "")
        f5_token = request.headers.get("X-F5-Auth-Token", "")

        authenticated = False

        # Token check
        if f5_token and f5_token in state_store.auth_tokens:
            authenticated = True

        # Basic Auth check
        elif auth_header.startswith("Basic "):
            try:
                encoded = auth_header.split(" ", 1)[1]
                decoded = base64.b64decode(encoded).decode("utf-8")
                username, password = decoded.split(":", 1)
                if username == settings.DEFAULT_USERNAME and password == settings.DEFAULT_PASSWORD:
                    authenticated = True
            except Exception:
                authenticated = False

        if not authenticated:
            return JSONResponse(
                status_code=401,
                content={
                    "code": 401,
                    "message": "Authentication failed. Provide valid X-F5-Auth-Token or Basic credentials.",
                    "errorStack": []
                }
            )

    response = await call_next(request)
    return response

@app.get("/healthz", tags=["Health"])
async def healthz():
    return {
        "status": "healthy",
        "service": "f5-icontrol-simulator",
        "version": settings.VERSION
    }

@app.get("/", tags=["Health"])
async def root():
    return {
        "message": "F5 BIG-IP iControl REST API Simulator is running.",
        "version": settings.VERSION,
        "docs": "/docs",
        "endpoints": {
            "virtual_servers": "/mgmt/tm/ltm/virtual",
            "pools": "/mgmt/tm/ltm/pool",
            "nodes": "/mgmt/tm/ltm/node",
            "system_traffic": "/mgmt/tm/sys/traffic",
            "system_failover": "/mgmt/tm/sys/failover",
            "simulator_admin": "/mgmt/simulator/summary"
        }
    }

# Register API Routers
app.include_router(auth.router)
app.include_router(virtual_servers.router)
app.include_router(pools.router)
app.include_router(nodes.router)
app.include_router(system.router)
app.include_router(simulator_admin.router)
