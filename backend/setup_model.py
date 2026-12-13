"""Download the two files used by ai.asr_service. Verify before installing."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from time import sleep
from urllib.request import Request, urlopen

DEST = Path(__file__).resolve().parents[1] / "models" / "sensevoice"
REPO = "csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17"
FILES = {
    "model.int8.onnx": (239233841, "c71f0ce00bec95b07744e116345e33d8cbbe08cef896382cf907bf4b51a2cd51"),
    "tokens.txt": (315894, "f449eb28dc567533d7fa59be34e2abca8784f771850c78a47fb731a31429a1dc"),
}


def valid(path, size, digest):
    if not path.is_file() or path.stat().st_size != size:
        return False
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest() == digest


def install(host, name, size, digest):
    target = DEST / name
    if valid(target, size, digest):
        print(name, "OK")
        return
    if target.exists():
        raise SystemExit(f"{target} 与指定版本不符，请先备份并移走该文件")
    url = f"https://{host}/{REPO}/resolve/main/{name}?download=true"
    step = 4 * 1024 * 1024
    with TemporaryDirectory(dir=DEST) as tmp:
        def fetch(start):
            end = min(start + step, size) - 1
            part = Path(tmp) / str(start)
            req = Request(url, headers={"Range": f"bytes={start}-{end}"})
            for attempt in range(3):
                try:
                    with urlopen(req, timeout=60) as res, part.open("wb") as out:
                        if size > step and res.status != 206:
                            raise OSError("服务器未返回指定分段")
                        shutil.copyfileobj(res, out)
                    if part.stat().st_size != end - start + 1:
                        raise OSError("文件分段不完整")
                    return part
                except OSError:
                    if attempt == 2:
                        raise
                    sleep(2)

        result = Path(tmp) / name
        with ThreadPoolExecutor(6) as pool, result.open("wb") as out:
            for part in pool.map(fetch, range(0, size, step)):
                with part.open("rb") as stream:
                    shutil.copyfileobj(stream, out)
                print(f"{name} {out.tell() * 100 // size}%", flush=True)
        if not valid(result, size, digest):
            raise SystemExit(f"{name} SHA-256 校验失败，未安装")
        result.replace(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mirror", action="store_true", help="使用 hf-mirror.com")
    args = parser.parse_args()
    DEST.mkdir(parents=True, exist_ok=True)
    for name, spec in FILES.items():
        install("hf-mirror.com" if args.mirror else "huggingface.co", name, *spec)
