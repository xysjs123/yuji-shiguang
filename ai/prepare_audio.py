"""把手机录音复制为识别用的 WAV，原声文件保持不变。"""
import argparse
import subprocess
import tempfile
import wave
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]


def prepare_audio(source, output_dir=None):
    source = Path(source).resolve(strict=True)
    if not source.is_file():
        raise ValueError("请指定录音文件")
    folder = Path(output_dir) if output_dir else ROOT / "results" / "audio"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / (source.name + ".16k.wav")
    if target.exists():
        raise FileExistsError(f"已存在，未覆盖：{target}")
    # 转换成功并验证格式后才保留结果，失败时自动清理临时文件。
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        wav = Path(tmp) / "converted.wav"
        command = [
            imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-v", "error",
            "-protocol_whitelist", "file", "-i", str(source),
            "-map", "0:a:0", "-ac", "1", "-ar", "16000",
            "-c:a", "pcm_s16le", str(wav),
        ]
        result = subprocess.run(command, capture_output=True)
        if result.returncode:
            raise ValueError("录音读取失败，请检查文件是否完整并含有音轨")
        with wave.open(str(wav), "rb") as audio:
            if (audio.getnchannels(), audio.getframerate(), audio.getsampwidth()) != (1, 16000, 2) or not audio.getnframes():
                raise ValueError("转换结果为空或格式不符合要求")
        wav.rename(target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="本地录音路径")
    args = parser.parse_args()
    try:
        print("转换成功，识别用副本保存在", prepare_audio(args.source))
    except (OSError, ValueError, wave.Error) as exc:
        parser.exit(1, f"{exc}\n")
