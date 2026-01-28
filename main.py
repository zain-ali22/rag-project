from fastapi import FastAPI
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from utils.rate_limiter import limiter
from routes.ingest_routes import ingest_router
from routes.query_routes import router as rag_router
from routes.auth_routes import router as auth_router
from ingestion.weather_mcp import mcp  
from routes.weather_routes import router as weather_router

app = FastAPI(title="SMART-RAG API")

app.state.limiter = limiter

app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.include_router(ingest_router)
app.include_router(rag_router)
app.include_router(auth_router)
app.include_router(weather_router)


@app.get("/")
def read_root():
    return {"message": "Welcome to the SMART-RAG API"}


