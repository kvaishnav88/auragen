"""
AuraGen - Main Application (100% Python)
------------------------------------------
Runs one NiceGUI app that:
  1. Renders the complex loan form and tracks mouse/click/keyboard behavior
  2. Feeds that telemetry into the Friction Engine to get a Cognitive Load Score
  3. When the score crosses the threshold, calls the Code-Gen Agent (GPT-4o)
     to write a simplified wizard as raw Python/NiceGUI source code
  4. Validates that code with validator.py (Python's ast module)
  5. Renders the validated code live via dynamic_renderer.py - no page reload
  6. Falls back gracefully if generation or validation ever fails

Run with:  python main.py
"""

import os
import time
from dotenv import load_dotenv
from nicegui import ui

load_dotenv()  # must run before importing modules that read env vars at import time

from friction_engine import Telemetry, SessionFrictionTracker, decide_ui_action
from codegen_agent import generate_simplified_component, get_fallback_component_code
from validator import validate_generated_component
from dynamic_renderer import render_generated_component
from complex_form import build_complex_form

TRIGGER_THRESHOLD = float(os.getenv("TRIGGER_THRESHOLD", 75))
APP_PORT = int(os.getenv("PORT", os.getenv("APP_PORT", 8080)))

tracker = SessionFrictionTracker(window_size=5)
already_triggered: set = set()


@ui.page("/")
def index():
    session_id = f"SESS-{int(time.time() * 1000)}"

    page_root = ui.column().classes("w-full min-h-screen gap-0")
    with page_root:
        status_label = ui.label("Cognitive Load Score: 0 - Action: no_action").classes(
            "text-sm text-gray-500 mx-auto"
        )
        content = ui.column().classes("w-full")

    # -- mouse telemetry state, purely in Python (closures over this dict) --
    state = {
        "last_x": 0.0,
        "last_y": 0.0,
        "last_t": time.time(),
        "last_velocity": 0.0,
        "click_times": [],
        "correction_count": 0,
        "scroll_jitter": 0,
        "last_scroll_y": 0.0,
        "last_scroll_dir": 0,
        "hesitation_start": time.time(),
    }

    def handle_mouse_move(e):
        now = time.time()
        dt = max(now - state["last_t"], 0.001)
        dx = e.args.get("clientX", state["last_x"]) - state["last_x"]
        dy = e.args.get("clientY", state["last_y"]) - state["last_y"]
        distance = (dx ** 2 + dy ** 2) ** 0.5
        velocity = distance / dt
        acceleration = abs(velocity - state["last_velocity"]) / dt

        state["last_velocity"] = velocity
        state["last_x"] = e.args.get("clientX", state["last_x"])
        state["last_y"] = e.args.get("clientY", state["last_y"])
        state["last_t"] = now

        state["_velocity"] = velocity
        state["_acceleration"] = acceleration

    def handle_click(e):
        now = time.time()
        state["click_times"] = [t for t in state["click_times"] if now - t < 3] + [now]

    def on_telemetry_event(field_name: str, current_form_data: dict):
        now = time.time()
        hesitation_ms = (now - state["hesitation_start"]) * 1000
        state["hesitation_start"] = now

        telemetry = Telemetry(
            mouse_velocity=state.get("_velocity", 0.0),
            mouse_acceleration=state.get("_acceleration", 0.0),
            hesitation_time_ms=hesitation_ms,
            click_count=len(state["click_times"]),
            click_error_rate=min(len(state["click_times"]) / 10, 1.0),
            scroll_jitter_count=state["scroll_jitter"],
            correction_count=state["correction_count"],
        )

        result = tracker.record_event(session_id, telemetry)
        action = decide_ui_action(result["smoothed_score"], TRIGGER_THRESHOLD)
        status_label.text = f"Cognitive Load Score: {result['smoothed_score']} - Action: {action}"

        if action == "trigger_wizard_regeneration" and session_id not in already_triggered:
            already_triggered.add(session_id)
            trigger_regeneration(field_name, current_form_data, result["smoothed_score"])

    def trigger_regeneration(field_name: str, prefill_data: dict, score: float):
        ui.notify("High friction detected - generating a simpler form...", type="warning")

        try:
            code = generate_simplified_component(
                field_name=field_name,
                form_name="loan_application",
                prefill_data=prefill_data,
                cognitive_load_score=score,
            )
        except Exception as ex:  # noqa: BLE001
            print(f"[agent] generation failed: {ex}")
            code = None

        valid, errors = (False, ["generation failed"]) if code is None else validate_generated_component(code)

        used_fallback = False
        if not valid:
            print(f"[validator] rejected generated component: {errors}")
            code = get_fallback_component_code()
            used_fallback = True

        content.clear()

        def on_complete(final_data):
            ui.notify(f"Wizard completed: {final_data}", type="positive")

        try:
            render_generated_component(code, content, prefill_data, on_complete)
            if used_fallback:
                ui.notify("Showing fallback form (AI generation was rejected for safety).", type="info")
        except Exception as ex:  # noqa: BLE001
            print(f"[renderer] failed to render generated component: {ex}")
            content.clear()
            with content:
                ui.label(f"Could not render generated UI ({ex}). Reverting to original form.").classes(
                    "text-sm text-gray-500"
                )
                rebuild_original_form()

    def rebuild_original_form():
        build_complex_form(content, on_telemetry_event)

    # attach page-level listeners (pure Python callbacks, NiceGUI handles the browser side).
    # These MUST be attached to a real Element (page_root), not ui.query(), which only
    # supports styling and has no .on() method for events.
    page_root.on("mousemove", handle_mouse_move, args=["clientX", "clientY"])
    page_root.on("click", handle_click)

    rebuild_original_form()


ui.run(host="0.0.0.0", port=APP_PORT, title="AuraGen - Self-Healing UI (Python)", reload=False)
