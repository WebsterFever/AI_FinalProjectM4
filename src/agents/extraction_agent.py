"""Agent 2: extracts the concrete changes and returns a Pydantic-validated result."""
from typing import Optional, Sequence

import openai
from langchain_core.callbacks.base import BaseCallbackHandler
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from pydantic import ValidationError

from ..config import OPENAI_AGENT_MODEL
from ..errors import AgentExecutionError, ContractValidationError
from ..models import ContractChangeOutput

SYSTEM_PROMPT = """You are a meticulous Compliance Auditor at LegalMove specializing in \
redline / change extraction between a contract and its amendment. Where the analyst who built \
your context map thinks in terms of structure, you think in terms of risk: every clause you \
flag must be defensible in an audit trail.

You receive: (1) a structural context map produced by the analyst, (2) the full original \
contract text, and (3) the full amendment text.

Using the context map to know which sections correspond to each other, identify every legal \
change introduced by the amendment, distinguishing between additions, deletions and \
modifications. Be exhaustive and precise - do not invent changes that are not supported by the \
text, and do not omit any change you can find.

Return your findings matching the required schema exactly:
- sections_changed: identifiers of every section/clause that was added, removed or modified.
- topics_touched: the distinct legal/commercial categories affected (e.g. "Payment Terms", \
"Liability", "Termination", "Confidentiality", "Governing Law").
- summary_of_the_change: a precise, detailed prose summary describing every addition, deletion \
and modification found, referencing section numbers."""


class ExtractionAgent:
    """Receives the context map plus both texts and returns the validated set of changes."""

    def __init__(self, model: str = OPENAI_AGENT_MODEL, temperature: float = 0.0):
        llm = ChatOpenAI(model=model, temperature=temperature)
        # Uses OpenAI structured outputs (response_format) under the hood and
        # returns a ContractChangeOutput instance directly.
        structured_llm = llm.with_structured_output(ContractChangeOutput)
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", SYSTEM_PROMPT),
                (
                    "human",
                    "CONTEXT MAP:\n{context_map}\n\n"
                    "ORIGINAL CONTRACT:\n{original_text}\n\n"
                    "AMENDMENT:\n{amendment_text}",
                ),
            ]
        )
        self._chain = prompt | structured_llm

    def run(
        self,
        context_map: str,
        original_text: str,
        amendment_text: str,
        callbacks: Optional[Sequence[BaseCallbackHandler]] = None,
    ) -> ContractChangeOutput:
        """Return a schema-validated ContractChangeOutput."""
        try:
            result = self._chain.invoke(
                {
                    "context_map": context_map,
                    "original_text": original_text,
                    "amendment_text": amendment_text,
                },
                config={"callbacks": list(callbacks or [])},
            )
        except openai.APIError as e:
            raise AgentExecutionError(f"ExtractionAgent LLM call failed: {e}") from e

        # Belt-and-suspenders: explicitly re-validate even though
        # with_structured_output should already return the Pydantic model.
        if isinstance(result, ContractChangeOutput):
            return result
        try:
            return ContractChangeOutput.model_validate(result)
        except ValidationError as e:
            raise ContractValidationError(
                "ExtractionAgent output does not match the ContractChangeOutput schema "
                f"(sections_changed, topics_touched, summary_of_the_change): {e}"
            ) from e
