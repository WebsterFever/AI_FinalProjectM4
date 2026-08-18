"""Multimodal parsing of scanned contract images into text via GPT-4o vision.

Kept free of any tracing concerns: the pipeline (src/pipeline.py) wraps each
call to parse_contract_image() in a Langfuse span, per the project spec.
"""
import base64
from pathlib import Path
from typing import Optional, TypedDict

import openai

from .config import OPENAI_VISION_MODEL, openai_client
from .errors import ImageParsingError

SUPPORTED_EXTENSIONS = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}

VISION_PROMPT = """You are a meticulous legal document transcription engine.
Extract the FULL text of this scanned contract page as faithfully as possible.

Rules:
- Preserve section/clause numbering and headings exactly as they appear.
- Preserve paragraph and list structure using line breaks.
- Transcribe every clause; do not summarize, paraphrase, or skip content.
- Do not add commentary, explanations, or markdown formatting.
- If a word or number is illegible, write [ILLEGIBLE] instead of guessing.

Return only the transcribed contract text."""


class ParsedImage(TypedDict):
    text: str
    model: str
    prompt_tokens: Optional[int]
    completion_tokens: Optional[int]
    total_tokens: Optional[int]


def validate_image(image_path: str) -> Path:
    """Validate that image_path exists, is a file, and is a supported format.

    Returns the resolved Path on success; raises FileNotFoundError or
    ValueError otherwise.
    """
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")
    if not path.is_file():
        raise ValueError(f"Not a file: {image_path}")
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ValueError(
            f"Unsupported image format '{path.suffix}' for {image_path}. "
            f"Supported formats: {supported}"
        )
    if path.stat().st_size == 0:
        raise ValueError(f"Image file is empty: {image_path}")
    return path


def encode_image_to_base64(image_path: str) -> tuple[str, str]:
    """Validate, read and base64-encode an image. Returns (base64_data, mime_type)."""
    path = validate_image(image_path)
    mime = SUPPORTED_EXTENSIONS[path.suffix.lower()]
    data = base64.b64encode(path.read_bytes()).decode("utf-8")
    return data, mime


def parse_contract_image(image_path: str) -> ParsedImage:
    """Transcribe a scanned contract image to text using GPT-4o vision.

    Returns the transcribed text plus model/usage metadata so callers can
    attach it to their own tracing spans.
    """
    b64_data, mime = encode_image_to_base64(image_path)

    # The OpenAI client already retries transient failures (timeouts, 429s,
    # connection errors) with backoff before raising; anything that reaches
    # this except block is a final, non-retryable failure.
    try:
        response = openai_client.chat.completions.create(
            model=OPENAI_VISION_MODEL,
            temperature=0,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": VISION_PROMPT},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime};base64,{b64_data}"},
                        },
                    ],
                }
            ],
        )
    except openai.APIError as e:
        raise ImageParsingError(
            f"GPT-4o vision call failed while parsing '{image_path}' "
            f"(model={OPENAI_VISION_MODEL}): {e}"
        ) from e

    usage = response.usage
    return {
        "text": response.choices[0].message.content or "",
        "model": response.model,
        "prompt_tokens": usage.prompt_tokens if usage else None,
        "completion_tokens": usage.completion_tokens if usage else None,
        "total_tokens": usage.total_tokens if usage else None,
    }
