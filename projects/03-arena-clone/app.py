"""Start AI Arena Clone: ../../.venv/bin/python app.py"""
from dotenv import load_dotenv

from arena_clone.screen.arena_css import ARENA_CSS
from arena_clone.screen.theme import CSS, HEAD, JS, build_theme
from arena_clone.screen.ui import build_app


def launch_kwargs() -> dict:
    return {"theme": build_theme(), "css": CSS + ARENA_CSS, "head": HEAD, "js": JS, "footer_links": [], "show_error": False}


def main() -> None:
    load_dotenv()  # finds GROQ_API_KEY in the nearest .env above this folder
    build_app().launch(**launch_kwargs())

if __name__ == "__main__":
    main()
