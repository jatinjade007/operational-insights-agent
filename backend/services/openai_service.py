import logging
from typing import List, Dict, Any, Optional

from openai import AsyncOpenAI

from config import settings
from exceptions import LLMError

logger = logging.getLogger(__name__)


class OpenAIService:
    """Async wrapper around OpenAI API with error handling."""

    def __init__(self):
        self._client = AsyncOpenAI(api_key=settings.openai_api_key)

    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 1024,
        response_format: Optional[Dict[str, str]] = None,
    ) -> str:
        """Send a chat completion request and return the response text."""
        model = model or settings.openai_model

        try:
            kwargs: Dict[str, Any] = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            if response_format:
                kwargs["response_format"] = response_format

            response = await self._client.chat.completions.create(**kwargs)
            content = response.choices[0].message.content

            logger.debug(
                f"OpenAI call completed: model={model}, tokens={response.usage.total_tokens}"
            )
            return content or ""

        except Exception as e:
            logger.error(f"OpenAI API error: {str(e)}")
            raise LLMError(f"Failed to get LLM response: {str(e)}")

    async def classify(self, prompt: str) -> str:
        """Use the cheaper classifier model for routing decisions."""
        return await self.chat(
            messages=[{"role": "user", "content": prompt}],
            model=settings.openai_classifier_model,
            temperature=0.1,
            max_tokens=256,
            response_format={"type": "json_object"},
        )


openai_service = OpenAIService()
