from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.keywords import router as keywords_router
from app.api.webhook import router as webhook_router
from app.api.messages import router as messages_router
from app.api.settings import router as settings_router
from app.api.auth import router as auth_router

app = FastAPI(
    title="Instagram Auto Reply Bot",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(keywords_router)
app.include_router(webhook_router)
app.include_router(messages_router)
app.include_router(settings_router)
app.include_router(auth_router)

@app.get("/health")
async def health_check():
    return {"status": "ok"}