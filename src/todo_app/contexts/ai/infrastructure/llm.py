"""LlmClient adapters — the ONLY module aware the LLM is AWS Bedrock."""

import asyncio
import json
from typing import TYPE_CHECKING

from todo_app.contexts.ai.domain.ports import LlmClient, LlmCompletion

if TYPE_CHECKING:
    from todo_app.contexts.ai.domain.entities import ModelIdentifier, PromptText


class BedrockLlmClient(LlmClient):
    def __init__(self, *, region: str, max_tokens: int = 512, client=None) -> None:
        self._region = region
        self._max_tokens = max_tokens
        self._client = client

    def _get_client(self):
        if self._client is None:  # pragma: no cover - exercised only with real AWS
            import boto3

            self._client = boto3.client("bedrock-runtime", region_name=self._region)
        return self._client

    async def complete(self, prompt: PromptText, model: ModelIdentifier) -> LlmCompletion:
        body = json.dumps(
            {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": self._max_tokens,
                "messages": [{"role": "user", "content": str(prompt)}],
            }
        )
        response = await asyncio.to_thread(
            self._get_client().invoke_model,
            modelId=str(model),
            body=body,
            contentType="application/json",
            accept="application/json",
        )
        payload = json.loads(response["body"].read())
        text = "".join(block.get("text", "") for block in payload.get("content", []))
        return LlmCompletion(text=text.strip(), model=str(model))


class StubLlmClient(LlmClient):
    """Deterministic local stand-in for DEBUG runs without Bedrock credentials."""

    async def complete(self, prompt: PromptText, model: ModelIdentifier) -> LlmCompletion:
        preview = str(prompt).splitlines()[0][:80]
        text = f"[stub:{model}] Based on '{preview}', focus on the highest-priority pending task."
        return LlmCompletion(text=text, model=str(model))
