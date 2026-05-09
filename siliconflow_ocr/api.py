from __future__ import annotations

from pathlib import Path

from .client import SiliconFlowClient


def recognize_image(
    image: str | Path,
    prompt: str = "请识别图片中的内容，重点提取文字、乐谱信息和可见结构。",
    model: str | None = None,
    detail: str = "high",
    max_tokens: int = 2048,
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
