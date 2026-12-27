import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the project folder, for the summarizer package

import os
import time

from dotenv import load_dotenv

from summarizer.answering.engine import run
from summarizer.models import AppError

load_dotenv()
key = os.getenv("GROQ_API_KEY")
print("key loaded:", bool(key))

CASES = [
    ("general", "https://en.wikipedia.org/wiki/Python_(programming_language)"),
    ("teacher", "https://paulgraham.com/greatwork.html"),
    ("analyst", "https://www.bbc.com/news"),
]

for number, (role, url) in enumerate(CASES):
    if number:
        time.sleep(30)  # Groq's free tier allows about 8,000 tokens per minute for this model
    try:
        result = run(role=role, provider="groq", api_key=key, url=url)
    except AppError as e:
        print(f"{role:8} {url[:50]:50} AppError: {e}")
        continue
    sections = [(s.heading, len(s.items)) for s in result.sections]
    print(f"{role:8} {url[:50]:50} confirmed {result.confirmed}/{result.total}, truncated={result.truncated}, {sections}")
