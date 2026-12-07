from fastapi import FastAPI

from backend.app.api.routes.health import router as health_router


app = FastAPI(
    title="Cashflow.ai API",
    description="Personal Financial Intelligence Platform",
    version="0.1.0"
)


app.include_router(health_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to Cashflow.ai",
        "status": "Backend is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Cashflow.ai"
    }