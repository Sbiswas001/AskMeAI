from fastapi import FastAPI, HTTPException
from uuid import uuid4
from pydantic import BaseModel, Field
from app.core.chat_handler import create_conversation_history, handle_chat

class ChatRequest(BaseModel):
    session_id: str | None = None
    message: str = Field(min_length=1)

class ChatResponse(BaseModel):
    session_id: str
    message: str

app = FastAPI()

@app.get("/")
def home():
    return {
        "message": "Hi! This is AskMeAPI! It is Running!"
    }

conversation_history = {}

@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    session_id = request.session_id or str(uuid4())

    if session_id not in conversation_history:
        conversation_history[session_id] = create_conversation_history()
    
    history = conversation_history[session_id]

    answer = handle_chat(request.message, history)
    if answer is None:
        raise HTTPException(status_code=500, detail="Chat handler returned no answer")

    return ChatResponse(
        session_id=session_id,
        message=answer
    )