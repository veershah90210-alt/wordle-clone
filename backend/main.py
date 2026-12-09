import random
import re
import uuid
from collections import Counter

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app=FastAPI(title="Wordle Clone")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://wordle-clone-three-tau.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

games={}

FALLBACK_WORDS=["APPLE", "BERRY", "CRANE", "HOUSE", "LIGHT"]
WORDS=set(FALLBACK_WORDS)
MAX_ATTEMPTS=6

DATAMUSE_URL="https://api.datamuse.com/words"
DICTIONARY_URL="https://api.dictionaryapi.dev/api/v2/entries/en"
validated_words=set()
invalid_words=set()

async def load_five_letter_words():
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response=await client.get(
                DATAMUSE_URL,
                params={"sp":"?????", "md":"d", "max":1000}
            )
            response.raise_for_status()

        fetched={
            item["word"].upper()
            for item in response.json()
            if re.fullmatch(r"[A-Z]{5}", item["word"].upper())
        }

        if fetched:
            return fetched
    except (httpx.HTTPError, ValueError):
        pass

    return set(FALLBACK_WORDS)

async def is_dictionary_word(word: str) -> bool:
    if word in validated_words:
        return True
    if word in invalid_words:
        return False

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response=await client.get(f"{DICTIONARY_URL}/{word.lower()}")
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Dictionary service unavailable")

    if response.status_code == 200:
        validated_words.add(word)
        return True
    if response.status_code == 404:
        invalid_words.add(word)
        return False

    raise HTTPException(status_code=503, detail="Dictionary service unavailable")

@app.on_event("startup")
async def populate_word_list():
    global WORDS
    WORDS=await load_five_letter_words()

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
        "target": random.choice(tuple(WORDS)),
        "guesses": [],
        "status": "in_progress"
    }
    return {
        "game_id": game_id,
        "status": "in_progress"
    }
@app.post("/game/{game_id}/guess")
async def submit_guess(game_id: str, request: GuessRequest):
    game=games.get(game_id)
    if game is None:
        raise HTTPException(status_code=404, detail="Game not found")
    if game["status"] != "in_progress":
        raise HTTPException(status_code=400, detail="Game already finished")
    guess=request.guess.upper()

    if not await is_dictionary_word(guess):
        raise HTTPException(status_code=400, detail="Not found in the dictionary")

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
    result = {
        "guess" : guess,
        "states" : states,
        "attempts" : len(game["guesses"]),
        "status" : game["status"]
    }
    if game["status"] == "lost":
        result["target"] = target
    return result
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
@app.post("/words/refresh")
async def refresh_words():
    global WORDS
    WORDS=await load_five_letter_words()

    return {
        "word_count": len(WORDS),
        "status": "refreshed"
    }

@app.post("/game/{game_id}/restart")
def restart_game(game_id: str):
    if game_id not in games:
        raise HTTPException(status_code=404, detail="Game not found")
    games[game_id]={
        "target":random.choice(tuple(WORDS)),
        "guesses":[],
        "status":"in_progress"
    }
    return{
        "game_id":game_id,
        "guesses":[],
        "attempts":0,
        "status":"in_progress"
    }
