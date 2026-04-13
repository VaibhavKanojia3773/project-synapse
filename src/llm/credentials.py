# src/llm/credentials.py
"""
Loads API keys from environment variables.
Set them in a .env file (see .env.example) or export them in your shell.
"""

import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv is optional; keys can come from shell env

GEMINI_API_KEY: str = os.environ.get("GEMINI_API_KEY", "")
OPENAI_API_KEY: str = os.environ.get("OPENAI_API_KEY", "")

# Provider to use by default: "gemini", "openai", or "mock"
DEFAULT_PROVIDER: str = os.environ.get("LLM_PROVIDER", "mock")
