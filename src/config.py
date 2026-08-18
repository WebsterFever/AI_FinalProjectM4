"""Shared environment configuration and client singletons.

Loaded once and imported by every other module so there is exactly one
OpenAI client and one Langfuse client per process.
"""
import os

from dotenv import load_dotenv
from langfuse import get_client
from langfuse.langchain import CallbackHandler
from openai import OpenAI

load_dotenv()

OPENAI_VISION_MODEL = os.getenv("OPENAI_VISION_MODEL", "gpt-4o")
OPENAI_AGENT_MODEL = os.getenv("OPENAI_AGENT_MODEL", "gpt-4o")

# The OpenAI SDK only raises once a call is actually made without a key,
# so construction here is safe even before .env is fully configured.
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# get_client() reads LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY / LANGFUSE_HOST
# from the environment and returns a process-wide singleton.
langfuse_client = get_client()

# Reused across both LangChain agents so their LLM calls are auto-traced
# as nested generations when invoked inside an active Langfuse span.
langfuse_langchain_handler = CallbackHandler()
