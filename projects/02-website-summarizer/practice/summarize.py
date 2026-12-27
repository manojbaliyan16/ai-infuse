import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the project folder, for the summarizer package

import os
from openai import OpenAI
from dotenv import load_dotenv
from summarizer.reading.scraper import fetch_website_contents

    
load_dotenv()

client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

model = "openai/gpt-oss-120b"

SYSTEM_PROMPT = """You summarize web pages for a busy reader.

Rules:
1. Start with one line, in bold, that says what the page is.
2. Then give 3 to 5 bullet points with the key facts.
3. Use only the text you are given. Do not add facts from memory.
4. If the text is too thin, or looks like a login page, an error page or a list of links, say so in one sentence and do not write a summary.
5. Keep the whole answer under 300 words.
"""

def summarize(url):
    fetched_content = fetch_website_contents(url)
    if fetched_content.startswith("Error"):
        return fetched_content
    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": fetched_content
            }
        ]
    )
    return response.choices[0].message.content


if __name__ == "__main__":
    test_urls = [
        "https://www.bbc.com/news",                                       # news
        "https://en.wikipedia.org/wiki/Python_(programming_language)",    # Wikipedia
        "https://paulgraham.com/greatwork.html",                          # blog essay
        "https://www.google.com",                                         # thin page
        "https://www.scaler.com/meetings/i/ai-infused-learning-1-2/archive",  # login wall
        "https://this-site-does-not-exist-12345.com",                     # bad URL
    ]
    for u in test_urls:
        print("=" * 60)
        print(u)
        print(summarize(u))
        print()


