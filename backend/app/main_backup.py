from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import (
    analysis_sessions,
    chat,
    document_routes,
    documents,
    evaluations,
    procurement_requirements,
    procurement_routes,
    reports,
    vendor_routes,
    vendors,
)


app = FastAPI()

# CORS
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

api_modules = [
    analysis_sessions,
    chat,
    document_routes,
    documents,
    evaluations,
    procurement_requirements,
    procurement_routes,
    reports,
    vendor_routes,
    vendors,
]

for module in api_modules:
    if hasattr(module, "router"):
        app.include_router(module.router)


@app.get("/")
def health():
    return {"status": "ok working"}