"""Descarga intfloat/multilingual-e5-small (ONNX, licencia MIT). Uso: python -m scripts.download_embedding_model"""
import hashlib
import urllib.request

from app.config import settings

BASE = "https://huggingface.co/intfloat/multilingual-e5-small/resolve/main/"
FILES = {
    "onnx/model.onnx": "ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665",
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
}


def sha256(path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    target = settings.EMBEDDING_MODEL_DIR
    target.mkdir(parents=True, exist_ok=True)
    for remote, expected in FILES.items():
        path = target / remote.split("/")[-1]
        if not path.exists():
            print(f"Descargando {remote}...")
            urllib.request.urlretrieve(BASE + remote, path)
        if sha256(path) != expected:
            raise SystemExit(f"El archivo {path} no coincide con la suma esperada; bórrelo y reintente.")
        print(f"OK {path}")


if __name__ == "__main__":
    main()
