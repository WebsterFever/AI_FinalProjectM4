"""Pydantic schema for the final, validated pipeline output."""
from typing import List

from pydantic import BaseModel, Field


class ContractChangeOutput(BaseModel):
    """Structured description of the changes a contract amendment introduces."""

    sections_changed: List[str] = Field(
        ...,
        description=(
            "Identifiers of the sections/clauses modified by the amendment, "
            "e.g. 'Section 4.2 - Termination'."
        ),
    )
    topics_touched: List[str] = Field(
        ...,
        description=(
            "Legal/commercial categories affected by the amendment, "
            "e.g. 'Payment Terms', 'Liability', 'Confidentiality'."
        ),
    )
    summary_of_the_change: str = Field(
        ...,
        description=(
            "Detailed, precise prose summary of every addition, deletion and "
            "modification introduced by the amendment."
        ),
    )
