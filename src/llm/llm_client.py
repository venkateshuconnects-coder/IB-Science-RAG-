import os

import requests


class LLMClient:
    def __init__(self):
        self.base_url = os.getenv("LLM_API_BASE_URL", "").rstrip("/")
        if self.base_url == "https://openai.com":
            self.base_url = "https://api.openai.com/v1"
        self.api_key = os.getenv("LLM_API_KEY", "")
        self.model = os.getenv("LLM_MODEL", "")
        try:
            self.timeout_seconds = int(os.getenv("LLM_TIMEOUT_SECONDS", "180"))
        except ValueError as error:
            raise ValueError("LLM_TIMEOUT_SECONDS must be an integer") from error
        if not 1 <= self.timeout_seconds <= 600:
            raise ValueError("LLM_TIMEOUT_SECONDS must be between 1 and 600")

    def available(self) -> bool:
        return bool(self.base_url and self.model)

    def generate(self, prompt: str) -> str:
        if not self.available():
            return self.extractive_answer(prompt)

        url = (
            self.base_url
            if self.base_url.endswith("/chat/completions")
            else f"{self.base_url}/chat/completions"
        )
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        try:
            response = requests.post(
                url,
                headers=headers,
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": "Use only the supplied IB Biology source context."},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.1,
                },
                timeout=(10, self.timeout_seconds),
            )
        except requests.Timeout as error:
            raise TimeoutError(
                f"The LLM did not respond within {self.timeout_seconds} seconds. "
                "Increase LLM_TIMEOUT_SECONDS or try again."
            ) from error
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()

    @staticmethod
    def extractive_answer(prompt: str) -> str:
        sources_start = prompt.find("SOURCES:\n")
        context = prompt[sources_start + len("SOURCES:\n"):] if sources_start >= 0 else ""
        if not context:
            return "No relevant source text was found."
        blocks = [block.strip() for block in context.split("\n\n") if block.strip()]
        return (
            "LLM generation is not configured. Here are the strongest retrieved source passages:\n\n"
            + "\n\n".join(blocks[:4])
        )