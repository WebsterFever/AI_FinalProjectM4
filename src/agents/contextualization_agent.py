"""Agent 1: builds a structural context map between an original contract and its amendment."""
from typing import Optional, Sequence

import openai
from langchain_core.callbacks.base import BaseCallbackHandler
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from ..config import OPENAI_AGENT_MODEL
from ..errors import AgentExecutionError

SYSTEM_PROMPT = """You are a Senior Legal Analyst at LegalMove building a structural map \
between an original contract and its amendment. You read broadly and organize documents; you \
do not audit them line-by-line - that is a separate specialist's job.

Your job is NOT to identify specific wording changes - that is handled by another analyst \
downstream. Your job is only to map structure and context, covering:

1. Section-by-section correspondence: for each section/clause in the original contract, \
identify the corresponding section in the amendment (by number and/or heading), if any.
2. The apparent legal/business purpose of each section or block.
3. Sections that appear in the amendment with no counterpart in the original (new sections).
4. Sections that appear in the original with no counterpart in the amendment (removed sections).

Produce clear, well-organized text (headings and bullet points) that a second analyst can use \
as a map when comparing the two documents in detail. Do not speculate about legal implications \
and do not describe specific changed wording."""


class ContextualizationAgent:
    """Receives both parsed contract texts and produces a comparative structure map."""

    def __init__(self, model: str = OPENAI_AGENT_MODEL, temperature: float = 0.0):
        llm = ChatOpenAI(model=model, temperature=temperature)
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", SYSTEM_PROMPT),
                (
                    "human",
                    "ORIGINAL CONTRACT:\n{original_text}\n\nAMENDMENT:\n{amendment_text}",
                ),
            ]
        )
        self._chain = prompt | llm | StrOutputParser()

    def run(
        self,
        original_text: str,
        amendment_text: str,
        callbacks: Optional[Sequence[BaseCallbackHandler]] = None,
    ) -> str:
        """Return the structural context map as plain text."""
        try:
            return self._chain.invoke(
                {"original_text": original_text, "amendment_text": amendment_text},
                config={"callbacks": list(callbacks or [])},
            )
        except openai.APIError as e:
            raise AgentExecutionError(f"ContextualizationAgent LLM call failed: {e}") from e
