"""Ensures src.config can import cleanly without real credentials."""
import os

os.environ.setdefault("OPENAI_API_KEY", "sk-test-dummy")
os.environ.setdefault("LANGFUSE_PUBLIC_KEY", "pk-lf-test-dummy")
os.environ.setdefault("LANGFUSE_SECRET_KEY", "sk-lf-test-dummy")
os.environ.setdefault("LANGFUSE_HOST", "http://localhost:3000")
