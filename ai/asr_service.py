"""本地短录音转写。只传入后端已授权的本地录音路径。"""
import argparse
import json
import logging
import tempfile
import wave
from pathlib import Path

from .prepare_audio import prepare_audio
from .sensevoice import MODEL, recognize_audio


SUPPORTED_LANGUAGES = ("yue", "zh", "auto")


def transcribe(audio_path, language="yue"):
    """返回可序列化字典。language 是请求设置，duration 单位为秒。"""
    result = dict(success=False, text="", language=language, duration=None,
                  model="SenseVoiceSmall-int8", error=None)
    if language not in SUPPORTED_LANGUAGES:
        return {**result, "error": "仅支持 yue、zh 或 auto"}
    try:
        if not isinstance(audio_path, (str, Path)) or not Path(audio_path).is_file():
            return {**result, "error": "找不到录音文件"}
        if not all((MODEL / name).is_file() for name in ("model.int8.onnx", "tokens.txt")):
            return {**result, "error": "请检查 models/sensevoice 下的模型和词表"}
        # 各次调用使用独立临时目录，允许同名录音重复转写。
        with tempfile.TemporaryDirectory() as tmp:
            wav = prepare_audio(audio_path, tmp)
            with wave.open(str(wav), "rb") as f:
                result["duration"] = f.getnframes() / f.getframerate()
                if not any(f.readframes(f.getnframes())):
                    return {**result, "error": "录音为静音"}
            text = recognize_audio(wav, language)["text"]
            if not text:
                return {**result, "error": "未识别到文字"}
            return {**result, "success": True, "text": text}
    except (OSError, ValueError, wave.Error, EOFError, RuntimeError) as exc:
        logging.getLogger(__name__).warning("转写失败：%s", type(exc).__name__)
        return {**result, "error": "转写失败，请检查录音格式和模型配置"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio")
    parser.add_argument("--language", choices=SUPPORTED_LANGUAGES, default="yue")
    args = parser.parse_args()
    output = transcribe(args.audio, args.language)
    print(json.dumps(output, ensure_ascii=False, indent=2))
    raise SystemExit(0 if output["success"] else 1)
