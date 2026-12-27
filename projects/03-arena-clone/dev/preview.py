"""Developer tool: the app with FAKE models, so the layout can be photographed and clicked. Not part of the app.

    ../../.venv/bin/python dev/preview.py 7871

The answers in dev/dev_fake.py are invented text for layout checks. They are not model output and must never go in the README.
"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import launch_kwargs
from arena_clone.config import PAIR
from dev_fake import fake_ask
from arena_clone.screen.ui import build_app

if __name__ == "__main__":
    port = int(sys.argv[1])
    demo = build_app(ask=fake_ask, list_models=lambda key: list(PAIR), db=Path(tempfile.mkdtemp()) / "preview.db", env={"GROQ_API_KEY": "preview-not-a-key"})
    demo.launch(server_port=port, **launch_kwargs())
