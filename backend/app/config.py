import os

MOCK_LLM = os.getenv("MOCK_LLM", "1") == "1"
UPSTREAM_BASE = os.getenv("UPSTREAM_BASE", "https://api.openai.com/v1")
UPSTREAM_KEY = os.getenv("UPSTREAM_KEY", "")
UPSTREAM_MODEL = os.getenv("UPSTREAM_MODEL", "gpt-4o-mini")
RATE_INPUT = float(os.getenv("RATE_INPUT", "0.15"))  # $/M input tokens
RATE_OUTPUT = float(os.getenv("RATE_OUTPUT", "0.6"))  # $/M output tokens
