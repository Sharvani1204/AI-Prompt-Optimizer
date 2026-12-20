import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import database as db
from backend.config import APP_DESCRIPTION, APP_TITLE, APP_VERSION, CORS_ORIGINS
from backend.routers import auth, optimization, user_keys

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

db.init_db()

app = FastAPI(
    title=APP_TITLE,
    description=APP_DESCRIPTION,
    version=APP_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(optimization.router)
app.include_router(user_keys.router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
