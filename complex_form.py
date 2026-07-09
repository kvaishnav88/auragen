"""
Complex Form
-------------
The deliberately dense, unfriendly "before" state of the loan
application. Every field emits mouse and keyboard events that feed
into the Friction Engine.
"""

from nicegui import ui

FORM_FIELDS = [
    "full_name", "email", "phone_number", "annual_income",
    "loan_amount", "loan_purpose", "bank_account_number", "routing_number",
]


def build_complex_form(container, on_telemetry_event):
    """
    Renders the complex form inside `container`.
    `on_telemetry_event(field_name: str, current_data: dict)` is called
    on every focus/input/keydown so the caller can feed the Friction Engine.
    """
    form_data: dict = {field: "" for field in FORM_FIELDS}

    with container:
        with ui.card().classes("w-full max-w-md mx-auto p-4"):
            ui.label("Loan Application Form").classes("text-lg font-semibold text-gray-800")
            ui.label(
                "Fill out every field below. (Deliberately dense to demonstrate friction.)"
            ).classes("text-sm text-gray-500")

            for field in FORM_FIELDS:
                def make_handlers(f=field):
                    def on_change(e):
                        form_data[f] = e.value
                        on_telemetry_event(f, dict(form_data))

                    def on_keydown(e):
                        # e.args may contain the raw key pressed, depending on NiceGUI version
                        on_telemetry_event(f, dict(form_data))

                    return on_change, on_keydown

                on_change, on_keydown = make_handlers()

                inp = ui.input(label=field.replace("_", " ")).classes("w-full")
                inp.on("focus", lambda e, f=field: on_telemetry_event(f, dict(form_data)))
                inp.on_value_change(on_change)
                inp.on("keydown", on_keydown)

            ui.button("Submit", on_click=lambda: ui.notify("Submitted (demo only)")).classes(
                "w-full"
            )

    return form_data
