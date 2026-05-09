# SiliconFlow 图像识别与音频识别接入

这个项目提供一个轻量 Python 客户端和 CLI，用硅基流动 API 完成：

- 图像识别/OCR/图片理解：调用 `/v1/chat/completions`，按 VLM 的 `image_url` 消息格式传图。
- 音频识别/语音转文本：调用 `/v1/audio/transcriptions`，上传 multipart 音频文件。

## 配置

Linux/macOS:

```bash
cp .env.example .env
export SILICON_API_TOKEN=你的硅基流动 API Key
export SILICONFLOW_BASE_URL=https://api.siliconflow.cn/v1
```

Windows PowerShell:

```powershell
$env:SILICON_API_TOKEN="你的硅基流动 API Key"
$env:SILICONFLOW_BASE_URL="https://api.siliconflow.cn/v1"
```

Windows 永久写入用户环境变量：

```powershell
setx SILICON_API_TOKEN "你的硅基流动 API Key"
setx SILICONFLOW_BASE_URL "https://api.siliconflow.cn/v1"
```

默认模型：

- 图像：`deepseek-ai/DeepSeek-OCR`
- 音频：`FunAudioLLM/SenseVoiceSmall`

如果你的账号区域是国际站，可以把 `SILICONFLOW_BASE_URL` 改为 `https://api.siliconflow.com/v1`。

## 命令行使用

无需安装也可以直接运行：

```bash
python3 -m siliconflow_ocr.cli image ./screenshot.jpg
python3 -m siliconflow_ocr.cli audio ./sample.wav
```

如果当前机器设置的代理无法访问硅基流动，可以临时绕过代理：

```bash
env -u http_proxy -u https_proxy -u HTTP_PROXY -u HTTPS_PROXY \
  python3 -m siliconflow_ocr.cli image ./screenshot.jpg
```

也可以安装成本地命令：

Linux/macOS:

```bash
python3 -m pip install -e .
ocr image ./screenshot.jpg
ocr audio ./sample.wav
```

Windows PowerShell:

```powershell
python -m pip install -e .
ocr image .\screenshot.jpg
ocr audio .\sample.wav
```

## 代码调用

函数式 API，适合其他 Python 项目直接调用：

```python
from siliconflow_ocr import recognize_image, transcribe_audio

image_text = recognize_image(
    "./screenshot.jpg",
)
print(image_text)

transcript = transcribe_audio("./sample.wav")
print(transcript)
```

客户端 API，适合复用连接配置：

```python
from siliconflow_ocr import SiliconFlowClient

client = SiliconFlowClient()

image_text = client.recognize_image(
    "./screenshot.jpg",
)
print(image_text)

transcript = client.transcribe_audio("./sample.wav")
print(transcript)
```

`SiliconFlowClient()` 默认读取：

- `SILICON_API_TOKEN`
- 兼容旧变量：`SILICONFLOW_API_KEY`
- `SILICONFLOW_BASE_URL`
- `SILICONFLOW_VISION_MODEL`
- `SILICONFLOW_AUDIO_MODEL`

## 测试脚本

`scripts/*.sh` 是 Linux/macOS shell 脚本。Windows 下建议直接使用 `ocr`、`ocr-gui` 或 Python API；如果一定要运行 shell 脚本，需要 Git Bash、WSL 或类似环境。

端到端测试 CLI：

```bash
bash scripts/test_samples.sh
```

端到端测试 Python API：

```bash
bash scripts/test_python_api.sh
```

两个脚本都会：

- `source ~/.zshrc`
- 检查 `SILICON_API_TOKEN`
- 临时 `unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY`
- 生成 `samples/test_ocr.png`
- 调用硅基流动完成图片识别和音频识别

## 图片粘贴 OCR GUI

启动桌面工具：

Linux/macOS:

```bash
bash scripts/run_ocr_gui.sh
```

Windows PowerShell:

```powershell
python -m pip install -e .
ocr-gui
```

使用方式：

- 先复制一张图片到系统剪贴板。
- 在 `Preset` 下拉栏选择 prompt 类型，默认是 `without layouts`。
- 在窗口里按 `Ctrl+V`，或点击 `Paste Image`。
- 工具会自动调用硅基流动 OCR，并在右侧显示识别结果。
- 如果剪贴板图片不可用，也可以点击 `Open Image` 选择图片文件。

GUI prompt 预设：

- `document`: `<image>\n<|grounding|>Convert the document to markdown.`
- `other image`: `<image>\n<|grounding|>OCR this image.`
- `without layouts`: `<image>\nFree OCR.`
- `figures in document`: `<image>\nParse the figure.`
- `general`: `<image>\nDescribe this image in detail.`
- `rec`: `<image>\nLocate <|ref|>xxxx<|/ref|> in the image.`

选择预设会自动填充 Prompt 文本框；也可以手动修改 Prompt 后再识别。

GUI 性能相关环境变量：

- `SILICONFLOW_GUI_TIMEOUT`：GUI OCR 请求超时秒数，默认 `45`。
- `SILICONFLOW_GUI_MAX_IMAGE_SIDE`：上传前图片最长边，默认 `800`，会缩小大截图以减少 base64 上传和模型处理时间。
- `SILICONFLOW_GUI_MAX_TOKENS`：OCR 输出 token 上限，默认 `512`。

也可以安装后直接运行：

Linux/macOS:

```bash
python3 -m pip install -e .
ocr-gui
```

Windows 下如果 `ocr-gui` 命令找不到，通常是 Python 用户脚本目录没有加入 `PATH`。可以先用模块方式启动：

```powershell
python -m siliconflow_ocr.ocr_gui
```

或把类似下面的目录加入 `PATH`，具体路径以 `python -m site --user-base` 输出为准：

```powershell
%APPDATA%\Python\Python310\Scripts
```

Windows GUI 支持从系统剪贴板直接读取截图或复制的图片；`Open Image` 也可用于选择本地图片文件。

## 常见参数

图像识别：

```bash
python3 -m siliconflow_ocr.cli image ./image.png \
  --model deepseek-ai/DeepSeek-OCR \
  --detail high \
  --max-tokens 2048 \
  --prompt "提取图片中的所有文字"
```

音频识别：

```bash
python3 -m siliconflow_ocr.cli audio ./voice.mp3 \
  --model FunAudioLLM/SenseVoiceSmall
```

## 官方文档依据

- Vision 文档：VLM 通过 `/chat/completions` 接收图片 URL 或 base64 data URL。
- Audio transcription 文档：语音转文本接口是 `POST /audio/transcriptions`，表单字段包含 `file` 和 `model`。
