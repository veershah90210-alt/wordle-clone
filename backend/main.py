import random
import uuid
from collections import Counter

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app=FastAPI(title="Wordle Clone")

games={}

WORDS=["APPLE", "BERRY", "CRANE", "HOUSE", "LIGHT"]
MAX_ATTEMPTS=6

class GuessRequest(BaseModel):
    guess: str=Field(min_length=5, max_length=5)

def evaluate_guess(target: str, guess: str) -> list[str]:
    target=target.upper()
    guess=guess.upper()
    results=["absent"]*5
    remaining=Counter()

    for index, letter in enumerate(guess):
        if letter == target[index]:
            results[index]="correct"
        else:
            remaining[target[index]]+=1
    for index, letter in enumerate(guess):
        if results[index]=="correct":
            continue
        if remaining[letter]>0:
            results[index]="present"
            remaining[letter]-=1
    return results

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
@app.post("/game/{game_id}/guess")
def submit_guess(game_id: str, request: GuessRequest):
    game=games.get(game_id)
    if game is None:
        raise HTTPException(status_code=404, detail="Game not found")
    if game["status"] != "in_progress":
        raise HTTPException(status_code=400, detail="Game already finished")
    guess=request.guess.upper()
    if guess not in WORDS:
        raise HTTPException(status_code=400, detail="Not in allowed word list")

    target=game["target"]
    states=evaluate_guess(target, guess)
    game["guesses"].append({
        "word": guess,
        "states": states
    })
    if guess==target:
        game["status"]="won"
    elif len(game["guesses"])>=MAX_ATTEMPTS:
        game["status"]="lost"
    return {
        "guess" : guess,
        "states" : states,
        "attempts" : len(game["guesses"]),
        "status" : game["status"]
    }
@app.get("/game/{game_id}")
def get_game(game_id: str):
    game=games.get(game_id)
    if game is None:
        raise HTTPException(status_code=404, detail="Game not found")
    return {
        "game_id":game_id,
        "guesses":game["guesses"],
        "attempts":len(game["guesses"]),
        "status":game["status"]
    }
@app.post("/game/{game_id}/restart")
def restart_game(game_id: str):
    if game_id not in games:
        raise HTTPException(status_code=404, detail="Game not found")
    games[game_id]={
        "target":random.choice(WORDS),
        "guesses":[],
        "status":"in_progress"
    }
    return{
        "game_id":game_id,
        "guesses":[],
        "attempts":0,
        "status":"in_progress"
    }