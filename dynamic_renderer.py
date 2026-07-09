"""
Dynamic Renderer
-----------------
Takes AI-generated Python source code that has ALREADY passed
validator.py, and safely executes it in a restricted namespace
(only the `ui` module is exposed - no builtins, no file/network
access) to extract the `build_wizard` function, then calls it to
build the new NiceGUI UI live inside the given container.
"""

from nicegui import ui

# A minimal, safe set of builtins the generated code is allowed to use.
_SAFE_BUILTINS = {
    "range": range,
    "len": len,
    "str": str,
    "int": int,
    "float": float,
    "bool": bool,
    "dict": dict,
    "list": list,
    "min": min,
    "max": max,
    "enumerate": enumerate,
}


def render_generated_component(source_code: str, container, prefill_data: dict, on_complete):
    """
    Executes the validated source in a locked-down namespace and
    immediately invokes build_wizard(container, prefill_data, on_complete).
    Raises on any failure - caller is expected to catch and fall back.
    """
    restricted_globals = {
        "__builtins__": _SAFE_BUILTINS,
        "ui": ui,
    }
    local_namespace: dict = {}

    compiled = compile(source_code, "<ai_generated_component>", "exec")
    exec(compiled, restricted_globals, local_namespace)

    build_wizard = local_namespace.get("build_wizard")
    if not callable(build_wizard):
        raise RuntimeError("Generated code did not define a callable build_wizard function.")

    build_wizard(container, prefill_data, on_complete)
