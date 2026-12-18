import asyncio
from collections.abc import AsyncGenerator

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import InMemoryRunner
from google.genai import types
from pydantic import Field

from adk_pit_window.agent import build_agent


class ScriptedLlm(BaseLlm):
    model: str = "scripted"
    script: list[types.Part]
    requests: list[LlmRequest] = Field(default_factory=list)

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        self.requests.append(llm_request.model_copy(deep=True))
        part = self.script[len(self.requests) - 1]
        yield LlmResponse(content=types.Content(role="model", parts=[part]))


def test_agent_feeds_the_tool_verdict_back_to_the_model() -> None:
    llm = ScriptedLlm(
        script=[
            types.Part.from_function_call(
                name="check_field_spray_window", args={"field_id": "C03"}
            ),
            types.Part(text="NO GO"),
        ]
    )

    events = asyncio.run(
        InMemoryRunner(agent=build_agent(llm)).run_debug("C03?", quiet=True)
    )

    responses = [r for event in events for r in event.get_function_responses()]
    assert len(responses) == 1
    assert responses[0].response is not None
    assert responses[0].response["verdict"] == "no_go"
    assert len(llm.requests) == 2


def test_model_receives_every_tool() -> None:
    llm = ScriptedLlm(script=[types.Part(text="ok")])

    asyncio.run(InMemoryRunner(agent=build_agent(llm)).run_debug("hi", quiet=True))

    assert set(llm.requests[0].tools_dict) == {
        "list_fields",
        "check_field_spray_window",
        "check_weather_spray_window",
        "get_typical_spray_hours",
    }
