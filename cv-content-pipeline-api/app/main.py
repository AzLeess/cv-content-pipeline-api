from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.documents import router as documents_router


app = FastAPI(
    title="CV Content Pipeline API",
    description=(
        "API permettant d'extraire et de structurer "
        "les informations d'un CV PDF."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)

app.include_router(documents_router)


@app.get(
    "/",
    tags=["System"],
)
def root() -> dict:
    return {
        "name": "CV Content Pipeline API",
        "version": "0.1.0",
        "status": "running",
        "documentation": "/docs",
    }


@app.get(
    "/health",
    tags=["System"],
)
def health() -> dict:
    return {
        "status": "healthy",
    }