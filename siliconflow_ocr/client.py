from __future__ import annotations

import base64
import json
import mimetypes
import os
import uuid
from io import BytesIO
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from PIL import Image, ImageOps


DEFAULT_BASE_URL = "https://api.siliconflow.cn/v1"
DEFAULT_VISION_MODEL = "deepseek-ai/DeepSeek-OCR"
DEFAULT_AUDIO_MODEL = "FunAudioLLM/SenseVoiceSmall"
DEFAULT_IMAGE_PROMPT = "<image>\nFree OCR."
MIN_OCR_IMAGE_HEIGHT = 256
TARGET_THIN_IMAGE_HEIGHT = 192
MAX_PREPROCESSED_IMAGE_WIDTH = 4096


class SiliconFlowError(RuntimeError):
    """Raised when SiliconFlow returns an error or the request cannot be sent."""


class SiliconFlowClient:
    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: int = 120,
    ) -> None:
        self.api_key = api_key or os.getenv("SILICON_API_TOKEN") or os.getenv("SILICONFLOW_API_KEY")
        if not self.api_key:
            raise SiliconFlowError("Missing SILICON_API_TOKEN or SILICONFLOW_API_KEY.")

        self.base_url = (base_url or os.getenv("SILICONFLOW_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout

    def recognize_image(
        self,
        image: str | Path,
        prompt: str = DEFAULT_IMAGE_PROMPT,
        model: str | None = None,
        detail: str = "high",
        max_tokens: int = 2048,
        temperature: float = 0.0,
    ) -> str:
        """Recognize an image from a local path or URL using SiliconFlow VLM chat completions."""

        image_url = self._image_to_url(image)
        payload = {
            "model": model or os.getenv("SILICONFLOW_VISION_MODEL") or DEFAULT_VISION_MODEL,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": image_url, "detail": detail}},
                        {"type": "text", "text": prompt},
                    ],
                }
            ],
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        data = self._post_json("/chat/completions", payload)
        return _extract_chat_content(data)

    def transcribe_audio(
        self,
        audio_path: str | Path,
        model: str | None = None,
    ) -> str:
        """Transcribe a local audio file using SiliconFlow audio transcriptions."""

        path = Path(audio_path)
        if not path.is_file():
            raise SiliconFlowError(f"Audio file does not exist: {path}")

        fields = {"model": model or os.getenv("SILICONFLOW_AUDIO_MODEL") or DEFAULT_AUDIO_MODEL}
        files = {"file": path}
        data = self._post_multipart("/audio/transcriptions", fields=fields, files=files)
        text = data.get("text")
        if not isinstance(text, str):
            raise SiliconFlowError(f"Unexpected transcription response: {data}")
        return text

    def _post_json(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = Request(
            f"{self.base_url}{path}",
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )
        return self._send(request)

    def _post_multipart(
        self,
        path: str,
        fields: dict[str, str],
        files: dict[str, Path],
    ) -> dict[str, Any]:
        boundary = f"----siliconflow-{uuid.uuid4().hex}"
        body = _encode_multipart(fields, files, boundary)
        request = Request(
            f"{self.base_url}{path}",
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "Accept": "application/json",
            },
        )
        return self._send(request)

    def _send(self, request: Request) -> dict[str, Any]:
        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw = response.read().decode("utf-8")
        except HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            raise SiliconFlowError(f"SiliconFlow HTTP {exc.code}: {raw}") from exc
        except URLError as exc:
            raise SiliconFlowError(f"Failed to connect to SiliconFlow: {exc.reason}") from exc

        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise SiliconFlowError(f"SiliconFlow returned non-JSON response: {raw}") from exc
        if not isinstance(data, dict):
            raise SiliconFlowError(f"Unexpected SiliconFlow response: {data}")
        return data

    @staticmethod
    def _image_to_url(image: str | Path) -> str:
        image_value = str(image)
        if image_value.startswith(("http://", "https://", "data:")):
            return image_value

        path = Path(image)
        if not path.is_file():
            raise SiliconFlowError(f"Image file does not exist: {path}")

        mime_type, _ = mimetypes.guess_type(path.name)
        if not mime_type or not mime_type.startswith("image/"):
            mime_type = "image/jpeg"
        image_bytes = path.read_bytes()
        image_bytes, mime_type = _preprocess_image_for_ocr(image_bytes, mime_type)
        encoded = base64.b64encode(image_bytes).decode("ascii")
        return f"data:{mime_type};base64,{encoded}"


def _extract_chat_content(data: dict[str, Any]) -> str:
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise SiliconFlowError(f"Unexpected chat response: {data}") from exc
    if not isinstance(content, str):
        raise SiliconFlowError(f"Unexpected chat content: {content}")
    return content


def _preprocess_image_for_ocr(image_bytes: bytes, mime_type: str) -> tuple[bytes, str]:
    try:
        image = Image.open(BytesIO(image_bytes))
        image.load()
    except Exception:
        return image_bytes, mime_type

    width, height = image.size
    has_alpha = image.mode in {"RGBA", "LA"} or (image.mode == "P" and "transparency" in image.info)
    is_thin = height < MIN_OCR_IMAGE_HEIGHT or (height > 0 and width / height > 8)
    if not has_alpha and not is_thin:
        return image_bytes, mime_type

    image = ImageOps.exif_transpose(image)
    if has_alpha:
        background = Image.new("RGBA", image.size, "white")
        background.alpha_composite(image.convert("RGBA"))
        image = background.convert("RGB")
    else:
        image = image.convert("RGB")

    width, height = image.size
    if is_thin and height > 0:
        scale = min(TARGET_THIN_IMAGE_HEIGHT / height, MAX_PREPROCESSED_IMAGE_WIDTH / width)
        if scale > 1:
            image = image.resize((max(1, int(width * scale)), max(1, int(height * scale))), Image.Resampling.LANCZOS)

        pad_x = 32
        pad_y = max(24, (MIN_OCR_IMAGE_HEIGHT - image.height + 1) // 2)
        image = ImageOps.expand(image, border=(pad_x, pad_y, pad_x, pad_y), fill="white")

    output = BytesIO()
    image.save(output, format="JPEG", quality=92, optimize=True)
    return output.getvalue(), "image/jpeg"


def _encode_multipart(fields: dict[str, str], files: dict[str, Path], boundary: str) -> bytes:
    chunks: list[bytes] = []
    for name, value in fields.items():
        chunks.extend(
            [
                f"--{boundary}\r\n".encode("utf-8"),
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8"),
                value.encode("utf-8"),
                b"\r\n",
            ]
        )

    for name, path in files.items():
        mime_type, _ = mimetypes.guess_type(path.name)
        mime_type = mime_type or "application/octet-stream"
        chunks.extend(
            [
                f"--{boundary}\r\n".encode("utf-8"),
                (
                    f'Content-Disposition: form-data; name="{name}"; '
                    f'filename="{path.name}"\r\n'
                ).encode("utf-8"),
                f"Content-Type: {mime_type}\r\n\r\n".encode("utf-8"),
                path.read_bytes(),
                b"\r\n",
            ]
        )

    chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(chunks)
