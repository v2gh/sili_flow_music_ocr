from __future__ import annotations

import argparse
import sys

from .client import (
    DEFAULT_AUDIO_MODEL,
    DEFAULT_BASE_URL,
    DEFAULT_IMAGE_PROMPT,
    DEFAULT_VISION_MODEL,
    SiliconFlowClient,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ocr",
        description="Use SiliconFlow APIs for image recognition and audio transcription.",
    )
    parser.add_argument(
        "--api-key",
        help="SiliconFlow API key. Defaults to SILICON_API_TOKEN, then SILICONFLOW_API_KEY.",
    )
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="SiliconFlow API base URL.")
    parser.add_argument("--timeout", type=int, default=120, help="HTTP timeout in seconds.")

    subparsers = parser.add_subparsers(dest="command", required=True)

    image_parser = subparsers.add_parser("image", help="Recognize a local image or image URL.")
    image_parser.add_argument("image", help="Image path, image URL, or data URL.")
    image_parser.add_argument(
        "--prompt",
        default=DEFAULT_IMAGE_PROMPT,
        help="Prompt sent with the image.",
    )
    image_parser.add_argument("--model", default=DEFAULT_VISION_MODEL, help="Vision model name.")
    image_parser.add_argument(
        "--detail",
        choices=["low", "high", "auto"],
        default="high",
        help="Image detail level.",
    )
    image_parser.add_argument("--max-tokens", type=int, default=2048, help="Maximum output tokens.")
    image_parser.add_argument(
        "--temperature",
        type=float,
        default=0.0,
        help="Sampling temperature. Defaults to 0.0 for deterministic OCR.",
    )

    audio_parser = subparsers.add_parser("audio", help="Transcribe a local audio file.")
    audio_parser.add_argument("audio", help="Audio file path.")
    audio_parser.add_argument("--model", default=DEFAULT_AUDIO_MODEL, help="Audio model name.")

    args = parser.parse_args(argv)
    client = SiliconFlowClient(api_key=args.api_key, base_url=args.base_url, timeout=args.timeout)

    if args.command == "image":
        result = client.recognize_image(
            args.image,
            prompt=args.prompt,
            model=args.model,
            detail=args.detail,
            max_tokens=args.max_tokens,
            temperature=args.temperature,
        )
    else:
        result = client.transcribe_audio(args.audio, model=args.model)

    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
