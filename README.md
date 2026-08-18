# LegalMove — Contract Amendment Comparison Agent

Autonomous multi-agent system that compares a scanned original contract against its scanned
amendment and returns a validated, machine-readable report of what changed. Built to replace
the manual redlining process the Compliance team currently runs by hand.

## Problem

Compliance spends 40+ hours a week visually diffing original contracts against amendments to
work out what changed and route the result for review. This project automates that: two
scanned images in, one validated JSON report out, with full observability of every step.

## Architecture

```
                         ┌───────────────────────┐
   original.png  ──────▶ │  image_parser.py       │──┐
                         │  (GPT-4o vision)        │  │
                         └───────────────────────┘  │
                                                      ▼
                                          original_text, amendment_text
                                                      │
                         ┌───────────────────────┐  │
   amendment.png ──────▶ │  image_parser.py       │──┘
                         │  (GPT-4o vision)        │
                         └───────────────────────┘
                                                      │
                                                      ▼
                         ┌───────────────────────────────────┐
                         │  ContextualizationAgent (Agent 1)   │
                         │  maps sections original <-> amend.  │
                         └───────────────────────────────────┘
                                                      │ context_map
                                                      ▼
                         ┌───────────────────────────────────┐
                         │  ExtractionAgent (Agent 2)          │
                         │  identifies additions/deletions/    │
                         │  modifications, returns structured  │
                         │  output (OpenAI structured outputs) │
                         └───────────────────────────────────┘
                                                      │
                                                      ▼
                         ┌───────────────────────────────────┐
                         │  ContractChangeOutput (Pydantic)    │
                         │  sections_changed, topics_touched,  │
                         │  summary_of_the_change              │
                         └───────────────────────────────────┘
```

Every step above is wrapped in a Langfuse span, nested under one root trace:

```
contract-analysis                          (root span)
├── parse_original_contract                (span: image → text, GPT-4o vision)
├── parse_amendment_contract               (span: image → text, GPT-4o vision)
├── contextualization_agent                (span; nested LLM generation via LangChain callback)
└── extraction_agent                       (span; nested LLM generation via LangChain callback)
```

## Project structure

```
src/
  main.py                          # CLI entry point
  config.py                        # env vars, OpenAI client, Langfuse client/handler
  models.py                        # ContractChangeOutput (Pydantic)
  image_parser.py                  # validation, base64 encoding, GPT-4o vision call
  pipeline.py                      # orchestration + Langfuse tracing
  agents/
    contextualization_agent.py     # Agent 1: structural context map
    extraction_agent.py            # Agent 2: change extraction (structured output)
data/
  generate_test_contracts.py       # builds the synthetic fixtures below
  test_contracts/                  # 2 pairs (4 images) of sample "scanned" contracts
tests/                             # unit + smoke tests, network calls mocked
requirements.txt, .env.example
```

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # fill in OPENAI_API_KEY and (optionally) Langfuse keys
```

Langfuse keys are optional for local runs — without them the pipeline still runs (the SDK
catches and logs delivery errors instead of raising), it just won't ship traces anywhere.

## Usage

Run as a module from the project root so the package-relative imports resolve:

```bash
python -m src.main data/test_contracts/pair_a_software_license_original.png data/test_contracts/pair_a_software_license_amendment.png

# write the report to a file instead of stdout
python -m src.main original.png amendment.png -o report.json
```

Output:

```json
{
  "sections_changed": ["Section 3 - Fees", "Section 5 - Termination", "Section 6 - Data Processing"],
  "topics_touched": ["Payment Terms", "Termination", "Data Privacy"],
  "summary_of_the_change": "..."
}
```

## Testing

```bash
pip install pytest
pytest
```

All tests mock the OpenAI and Langfuse network boundaries (`monkeypatch` on the client objects),
so the suite runs without real API keys and without network access.

## Design decisions

- **Vision parsing is a plain function, not an agent.** `parse_contract_image()` has no tracing
  logic of its own; `pipeline.py` wraps each call in a Langfuse span. This keeps the OpenAI
  vision call trivially unit-testable and matches the spec's instruction to instrument tracing
  "within the main pipeline."
- **Two agents, two files.** `ContextualizationAgent` and `ExtractionAgent` are separate,
  single-responsibility LangChain chains rather than one combined agent, so each has its own
  system prompt and can be iterated on independently.
- **Structured outputs over manual JSON parsing.** `ExtractionAgent` uses
  `ChatOpenAI.with_structured_output(ContractChangeOutput)`, which drives OpenAI's native
  `response_format` support — the model is constrained to emit the schema directly, instead of
  the app parsing free-text JSON out of a completion. `ContractChangeOutput.model_validate()` is
  still called as a defensive fallback.
- **LangChain's Langfuse `CallbackHandler`, not manual generation spans.** Passed via
  `config={"callbacks": [...]}` on each agent's `.invoke()`, it automatically nests the real
  LLM call (prompt, completion, token usage, cost, latency) under the currently active span —
  richer and less error-prone than hand-building a `generation` observation per agent.
- **Image validation is explicit and separate from encoding.** `image_parser.validate_image()`
  checks existence, file type, supported extension (jpg/jpeg/png) and non-empty content before
  any base64 encoding or API call happens, so bad input fails fast with a clear error.
- **Synthetic test fixtures.** No real client contracts are available for this repo, so
  `data/generate_test_contracts.py` renders two original/amendment pairs as PNGs (see
  `data/test_contracts/README.md`) — enough to exercise the full pipeline end-to-end with the
  real GPT-4o vision + agent calls when `OPENAI_API_KEY` is set.
- **Typed exceptions instead of raw SDK tracebacks.** `src/errors.py` defines
  `ImageParsingError`, `AgentExecutionError` and `ContractValidationError`. Every OpenAI call
  (vision parse, both agents) catches `openai.APIError` and re-raises as one of these with a
  clear, contextual message (`raise ... from e` preserves the original cause); every
  `ExtractionAgent` output that fails `ContractChangeOutput` validation raises
  `ContractValidationError` instead of propagating a raw `pydantic.ValidationError`. `src/main.py`
  catches this hierarchy at the top level and exits cleanly with `Error: <message>` instead of a
  Python traceback. The OpenAI SDK itself also retries transient failures (timeouts, 429s,
  connection errors) with backoff before any of this code runs.
- **Failures are still traced.** `pipeline.py`'s `_traced_step()` context manager marks the
  active Langfuse span `level="ERROR"` with a `status_message` and re-raises whenever a step
  fails, and the whole pipeline runs inside `try/finally: langfuse_client.flush()` — so a failed
  run is just as auditable in the dashboard as a successful one, not silently dropped.
