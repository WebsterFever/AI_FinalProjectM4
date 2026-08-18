"""End-to-end orchestration of the contract comparison pipeline.

Trace structure produced in Langfuse:

contract-analysis
├── parse_original_contract
├── parse_amendment_contract
├── contextualization_agent (+ nested LLM generation, via LangChain callback)
└── extraction_agent (+ nested LLM generation, via LangChain callback)

Every span is marked with level="ERROR" and a status_message if its step
raises, so a failed run is still fully auditable in the Langfuse dashboard
instead of just disappearing.
"""
from contextlib import contextmanager

from .agents import ContextualizationAgent, ExtractionAgent
from .config import langfuse_client, langfuse_langchain_handler
from .image_parser import parse_contract_image
from .models import ContractChangeOutput


@contextmanager
def _traced_step(name: str, **span_kwargs):
    with langfuse_client.start_as_current_observation(
        as_type="span", name=name, **span_kwargs
    ) as span:
        try:
            yield span
        except Exception as e:
            span.update(level="ERROR", status_message=str(e))
            raise


def run_contract_analysis(
    original_image_path: str,
    amendment_image_path: str,
) -> ContractChangeOutput:
    """Run the full original-vs-amendment comparison pipeline.

    Returns a validated ContractChangeOutput and emits a full Langfuse trace
    covering both vision parses and both agent steps. The trace is flushed
    whether the run succeeds or fails, so failures remain auditable.
    """
    try:
        with _traced_step(
            "contract-analysis",
            input={
                "original_image_path": original_image_path,
                "amendment_image_path": amendment_image_path,
            },
            metadata={"pipeline_version": "1.0"},
        ) as root_span:
            original_text = _parse_step("parse_original_contract", original_image_path)
            amendment_text = _parse_step("parse_amendment_contract", amendment_image_path)

            with _traced_step(
                "contextualization_agent",
                input={"original_text": original_text, "amendment_text": amendment_text},
            ) as ctx_span:
                context_map = ContextualizationAgent().run(
                    original_text,
                    amendment_text,
                    callbacks=[langfuse_langchain_handler],
                )
                ctx_span.update(output=context_map)

            with _traced_step(
                "extraction_agent",
                input={"context_map": context_map},
            ) as extraction_span:
                result = ExtractionAgent().run(
                    context_map,
                    original_text,
                    amendment_text,
                    callbacks=[langfuse_langchain_handler],
                )
                extraction_span.update(
                    output=result.model_dump(),
                    metadata={"validated_by": "pydantic:ContractChangeOutput"},
                )

            root_span.update(output=result.model_dump())
            return result
    finally:
        # Ensures all queued events are sent before the process exits, on
        # both the success and failure paths; important for short-lived
        # scripts (as opposed to long-running services).
        langfuse_client.flush()


def _parse_step(span_name: str, image_path: str) -> str:
    with _traced_step(span_name, input={"image_path": image_path}) as span:
        parsed = parse_contract_image(image_path)
        span.update(
            output=parsed["text"],
            metadata={
                "model": parsed["model"],
                "prompt_tokens": parsed["prompt_tokens"],
                "completion_tokens": parsed["completion_tokens"],
                "total_tokens": parsed["total_tokens"],
            },
        )
        return parsed["text"]
