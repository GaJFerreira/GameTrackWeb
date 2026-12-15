from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routers import steam_router, user_router, game_router, meta_router, recommendations_router, auth_router

app = FastAPI(title="GameTrack API")

origins = [
    "http://localhost:3000",
    "https://gametrack-web.web.app",
    "https://gametrack-web.firebaseapp.com"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(steam_router.router, prefix="/api")
app.include_router(user_router.router, prefix="/api")
app.include_router(game_router.router, prefix="/api")
app.include_router(meta_router.router, prefix="/api")
app.include_router(recommendations_router.router, prefix="/api")
app.include_router(auth_router.router, prefix="/api")

@app.get("/")
def read_root():
    return {"message": "API do GameTrack (Estruturada) está online!"}
