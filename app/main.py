from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.router import chat
import uvicorn

app = FastAPI(
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # hoặc chỉ định domain cụ thể
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Chỉ giữ lại router chat với OpenAI
app.include_router(chat.router)

if __name__ == "__main__":

    uvicorn.run(app, host="0.0.0.0", port=8000) 
