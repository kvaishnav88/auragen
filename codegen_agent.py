"""
Code-Gen Agent (LangChain + GPT-4o)
-------------------------------------
This is the "AI agent" piece of AuraGen, exactly as specified in the
original project brief: an LLM pipeline built with LangChain,
specifically prompted with the application's design system (allowed
NiceGUI elements and style classes), so it learns to output valid,
pre-styled component code for the exact field/context the user is
struggling with.

The pipeline has two chained steps (this is where LangChain actually
earns its place over a single raw API call):

  1. Friction Analysis Chain - the LLM first reasons, in plain
     language, about *why* this specific field is likely confusing
     given the form name and field name.
  2. Code Generation Chain - that analysis is then fed into a second
     prompt that asks the LLM to write the actual build_wizard()
     function, informed by its own diagnosis from step 1.

Both steps are wired together with LangChain's LCEL (`|` pipe syntax).
"""

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from design_system import DESIGN_SYSTEM_PROMPT

# Load .env here too, so this module works correctly regardless of
# what order main.py happens to import things in.
load_dotenv()

_llm = ChatOpenAI(
    model="gpt-4o",
    temperature=0.3,
    api_key=os.getenv("OPENAI_API_KEY"),
)

# ---------------------------------------------------------------------
# Step 1: Friction Analysis Chain
# ---------------------------------------------------------------------
_analysis_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are a UX researcher. In 2-3 sentences, explain the most likely "
        "reason a user is struggling at a specific form field, given the "
        "field name, the form's purpose, and their current frustration score. "
        "Be concrete and specific to this field - do not give generic advice.",
    ),
    (
        "human",
        "Form: {form_name}\n"
        "Field the user is stuck on: {field_name}\n"
        "Cognitive Load Score: {cognitive_load_score}\n"
        "Data already entered: {prefill_data}",
    ),
])

_analysis_chain = _analysis_prompt | _llm | StrOutputParser()

# ---------------------------------------------------------------------
# Step 2: Code Generation Chain
# ---------------------------------------------------------------------
_codegen_prompt = ChatPromptTemplate.from_messages([
    ("system", DESIGN_SYSTEM_PROMPT),
    (
        "human",
        "Form name: {form_name}\n"
        "The user is currently stuck at the field: \"{field_name}\"\n"
        "Their current Cognitive Load Score is: {cognitive_load_score}\n"
        "Data already entered so far (must be preserved via prefill_data): {prefill_data}\n\n"
        "A UX analysis of why this user is likely stuck:\n{friction_analysis}\n\n"
        "Generate the build_wizard function now, starting the user at the "
        "\"{field_name}\" step, and use the analysis above to decide how to "
        "simplify that specific step.",
    ),
])

_codegen_chain = _codegen_prompt | _llm | StrOutputParser()


def generate_simplified_component(
    field_name: str,
    form_name: str,
    prefill_data: dict,
    cognitive_load_score: float,
) -> str:
    """
    Runs the full two-step LangChain pipeline and returns the raw
    Python source code for the generated build_wizard() function.
    """
    friction_analysis = _analysis_chain.invoke({
        "form_name": form_name,
        "field_name": field_name,
        "cognitive_load_score": cognitive_load_score,
        "prefill_data": prefill_data,
    })

    generated_code = _codegen_chain.invoke({
        "form_name": form_name,
        "field_name": field_name,
        "cognitive_load_score": cognitive_load_score,
        "prefill_data": prefill_data,
        "friction_analysis": friction_analysis,
    })

    return generated_code.strip()


def get_fallback_component_code() -> str:
    """Returned when generation or validation fails, so the app never
    shows the user a broken screen."""
    return '''
def build_wizard(container, prefill_data: dict, on_complete):
    with container:
        ui.label("We noticed this form is a bit tricky. Please continue below.").classes("text-sm text-gray-500")
        ui.button("Continue with current form", on_click=lambda: on_complete(prefill_data)).classes("w-full")
'''.strip()
