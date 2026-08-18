import pytest
from pydantic import ValidationError

from src.models import ContractChangeOutput


def test_valid_payload_validates():
    result = ContractChangeOutput.model_validate(
        {
            "sections_changed": ["Section 4.2 - Termination"],
            "topics_touched": ["Termination", "Liability"],
            "summary_of_the_change": "The notice period was extended from 30 to 60 days.",
        }
    )
    assert result.sections_changed == ["Section 4.2 - Termination"]
    assert result.summary_of_the_change.startswith("The notice period")


def test_missing_required_field_raises():
    with pytest.raises(ValidationError):
        ContractChangeOutput.model_validate(
            {
                "sections_changed": ["Section 4.2"],
                "topics_touched": ["Termination"],
                # summary_of_the_change missing
            }
        )


def test_wrong_type_raises():
    with pytest.raises(ValidationError):
        ContractChangeOutput.model_validate(
            {
                "sections_changed": "Section 4.2",  # should be a list
                "topics_touched": ["Termination"],
                "summary_of_the_change": "changed",
            }
        )
