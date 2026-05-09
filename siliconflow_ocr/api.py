from __future__ import annotations

from pathlib import Path

from .client import DEFAULT_IMAGE_PROMPT, SiliconFlowClient


def recognize_image(
    image: str | Path,
    prompt: str = DEFAULT_IMAGE_PROMPT,
    model: str | None = None,
    detail: str = "high",
    max_tokens: int = 2048,
    temperature: float = 0.0,
    api_key: str | None = None,
    base_url: str | None = None,
    timeout: int = 120,
) -> str:
    """Recognize a local image path, image URL, or data URL."""

    client = SiliconFlowClient(api_key=api_key, base_url=base_url, timeout=timeout)
    return client.recognize_image(
        image=image,
        prompt=prompt,
        model=model,
        detail=detail,
        max_tokens=max_tokens,
        temperature=temperature,
    )


def transcribe_audio(
    audio_path: str | Path,
    model: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    timeout: int = 120,
) -> str:
    """Transcribe a local audio file."""

    client = SiliconFlowClient(api_key=api_key, base_url=base_url, timeout=timeout)
    return client.transcribe_audio(audio_path=audio_path, model=model)
