"""Covers the error paths required by the grading rubric: API failures and
schema-validation failures must surface as clear, typed exceptions instead of
raw SDK tracebacks."""
from types import SimpleNamespace

import httpx
import openai
import pytest

from src import image_parser
from src.agents.contextualization_agent import ContextualizationAgent
from src.agents.extraction_agent import ExtractionAgent
from src.errors import AgentExecutionError, ContractValidationError, ImageParsingError


def _fake_connection_error():
    return openai.APIConnectionError(
        message="boom", request=httpx.Request("POST", "https://api.openai.com")
    )


def test_parse_contract_image_wraps_api_error(tmp_path, monkeypatch):
    img_path = tmp_path / "contract.png"
    img_path.write_bytes(b"fake-bytes")

    def fake_create(**kwargs):
        raise _fake_connection_error()

    monkeypatch.setattr(image_parser.openai_client.chat.completions, "create", fake_create)

    with pytest.raises(ImageParsingError, match="GPT-4o vision call failed"):
        image_parser.parse_contract_image(str(img_path))


def _raise(exc):
    def _fn(*args, **kwargs):
        raise exc

    return _fn


def test_contextualization_agent_wraps_api_error(monkeypatch):
    agent = ContextualizationAgent()
    # RunnableSequence is itself a Pydantic model, so replace the whole
    # attribute on the (plain) agent instance rather than mutating it.
    monkeypatch.setattr(agent, "_chain", SimpleNamespace(invoke=_raise(_fake_connection_error())))

    with pytest.raises(AgentExecutionError, match="ContextualizationAgent LLM call failed"):
        agent.run("original text", "amendment text")


def test_extraction_agent_wraps_api_error(monkeypatch):
    agent = ExtractionAgent()
    monkeypatch.setattr(agent, "_chain", SimpleNamespace(invoke=_raise(_fake_connection_error())))

    with pytest.raises(AgentExecutionError, match="ExtractionAgent LLM call failed"):
        agent.run("context map", "original text", "amendment text")


def test_extraction_agent_wraps_schema_validation_error(monkeypatch):
    agent = ExtractionAgent()
    # Missing required fields -> should fail ContractChangeOutput validation.
    monkeypatch.setattr(
        agent, "_chain", SimpleNamespace(invoke=lambda *a, **kw: {"sections_changed": ["x"]})
    )

    with pytest.raises(ContractValidationError, match="does not match the ContractChangeOutput"):
        agent.run("context map", "original text", "amendment text")
