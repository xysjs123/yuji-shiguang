"""python -m ai.sensevoice  在本机批量转写已转换的短录音。"""
import argparse
import json
import wave
from pathlib import Path
from functools import lru_cache
import numpy as np
import sherpa_onnx

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models" / "sensevoice"


@lru_cache(maxsize=2)
def recognizer(language):
    return sherpa_onnx.OfflineRecognizer.from_sense_voice(
        model=str(MODEL / "model.int8.onnx"), tokens=str(MODEL / "tokens.txt"),
        num_threads=4, provider="cpu", language=language, use_itn=True)


def recognize_audio(path, language="yue"):
    with wave.open(str(path), "rb") as audio:
        if audio.getparams()[:3] != (1, 2, 16000):
            raise ValueError("请先转换成单声道 16 kHz 16 位 WAV")
        data = np.frombuffer(audio.readframes(audio.getnframes()), dtype="<i2")
    if not data.size:
        raise ValueError("录音为空")
    engine = recognizer(language)
    stream = engine.create_stream()
    stream.accept_waveform(16000, data.astype(np.float32) / 32768)
    engine.decode_stream(stream)
    return {"text": stream.result.text.strip(), "duration": len(data)/16000,
            "language_setting": language, "model": "SenseVoiceSmall-int8"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--language", choices=["yue", "auto"], default="yue")
    args = parser.parse_args()
    results = ROOT / "results"
    folder = results / "sensevoice" / args.language
    folder.mkdir(parents=True, exist_ok=True)
    lines = ["粤语试听核对表（两版均为机器转写）", "请另存一份后校对，保留原始结果。"]
    for path in sorted((results / "audio").glob("*.16k.wav")):
        item = recognize_audio(path, args.language)
        old = results / "transcripts" / (path.stem + ".txt")
        text = old.read_text(encoding="utf8") if old.exists() else "暂无"
        report = folder / (path.stem + ".json")
        if not report.exists():
            report.write_text(json.dumps(item, ensure_ascii=False, indent=2), encoding="utf8")
        lines.extend(["", f"{path.name}    {item['duration']:.2f} 秒", "Whisper Base    " + text,
                      "SenseVoice      " + item["text"], "人工听写        "])
    out = folder / "comparison.txt"
    if out.exists():
        from datetime import datetime
        out = folder / datetime.now().strftime("comparison-%Y%m%d-%H%M%S-%f.txt")
    out.write_text("\n".join(lines), encoding="utf-8-sig")
    print(out)
