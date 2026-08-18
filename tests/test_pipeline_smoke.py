"""Smoke test for the full orchestration, with all network boundaries mocked."""
import pytest

from src import pipeline
from src.errors import ImageParsingError
from src.models import ContractChangeOutput


class FakeContextualizationAgent:
    def __init__(self, *args, **kwargs):
        pass

    def run(self, original_text, amendment_text, callbacks=None):
        assert "ORIGINAL" in original_text
        assert "AMENDMENT" in amendment_text
        return "Section 1 <-> Section 1; Section 2 <-> Section 2 (new subclause 2.3)."


class FakeExtractionAgent:
    def __init__(self, *args, **kwargs):
        pass

    def run(self, context_map, original_text, amendment_text, callbacks=None):
        assert "Section 1" in context_map
        return ContractChangeOutput(
            sections_changed=["Section 2.3 - Payment Terms"],
            topics_touched=["Payment Terms"],
            summary_of_the_change="Added a new subclause requiring payment within 15 days.",
        )


def test_run_contract_analysis_end_to_end(tmp_path, monkeypatch):
    original_img = tmp_path / "original.png"
    amendment_img = tmp_path / "amendment.png"
    original_img.write_bytes(b"fake-original-bytes")
    amendment_img.write_bytes(b"fake-amendment-bytes")

    def fake_parse(image_path):
        label = "ORIGINAL" if "original" in image_path else "AMENDMENT"
        return {
            "text": f"{label} TEXT CONTENT",
            "model": "gpt-4o-2024-08-06",
            "prompt_tokens": 100,
            "completion_tokens": 200,
            "total_tokens": 300,
        }

    monkeypatch.setattr(pipeline, "parse_contract_image", fake_parse)
    monkeypatch.setattr(pipeline, "ContextualizationAgent", FakeContextualizationAgent)
    monkeypatch.setattr(pipeline, "ExtractionAgent", FakeExtractionAgent)
    monkeypatch.setattr(pipeline.langfuse_client, "flush", lambda: None)

    result = pipeline.run_contract_analysis(str(original_img), str(amendment_img))

    assert isinstance(result, ContractChangeOutput)
    assert result.sections_changed == ["Section 2.3 - Payment Terms"]
    assert result.topics_touched == ["Payment Terms"]
    assert "15 days" in result.summary_of_the_change


def test_run_contract_analysis_flushes_trace_on_failure(tmp_path, monkeypatch):
    """Even if a step fails, the partial trace must still reach Langfuse."""
    original_img = tmp_path / "original.png"
    original_img.write_bytes(b"fake-original-bytes")

    def fake_parse_that_fails(image_path):
        raise ImageParsingError("simulated GPT-4o outage")

    flush_calls = []
    monkeypatch.setattr(pipeline, "parse_contract_image", fake_parse_that_fails)
    monkeypatch.setattr(pipeline.langfuse_client, "flush", lambda: flush_calls.append(1))

    with pytest.raises(ImageParsingError, match="simulated GPT-4o outage"):
        pipeline.run_contract_analysis(str(original_img), str(original_img))

    assert flush_calls, "flush() must be called even when the pipeline raises"
