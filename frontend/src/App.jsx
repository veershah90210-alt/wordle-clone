import { useEffect, useState } from "react";
import "./App.css";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const MAX_ATTEMPTS = 6;
const WORD_LENGTH = 5;
const KEYBOARD_ROWS = [
  ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"],
  ["A", "S", "D", "F", "G", "H", "J", "K", "L"],
  ["ENTER", "Z", "X", "C", "V", "B", "N", "M", "BACKSPACE"],
];

function App() {
  const [gameId, setGameId] = useState("");
  const [guesses, setGuesses] = useState([]);
  const [currentWord, setCurrentWord] = useState("");
  const [status, setStatus] = useState("loading");
  const [message, setMessage] = useState("");
  const [targetWord, setTargetWord] = useState("");

  useEffect(() => {
    startGame();
  }, []);

  useEffect(() => {
    function handleKeyDown(event) {
      if (status !== "in_progress") return;

      if (event.key === "Enter") {
        submitGuess();
      } else if (event.key === "Backspace") {
        setCurrentWord((word) => word.slice(0, -1));
      } else if (/^[a-zA-Z]$/.test(event.key)) {
        setCurrentWord((word) =>
          word.length < WORD_LENGTH ? word + event.key.toUpperCase() : word
        );
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  });

  async function startGame() {
    setStatus("loading");
    setMessage("");
    setTargetWord("");

    try {
      const response = await fetch(`${API_URL}/game/start`, {
        method: "POST",
      });

      if (!response.ok) {
        throw new Error("Could not start game");
      }

      const data = await response.json();
      setGameId(data.game_id);
      setGuesses([]);
      setCurrentWord("");
      setStatus("in_progress");
    } catch (error) {
      setStatus("error");
      setMessage(error.message);
    }
  }

  async function submitGuess() {
    if (status !== "in_progress") return;

    if (currentWord.length !== WORD_LENGTH) {
      setMessage("Enter a five-letter word");
      return;
    }

    try {
      const response = await fetch(
        `${API_URL}/game/${gameId}/guess`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ guess: currentWord }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        setMessage(data.detail || "Invalid guess");
        return;
      }

      setGuesses((previous) => [
        ...previous,
        { word: data.guess, states: data.states },
      ]);
      setCurrentWord("");
      setStatus(data.status);
      setTargetWord(data.target || "");

      if (data.status === "won") {
        setMessage("Brilliant! You found the word.");
      } else if (data.status === "lost") {
        setMessage("Out of tries — the word was:");
      } else {
        setMessage("");
      }
    } catch {
      setMessage("Could not reach the server");
    }
  }

  function pressKey(key) {
    if (status !== "in_progress") return;

    if (key === "ENTER") {
      submitGuess();
    } else if (key === "BACKSPACE") {
      setCurrentWord((word) => word.slice(0, -1));
    } else {
      setCurrentWord((word) =>
        word.length < WORD_LENGTH ? word + key : word
      );
    }
  }

  function getKeyboardState(key) {
    let bestState = "";
    const priority = { absent: 1, present: 2, correct: 3 };

    guesses.forEach((guess) => {
      guess.word.split("").forEach((letter, index) => {
        if (
          letter === key &&
          (priority[guess.states[index]] || 0) > (priority[bestState] || 0)
        ) {
          bestState = guess.states[index];
        }
      });
    });

    return bestState;
  }

  function getTileClass(rowIndex, columnIndex) {
    const guess = guesses[rowIndex];

    if (guess) {
      return `tile ${guess.states[columnIndex]}`;
    }

    if (rowIndex === guesses.length && currentWord[columnIndex]) {
      return "tile current";
    }

    return "tile";
  }

  function getTileLetter(rowIndex, columnIndex) {
    if (guesses[rowIndex]) {
      return guesses[rowIndex].word[columnIndex];
    }

    if (rowIndex === guesses.length) {
      return currentWord[columnIndex] || "";
    }

    return "";
  }

  return (
    <main className="game">
      <h1>Wordle</h1>
      <p className="subtitle">Guess the five-letter word in six tries.</p>

      <div className="message" role="status" aria-live="polite">
        {message}
        {status === "lost" && targetWord && (
          <strong className="answer-word"> {targetWord}</strong>
        )}
      </div>

      <section className="board" aria-label="Wordle board">
        {Array.from({ length: MAX_ATTEMPTS }, (_, rowIndex) => (
          <div className="row" key={rowIndex}>
            {Array.from({ length: WORD_LENGTH }, (_, columnIndex) => (
              <div
                className={getTileClass(rowIndex, columnIndex)}
                key={columnIndex}
              >
                {getTileLetter(rowIndex, columnIndex)}
              </div>
            ))}
          </div>
        ))}
      </section>

      {(status === "won" || status === "lost" || status === "error") && (
        <button className="restart" onClick={startGame} type="button">
          Play Again
        </button>
      )}

      <section className="keyboard" aria-label="On-screen keyboard">
        {KEYBOARD_ROWS.map((row) => (
          <div className="keyboard-row" key={row.join("")}>
            {row.map((key) => (
              <button
                className={`key ${key.length > 1 ? "wide-key" : ""} ${getKeyboardState(key)}`}
                onClick={() => pressKey(key)}
                key={key}
                type="button"
                disabled={status !== "in_progress"}
              >
                {key === "BACKSPACE" ? "⌫" : key}
              </button>
            ))}
          </div>
        ))}
      </section>

      <p className="game-id">Game: {gameId || "Starting..."}</p>
    </main>
  );
}

export default App;