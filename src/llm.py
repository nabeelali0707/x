from __future__ import annotations

import time
from typing import List, Protocol

import requests

from src.config import get_env

GROQ_ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class LLMError(RuntimeError):
    pass


class Provider(Protocol):
    def complete(self, prompt: str, temperature: float, n: int = 1) -> List[str]: ...


class GroqProvider:
    def __init__(self, model: str):
        self.model = model
        self.api_key = get_env("GROQ_API_KEY")

    def complete(self, prompt: str, temperature: float, n: int = 1) -> List[str]:
        # Groq ignores n>1 for some models, so sample sequentially for determinism.
        return [self._one(prompt, temperature) for _ in range(n)]

    def _one(self, prompt: str, temperature: float) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
        }
        headers = {"Authorization": f"Bearer {self.api_key}"}

        for attempt in range(4):
            resp = requests.post(GROQ_ENDPOINT, json=payload, headers=headers, timeout=60)
            if resp.status_code == 200:
                return resp.json()["choices"][0]["message"]["content"].strip()
            if resp.status_code in RETRYABLE_STATUS and attempt < 3:
                time.sleep(2**attempt)
                continue
            raise LLMError(f"Groq {resp.status_code}: {resp.text[:200]}")

        raise LLMError("Groq retries exhausted")


class OllamaProvider:
    def __init__(self, model: str):
        self.model = model
        self.host = get_env("OLLAMA_HOST", required=False) or "http://localhost:11434"

    def complete(self, prompt: str, temperature: float, n: int = 1) -> List[str]:
        return [self._one(prompt, temperature) for _ in range(n)]

    def _one(self, prompt: str, temperature: float) -> str:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": temperature},
        }
        resp = requests.post(f"{self.host}/api/generate", json=payload, timeout=120)
        if resp.status_code != 200:
            raise LLMError(f"Ollama {resp.status_code}: {resp.text[:200]}")
        return resp.json()["response"].strip()


def build_provider(config: dict) -> Provider:
    llm_cfg = config["llm"]
    name = llm_cfg["provider"]
    if name == "groq":
        return GroqProvider(llm_cfg["model"])
    if name == "ollama":
        return OllamaProvider(llm_cfg["ollama_model"])
    raise LLMError(f"Unknown provider: {name}")
