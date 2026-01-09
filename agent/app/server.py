from fastapi import FastAPI,APIRouter
from fastapi.middleware.cors import CORSMiddleware
from app.services.socket import sio
from socketio import ASGIApp

from app.api.webrtc import webrtc_router



app = FastAPI()

socket_app = ASGIApp(sio,other_asgi_app=app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(webrtc_router)







