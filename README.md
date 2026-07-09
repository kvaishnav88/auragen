# AuraGen (Python-only Edition)

Self-healing generative UI, rewritten as a single Python application
using [NiceGUI](https://nicegui.io/). No React, no hand-written
JavaScript/Vue files — every line you write and read is Python.
NiceGUI runs on FastAPI and handles the browser side invisibly,
the same way a tool like Streamlit does.

## How it works (the agent loop)

```
main.py (NiceGUI page)
   │
   ├─ mouse/click/keyboard events ──► friction_engine.py (score it)
   │
   │        score >= threshold?
   │                │ yes
   │        codegen_agent.py ──► calls GPT-4o, returns raw Python source
   │                │
   │        validator.py ──► ast.parse + walk, rejects unsafe code
   │                │
   │        dynamic_renderer.py ──► exec()'s the validated code in a
   │                                 locked-down namespace, calls
   │                                 build_wizard(...) to render live
   │
   └─ falls back to a safe static message if anything fails
```

## Files, in the order to upload/commit

1. `requirements.txt`, `.env.example`
2. `friction_engine.py` — pure math, test this first in isolation
3. `design_system.py` — the allow-lists used by both the prompt and the validator
4. `codegen_agent.py` — calls OpenAI's API
5. `validator.py` — the safety layer, uses only Python's built-in `ast` module
6. `dynamic_renderer.py` — executes validated code in a restricted namespace
7. `complex_form.py` — the original "before" form
8. `main.py` — wires everything together into one running app

## Running it

```bash
pip install -r requirements.txt
cp .env.example .env      # then paste in your real OpenAI API key
python main.py
```

Open the URL NiceGUI prints (defaults to `http://localhost:8080`).
Move your mouse erratically and click rapidly on the form fields to
simulate frustration. Watch the score label update live — once it
crosses the threshold, the AI generates a simplified wizard and it's
swapped in without a page reload.

## Why this still needs *some* JavaScript under the hood

Browsers only execute JavaScript natively — no way around that for
any web UI. NiceGUI is the piece that hides this from you: you never
write, read, or touch a `.js` or `.vue` file anywhere in this
project. If you truly cannot have *any* JS running in the browser
(including framework-generated JS), the only way to hit that
requirement is a fully native desktop app (e.g. built with Python's
`tkinter` or `PyQt`) instead of a web page — let me know if you'd
rather go that route instead, since it changes the architecture
significantly (no browser, no mouse-based "web form" telemetry in
quite the same way).

## Testing the safety layer without installing NiceGUI

`validator.py` and `friction_engine.py` only use Python's standard
library, so you can sanity-check them right away:

```bash
python3 -c "
from friction_engine import Telemetry, compute_cognitive_load_score
print(compute_cognitive_load_score(Telemetry(mouse_velocity=600, hesitation_time_ms=2600, click_count=8)))
"
```

## Using the training dataset

`auragen_cognitive_load_dataset.csv` from the earlier step works
as-is — use it to validate `friction_engine.py`'s formula, or to
train a scikit-learn model to replace the hand-tuned scoring logic.
