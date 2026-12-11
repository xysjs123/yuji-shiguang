"""在项目根目录运行 python -m ai.speech results/audio/001.mp3.16k.wav。"""
import argparse
import json
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
import torch
import whisper

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models" / "whisper"


@lru_cache(maxsize=1)
def get_model():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    return whisper.load_model("base", device=device, download_root=str(MODELS))


def recognize_audio(audio_path):
    """传入单声道 16 kHz PCM WAV 路径，返回文字和以秒为单位的分段。"""
    with wave.open(str(audio_path), "rb") as f:
        if (f.getnchannels(), f.getframerate(), f.getsampwidth()) != (1, 16000, 2):
            raise ValueError("请先运行 ai.prepare_audio 转换录音")
        samples = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2")
    if not samples.size:
        raise ValueError("录音为空")
    duration = round(samples.size / 16000, 4)
    if not samples.any():
        return {"text": "", "duration": duration, "segments": []}
    model = get_model()
    result = model.transcribe(samples.astype(np.float32) / 32768, language="zh",
                              task="transcribe", fp16=model.device.type == "cuda",
                              verbose=None, condition_on_previous_text=False)
    segments = []
    for part in result["segments"]:
        start = max(0, part["start"])
        end = min(duration, part["end"])
        if start < end and part["text"].strip():
            segments.append({"start": start, "end": end, "text": part["text"].strip()})
    return {"text": result["text"].strip(), "duration": duration, "segments": segments}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", type=Path)
    args = parser.parse_args()
    folder = ROOT / "results" / "transcripts"
    folder.mkdir(parents=True, exist_ok=True)
    base = args.audio.stem
    while any((folder / (base + ext)).exists() for ext in (".json", ".txt")):
        base += "_new"
    data = recognize_audio(args.audio)
    for ext, content in [(".json", json.dumps(data, ensure_ascii=False, indent=2)),
                         (".txt", data["text"])]:
        with (folder / (base + ext)).open("x", encoding="utf-8") as stream:
            stream.write(content)
    print(folder / (base + ".txt"))
    print("秒数", data["duration"], "分段数", len(data["segments"]), "字数", len(data["text"]))
