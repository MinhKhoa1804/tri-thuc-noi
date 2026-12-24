"""Tải mô hình nhúng về backend/data/models (chạy một lần trên máy mới, khoảng 490 MB).

Cách dùng, trong thư mục backend:  .venv\\Scripts\\python.exe scripts\\setup_embedding.py

Tải sẵn bằng tập lệnh riêng để lúc chạy máy chủ không cần mạng và không gửi gì ra ngoài.
"""

import os
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

from huggingface_hub import snapshot_download

MODEL = "intfloat/multilingual-e5-small"  # giấy phép MIT
REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"  # cố định phiên bản để máy nào cũng cho cùng kết quả
TARGET = Path(__file__).resolve().parents[1] / "data" / "models" / "multilingual-e5-small"

if __name__ == "__main__":
    snapshot_download(
        MODEL,
        revision=REVISION,
        local_dir=TARGET,
        # Chỉ lấy trọng số dạng safetensors: không chứa mã chạy được như tệp .bin
        allow_patterns=["*.json", "*.txt", "model.safetensors", "sentencepiece.bpe.model", "1_Pooling/*"],
        ignore_patterns=["onnx/*", "openvino/*"],
    )
    print(f"Đã có mô hình nhúng ở {TARGET}")
