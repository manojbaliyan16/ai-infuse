"""Printing each project function as it is entered and left. Turn it on with TRACE=1.

It exists so you can see which function the app is in while you use it.
"""

# (104) Import the hooks Python offers for watching calls.
import inspect
import sys
import threading
import time
from pathlib import Path

from chat_pdf import ROOT

PROJECT = str(ROOT)
STATE = threading.local()


# (105) Report calls to functions in this project only.
def watch(frame, event, arg):
    """What: prints the file and function on entry, and the time taken on exit.

    Why: arguments are never printed, so keys and document text stay out of the terminal.

    @param frame: The function call Python is running
    @param event: "call" or "return"
    @param arg: The value being returned, not used
    """
    code = frame.f_code
    if event not in ("call", "return") or code.co_name.startswith("<") or code.co_name == "watch":
        return
    if not code.co_filename.startswith(PROJECT) or "tests" in code.co_filename:
        return
    if not hasattr(STATE, "started"):
        STATE.started = {}
    name = f"{Path(code.co_filename).stem}.{code.co_name}"
    key = id(frame)
    if event == "call" and key not in STATE.started:
        print(f"{'  ' * len(STATE.started)}-> {name}", flush=True)
        STATE.started[key] = time.perf_counter()
    elif event == "return" and key in STATE.started:
        # A generator returns at every piece it hands out; report only the last one.
        if code.co_flags & inspect.CO_GENERATOR and arg is not None:
            return
        taken = (time.perf_counter() - STATE.started.pop(key)) * 1000
        print(f"{'  ' * len(STATE.started)}<- {name} {taken:.0f} ms", flush=True)


# (106) Switch the watching on.
def start():
    """What: watches this thread and every thread started later.

    Why: Gradio runs each user action in its own thread.
    """
    threading.setprofile(watch)
    sys.setprofile(watch)
