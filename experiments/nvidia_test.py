"""Scratch test of the NVIDIA NIM OpenAI-compatible endpoint.

Reads the API key from the environment / ``.env`` file rather than
hardcoding it.  Run from the project root::

    .venv/bin/python experiments/nvidia_test.py
"""

import os
import sys
from pathlib import Path

# Ensure project root is importable
_project_root = str(Path(__file__).resolve().parent.parent)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from backend.config import get_settings  # noqa: E402

from openai import OpenAI  # noqa: E402

settings = get_settings()
api_key = os.getenv("NVIDIA_API_KEY") or settings.nvidia_api_key

client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=api_key,
)

completion = client.chat.completions.create(
    model="nvidia/nemotron-3-ultra-550b-a55b",
    messages=[{"role": "user", "content": "Hello, how are you?"}],
    temperature=1,
    top_p=0.95,
    max_tokens=8192,
    stream=False,
)

print(completion.choices[0].message.content)
