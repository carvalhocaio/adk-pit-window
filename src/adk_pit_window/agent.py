from google.adk.agents import LlmAgent
from google.adk.models.base_llm import BaseLlm

from .prompts import DESCRIPTION, INSTRUCTION
from .settings import get_settings
from .tools import (
    check_field_spray_window,
    check_weather_spray_window,
    get_typical_spray_hours,
    list_fields,
)

AGENT_NAME = "pit_window"


def build_agent(model: str | BaseLlm) -> LlmAgent:
    return LlmAgent(
        name=AGENT_NAME,
        model=model,
        description=DESCRIPTION,
        instruction=INSTRUCTION,
        tools=[
            list_fields,
            check_field_spray_window,
            check_weather_spray_window,
            get_typical_spray_hours,
        ],
    )


root_agent = build_agent(get_settings().agent_model)
