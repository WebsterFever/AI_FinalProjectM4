"""Application-level errors surfaced to callers with a clear, actionable message.

Every raise site chains the original exception (`raise ... from e`) so the root
cause is still visible in tracebacks and in the Langfuse span's status_message.
"""


class ContractPipelineError(Exception):
    """Base class for all errors raised by the contract analysis pipeline."""


class ImageParsingError(ContractPipelineError):
    """Raised when the GPT-4o vision call to transcribe a contract image fails."""


class AgentExecutionError(ContractPipelineError):
    """Raised when a LangChain agent's underlying LLM call fails."""


class ContractValidationError(ContractPipelineError):
    """Raised when an agent's output does not satisfy the ContractChangeOutput schema."""
