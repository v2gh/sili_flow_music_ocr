import base64
import json
from io import BytesIO
from pathlib import Path

from PIL import Image

from siliconflow_ocr.client import _encode_multipart, _extract_chat_content, SiliconFlowClient
from siliconflow_ocr import recognize_image, transcribe_audio


def test_extract_chat_content():
    data = {"choices": [{"message": {"content": "识别结果"}}]}

    assert _extract_chat_content(data) == "识别结果"


def test_local_image_becomes_data_url(tmp_path: Path):
    image = tmp_path / "image.png"
    image.write_bytes(b"fake image")

    data_url = SiliconFlowClient._image_to_url(image)

    assert data_url == f"data:image/png;base64,{base64.b64encode(b'fake image').decode('ascii')}"


def test_http_image_url_is_kept():
    url = "https://example.com/image.jpg"

    assert SiliconFlowClient._image_to_url(url) == url


def test_thin_local_image_is_preprocessed_for_ocr(tmp_path: Path):
    image = tmp_path / "thin.png"
    source = Image.new("RGBA", (1050, 42), (255, 255, 255, 0))
    source.save(image)

    data_url = SiliconFlowClient._image_to_url(image)
    header, encoded = data_url.split(",", 1)
    processed = Image.open(BytesIO(base64.b64decode(encoded)))

    assert header == "data:image/jpeg;base64"
    assert processed.height >= 256


def test_encode_multipart_contains_model_and_file(tmp_path: Path):
    audio = tmp_path / "voice.wav"
    audio.write_bytes(b"audio bytes")

    body = _encode_multipart(
        {"model": "FunAudioLLM/SenseVoiceSmall"},
        {"file": audio},
        "boundary",
    )

    assert b'name="model"' in body
    assert b"FunAudioLLM/SenseVoiceSmall" in body
    assert b'name="file"; filename="voice.wav"' in body
    assert b"audio bytes" in body


def test_payload_shape_for_image_request(monkeypatch):
    captured = {}
    client = SiliconFlowClient(api_key="test-key")

    def fake_post_json(path, payload):
        captured["path"] = path
        captured["payload"] = payload
        return {"choices": [{"message": {"content": "ok"}}]}

    monkeypatch.setattr(client, "_post_json", fake_post_json)

    assert client.recognize_image("https://example.com/a.jpg", prompt="看图") == "ok"

    assert captured["path"] == "/chat/completions"
    assert captured["payload"]["temperature"] == 0.0
    assert json.dumps(captured["payload"], ensure_ascii=False)


def test_function_api_uses_client(monkeypatch):
    class FakeClient:
        def __init__(self, api_key=None, base_url=None, timeout=120):
            self.api_key = api_key
            self.base_url = base_url
            self.timeout = timeout

        def recognize_image(self, image, prompt, model, detail, max_tokens, temperature):
            return f"image:{image}:{prompt}:{model}:{detail}:{max_tokens}:{temperature}"

        def transcribe_audio(self, audio_path, model):
            return f"audio:{audio_path}:{model}"

    monkeypatch.setattr("siliconflow_ocr.api.SiliconFlowClient", FakeClient)

    assert recognize_image("x.png", prompt="p", model="m", detail="low", max_tokens=12) == "image:x.png:p:m:low:12:0.0"
    assert transcribe_audio("x.wav", model="a") == "audio:x.wav:a"
