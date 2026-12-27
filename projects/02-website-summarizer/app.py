"""Start AI Cited Summarizer: ../../.venv/bin/python app.py"""
from summarizer.screen.theme import CSS, HEAD, JS, build_theme
from summarizer.screen.ui import build_app


def launch_kwargs() -> dict:
    return {"theme": build_theme(), "css": CSS, "head": HEAD, "js": JS, "footer_links": [], "show_error": False}


def main() -> None:
    build_app().launch(**launch_kwargs())


if __name__ == "__main__":
    main()
