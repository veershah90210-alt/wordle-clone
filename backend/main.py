import random
import uuid

from fastapi import FastAPI

app=FastAPI(title="Wordle Clone")

games={}

WORDS=["APPLE", "BERRY", "CRANE", "HOUSE", "LIGHT"]

@app.get("/health")
def health_check():
    return {"status":"ok"}

@app.post("/game/start")
def start_game():
    game_id=str(uuid.uuid4())

    games[game_id]={
        "target": random.choice(WORDS),
        "guesses": [],
        "status": "in_progress"
    }
    return {
        "game_id": game_id,
        "status": "in_progress"
    }