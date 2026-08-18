import base64
from types import SimpleNamespace

import pytest

from src import image_parser


def _fake_response(text: str):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
        model="gpt-4o-2024-08-06",
        usage=SimpleNamespace(prompt_tokens=120, completion_tokens=340, total_tokens=460),
    )


def test_encode_image_to_base64_roundtrip(tmp_path):
    img_path = tmp_path / "contract.png"
    raw_bytes = b"\x89PNGfakebytes"
    img_path.write_bytes(raw_bytes)

    data, mime = image_parser.encode_image_to_base64(str(img_path))

    assert mime == "image/png"
    assert base64.b64decode(data) == raw_bytes


def test_validate_image_missing_file():
    with pytest.raises(FileNotFoundError):
        image_parser.validate_image("does/not/exist.png")


def test_validate_image_rejects_unsupported_format(tmp_path):
    bad_path = tmp_path / "contract.pdf"
    bad_path.write_bytes(b"%PDF-fake")

    with pytest.raises(ValueError, match="Unsupported image format"):
        image_parser.validate_image(str(bad_path))


def test_validate_image_rejects_empty_file(tmp_path):
    empty_path = tmp_path / "contract.png"
    empty_path.write_bytes(b"")

    with pytest.raises(ValueError, match="empty"):
        image_parser.validate_image(str(empty_path))


def test_parse_contract_image_calls_vision_model_and_returns_usage(tmp_path, monkeypatch):
    img_path = tmp_path / "contract.jpg"
    img_path.write_bytes(b"fake-jpeg-bytes")

    captured = {}

    def fake_create(**kwargs):
        captured.update(kwargs)
        return _fake_response("SECTION 1. PARTIES\nThis agreement is made between...")

    monkeypatch.setattr(image_parser.openai_client.chat.completions, "create", fake_create)

    result = image_parser.parse_contract_image(str(img_path))

    assert result["text"].startswith("SECTION 1. PARTIES")
    assert result["model"] == "gpt-4o-2024-08-06"
    assert result["prompt_tokens"] == 120
    assert result["completion_tokens"] == 340
    assert result["total_tokens"] == 460

    # sanity-check the multimodal payload shape sent to the API
    assert captured["model"] == image_parser.OPENAI_VISION_MODEL
    content = captured["messages"][0]["content"]
    assert content[0]["type"] == "text"
    assert content[1]["type"] == "image_url"
    assert content[1]["image_url"]["url"].startswith("data:image/jpeg;base64,")
