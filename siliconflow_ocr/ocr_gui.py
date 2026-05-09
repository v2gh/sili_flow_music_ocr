from __future__ import annotations

import os
import signal
import sys
import tempfile
import threading
import time
from pathlib import Path

from PyQt5.QtCore import QEvent, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QIcon, QImage, QKeySequence, QPixmap
from PyQt5.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QPlainTextEdit,
    QSizePolicy,
    QSplitter,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from .client import DEFAULT_VISION_MODEL, SiliconFlowClient


PROMPT_PRESETS = {
    "document": "<image>\n<|grounding|>Convert the document to markdown.",
    "other image": "<image>\n<|grounding|>OCR this image.",
    "without layouts": "<image>\nFree OCR.",
    "figures in document": "<image>\nParse the figure.",
    "general": "<image>\nDescribe this image in detail.",
    "rec": "<image>\nLocate <|ref|>xxxx<|/ref|> in the image.",
}
DEFAULT_PROMPT_PRESET = "without layouts"
DEFAULT_PROMPT = PROMPT_PRESETS[DEFAULT_PROMPT_PRESET]
DEFAULT_GUI_TIMEOUT = 45
DEFAULT_MAX_IMAGE_SIDE = 800
DEFAULT_GUI_MAX_TOKENS = 512
ASSET_DIR = Path(__file__).resolve().parent / "assets"
AVATAR_PATH = ASSET_DIR / "ocr_avatar.png"


class OcrGui(QMainWindow):
    ocr_finished = pyqtSignal(int, str, float)
    ocr_failed = pyqtSignal(int, str, float)

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("OCR")
        self.resize(1000, 720)
        if AVATAR_PATH.exists():
            self.setWindowIcon(QIcon(str(AVATAR_PATH)))

        self.current_image: QImage | None = None
        self.active_request_id = 0
        self.running_requests = 0
        self.ocr_started_at = 0.0

        self.model_input = QLineEdit(os.getenv("SILICONFLOW_VISION_MODEL") or DEFAULT_VISION_MODEL)
        self.prompt_preset_combo = QComboBox()
        self.prompt_input = QLineEdit(DEFAULT_PROMPT)
        self.preview_label = QLabel("Paste an image with Ctrl+V")
        self.result_text = QPlainTextEdit()
        self.paste_button = QPushButton("Paste Image")
        self.open_button = QPushButton("Open Image")
        self.recognize_button = QPushButton("Recognize")
        self.progress_timer = QTimer(self)
        self.progress_timer.setInterval(500)

        self._build_ui()
        self._wire_events()
        QApplication.instance().installEventFilter(self)
        self.preview_label.installEventFilter(self)

    def _build_ui(self) -> None:
        root = QWidget()
        root_layout = QVBoxLayout(root)

        toolbar = QHBoxLayout()
        avatar_label = QLabel()
        avatar_label.setFixedSize(32, 32)
        if AVATAR_PATH.exists():
            avatar_label.setPixmap(
                QPixmap(str(AVATAR_PATH)).scaled(
                    32,
                    32,
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation,
                )
            )
        toolbar.addWidget(avatar_label)
        toolbar.addWidget(self.paste_button)
        toolbar.addWidget(self.open_button)
        toolbar.addWidget(QLabel("Model"))
        toolbar.addWidget(self.model_input, 1)
        toolbar.addWidget(self.recognize_button)
        root_layout.addLayout(toolbar)

        prompt_row = QHBoxLayout()
        prompt_row.addWidget(QLabel("Preset"))
        self.prompt_preset_combo.addItems(PROMPT_PRESETS.keys())
        self.prompt_preset_combo.setCurrentText(DEFAULT_PROMPT_PRESET)
        self.prompt_preset_combo.setMinimumWidth(170)
        prompt_row.addWidget(self.prompt_preset_combo)
        prompt_row.addWidget(QLabel("Prompt"))
        prompt_row.addWidget(self.prompt_input, 1)
        root_layout.addLayout(prompt_row)

        splitter = QSplitter(Qt.Horizontal)
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setFocusPolicy(Qt.StrongFocus)
        self.preview_label.setMinimumWidth(320)
        self.preview_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.preview_label.setStyleSheet("QLabel { border: 1px solid #c8c8c8; background: #f7f7f7; }")
        self.preview_label.setToolTip("Click or hover here, then press Ctrl+V to paste an image.")
        self.result_text.setPlaceholderText("OCR result")
        splitter.addWidget(self.preview_label)
        splitter.addWidget(self.result_text)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        root_layout.addWidget(splitter, 1)

        self.setCentralWidget(root)
        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage("Paste an image with Ctrl+V or click Paste Image.")

    def _wire_events(self) -> None:
        self.paste_button.clicked.connect(self.paste_image)
        self.open_button.clicked.connect(self.open_image)
        self.recognize_button.clicked.connect(self.recognize_current_image)
        self.ocr_finished.connect(self._show_result)
        self.ocr_failed.connect(self._show_error)
        self.progress_timer.timeout.connect(self._update_progress)
        self.prompt_preset_combo.currentTextChanged.connect(self._apply_prompt_preset)

    def _apply_prompt_preset(self, preset: str) -> None:
        prompt = PROMPT_PRESETS.get(preset)
        if prompt:
            self.prompt_input.setText(prompt)

    def eventFilter(self, obj, event) -> bool:  # noqa: N802
        if obj is self.preview_label and event.type() in {QEvent.MouseButtonPress, QEvent.Enter}:
            self.preview_label.setFocus(Qt.MouseFocusReason)

        if event.type() == QEvent.KeyPress and self.isActiveWindow():
            if event.matches(QKeySequence.Paste) and self._should_paste_image_on_shortcut():
                self.paste_image()
                return True
        return super().eventFilter(obj, event)

    def _should_paste_image_on_shortcut(self) -> bool:
        focus = QApplication.focusWidget()
        if isinstance(focus, (QLineEdit, QPlainTextEdit)):
            return False
        if focus is self.preview_label:
            return True
        return self._cursor_over_preview()

    def _cursor_over_preview(self) -> bool:
        cursor_pos = self.preview_label.mapFromGlobal(self.cursor().pos())
        return self.preview_label.rect().contains(cursor_pos)

    def paste_image(self) -> None:
        clipboard = QApplication.clipboard()
        image = clipboard.image()
        if image.isNull():
            pixmap = clipboard.pixmap()
            if not pixmap.isNull():
                image = pixmap.toImage()

        if image.isNull():
            mime = clipboard.mimeData()
            if mime.hasUrls():
                for url in mime.urls():
                    local_path = url.toLocalFile()
                    if local_path and self._load_image(local_path):
                        self.recognize_current_image()
                        return
            self.statusBar().showMessage("Clipboard does not contain an image.")
            QMessageBox.information(self, "No Image", "剪贴板里没有可读取的图片。可以复制截图后按 Ctrl+V，或点击 Open Image 选择图片文件。")
            return

        self.current_image = image.convertToFormat(QImage.Format_RGB32)
        self._render_preview()
        self.recognize_current_image()

    def open_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Image",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.webp);;All Files (*)",
        )
        if path and self._load_image(path):
            self.recognize_current_image()

    def recognize_current_image(self) -> None:
        if self.current_image is None:
            self.statusBar().showMessage("Paste or open an image first.")
            return

        self.result_text.setPlainText("Recognizing...")
        self.statusBar().showMessage("Preparing image and calling SiliconFlow OCR...")
        self._set_busy(True)
        self.ocr_started_at = time.monotonic()
        self.progress_timer.start()
        self.active_request_id += 1
        request_id = self.active_request_id
        self.running_requests += 1

        thread = threading.Thread(
            target=self._recognize_worker,
            args=(
                request_id,
                self.current_image.copy(),
                self.prompt_input.text(),
                self.model_input.text(),
            ),
            daemon=True,
        )
        thread.start()

    def _recognize_worker(self, request_id: int, image: QImage, prompt: str, model: str) -> None:
        started_at = time.monotonic()
        temp_path: Path | None = None
        try:
            upload_image = self._resize_for_upload(image)
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as temp_file:
                temp_path = Path(temp_file.name)
            if not upload_image.save(str(temp_path), "JPEG", quality=88):
                raise RuntimeError("Failed to save clipboard image.")

            timeout = int(os.getenv("SILICONFLOW_GUI_TIMEOUT", str(DEFAULT_GUI_TIMEOUT)))
            client = SiliconFlowClient(timeout=timeout)
            result = client.recognize_image(
                temp_path,
                prompt=prompt,
                model=model.strip() or None,
                max_tokens=int(os.getenv("SILICONFLOW_GUI_MAX_TOKENS", str(DEFAULT_GUI_MAX_TOKENS))),
                temperature=0.0,
            )
        except Exception as exc:
            self.ocr_failed.emit(request_id, str(exc), time.monotonic() - started_at)
        else:
            self.ocr_finished.emit(request_id, result, time.monotonic() - started_at)

    def _resize_for_upload(self, image: QImage) -> QImage:
        max_side = int(os.getenv("SILICONFLOW_GUI_MAX_IMAGE_SIDE", str(DEFAULT_MAX_IMAGE_SIDE)))
        if max(image.width(), image.height()) <= max_side:
            return image.convertToFormat(QImage.Format_RGB888)
        return image.scaled(
            max_side,
            max_side,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        ).convertToFormat(QImage.Format_RGB888)

    def closeEvent(self, event) -> None:  # noqa: N802
        # Network requests run in daemon Python threads so closing the GUI will not
        # destroy a live QThread and abort the process.
        self.active_request_id += 1
        event.accept()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        if self.current_image is not None:
            self._render_preview()

    def _load_image(self, path: str) -> bool:
        image = QImage(path)
        if image.isNull():
            QMessageBox.warning(self, "Open Image", f"无法读取图片文件：{path}")
            return False
        self.current_image = image.convertToFormat(QImage.Format_RGB32)
        self._render_preview()
        return True

    def _render_preview(self) -> None:
        assert self.current_image is not None
        pixmap = QPixmap.fromImage(self.current_image)
        scaled = pixmap.scaled(
            self.preview_label.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        self.preview_label.setPixmap(scaled)

    def _show_result(self, request_id: int, result: str, elapsed: float) -> None:
        if request_id != self.active_request_id:
            self._stale_request_done()
            return
        self.result_text.setPlainText(result)
        self.statusBar().showMessage(f"Done in {elapsed:.1f}s.")
        self._latest_request_done()

    def _show_error(self, request_id: int, error: str, elapsed: float) -> None:
        if request_id != self.active_request_id:
            self._stale_request_done()
            return
        self.result_text.setPlainText(error)
        self.statusBar().showMessage(f"OCR failed after {elapsed:.1f}s.")
        self._latest_request_done()
        QMessageBox.warning(self, "OCR Failed", error)

    def _set_busy(self, busy: bool) -> None:
        self.paste_button.setEnabled(True)
        self.open_button.setEnabled(True)
        self.recognize_button.setEnabled(not busy)

    def _stale_request_done(self) -> None:
        self.running_requests = max(0, self.running_requests - 1)

    def _latest_request_done(self) -> None:
        self._stale_request_done()
        self._set_busy(False)
        self.progress_timer.stop()

    def _update_progress(self) -> None:
        if self.running_requests > 0:
            elapsed = time.monotonic() - self.ocr_started_at
            self.statusBar().showMessage(f"Calling SiliconFlow OCR... {elapsed:.1f}s elapsed")


def main() -> int:
    if any(arg in {"-h", "--help"} for arg in sys.argv[1:]):
        print("usage: ocr-gui")
        print()
        print("Launch the OCR clipboard GUI.")
        return 0

    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("OCR")
    signal.signal(signal.SIGINT, lambda *_args: app.quit())
    signal_timer = QTimer()
    signal_timer.timeout.connect(lambda: None)
    signal_timer.start(200)
    window = OcrGui()
    window.show()
    return app.exec_()


if __name__ == "__main__":
    raise SystemExit(main())
