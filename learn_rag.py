"""Lesson 1 demo: embed 5 sentences and 1 question, then show which sentence is closest.

Run from the repo root:  python learn_rag.py
Uses Gemini when GEMINI_API_KEY is set, otherwise a small local hashing embedder
so the lesson still runs offline (the provider used is printed in the output).
"""
import asyncio  # lets us await async embedding calls
import os  # reads GEMINI_API_KEY from environment variables
import sys  # lets us add the backend folder to Python's import path
from pathlib import Path  # builds cross-platform file paths

import numpy as np  # handles vectors and the dot-product similarity

ROOT = Path(__file__).resolve().parent  # folder where this script lives
BACKEND = ROOT / "backend"  # folder that contains the app package
sys.path.insert(0, str(BACKEND))  # make `app` importable from repo root

try:  # load backend/.env if it exists, without overwriting real env vars
    from dotenv import load_dotenv  # reads KEY=VALUE lines into os.environ
    load_dotenv(BACKEND / ".env")  # file path to the backend env file
except Exception:  # dotenv is optional; the script still works without it
    pass  # ignore missing dotenv on a fresh machine

from app.rag.embeddings import build_local_vocab, gemini_embed, local_embed  # embedding functions

SENTENCES = [  # the 5 short "knowledge" sentences we will search
    "Fazal is a Full Stack Web Developer and AI Engineer.",  # sentence 1: role
    "Fazal studies Software Engineering at Sarhad University.",  # sentence 2: education
    "Fazal builds projects with FastAPI, React and MongoDB.",  # sentence 3: tech stack
    "Fazal is open to internships and entry-level roles.",  # sentence 4: availability
    "Fazal lives in Abbottabad, Pakistan.",  # sentence 5: location
]  # end of sentences list

QUESTION = "Where does Fazal live?"  # the question we want to match to one sentence
LOCAL_VOCAB = build_local_vocab(SENTENCES + [QUESTION])  # offline word index from these 6 texts


async def embed_text(text: str, use_gemini: bool, api_key: str) -> np.ndarray:  # one helper for both providers
    if use_gemini:  # if a Gemini key is available
        values = await gemini_embed(  # call Gemini embedContent
            text,  # text to turn into a vector
            api_key=api_key,  # secret key from environment only
            task_type="SEMANTIC_SIMILARITY",  # task type for comparing sentences
        )  # end Gemini call
        return np.array(values, dtype=np.float32)  # convert list to numpy vector
    return np.array(local_embed(text, vocab=LOCAL_VOCAB), dtype=np.float32)  # offline fallback vector


async def main() -> None:  # async main because Gemini calls are async
    api_key = os.getenv("GEMINI_API_KEY", "").strip()  # read key from env, never hardcode it
    use_gemini = bool(api_key)  # use Gemini only when a key exists
    provider = "Gemini (gemini-embedding-001)" if use_gemini else "local-hash offline fallback"  # label output
    print(f"Provider: {provider}\n")  # tell the learner which embedder produced numbers

    sentence_vectors = []  # will hold one vector per sentence
    for sentence in SENTENCES:  # loop over the 5 sentences
        sentence_vectors.append(await embed_text(sentence, use_gemini, api_key))  # embed one sentence
    question_vector = await embed_text(QUESTION, use_gemini, api_key)  # embed the question the same way

    print(f"Question: {QUESTION}\n")  # show the question being searched
    print("Similarity of each sentence to the question (cosine, higher = closer):")  # explain the score
    scores = []  # collect (index, score) pairs
    for index, vector in enumerate(sentence_vectors):  # compare question with every sentence
        score = float(np.dot(question_vector, vector))  # vectors are normalised, so dot = cosine similarity
        scores.append((index, score))  # remember this score
        print(f"  {score:.4f}  {SENTENCES[index]}")  # print score next to the sentence

    best_index, best_score = max(scores, key=lambda item: item[1])  # pick highest score
    print(f"\nClosest sentence (score {best_score:.4f}): {SENTENCES[best_index]}")  # show winner


if __name__ == "__main__":  # run only when executed as a script
    asyncio.run(main())  # start the async event loop
