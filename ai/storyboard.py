import json
from pathlib import Path

from ai.asr_service import transcribe

ROOT = Path(__file__).resolve().parents[1]


def build_storyboard(pairs):
    scenes = []
    elapsed = 0.0

    for image_path, audio_path in pairs:
        if not (ROOT / image_path).is_file():
            raise FileNotFoundError(f"找不到照片：{image_path}")

        result = transcribe(ROOT / audio_path, language="yue")
        duration = result["duration"]

        if duration is None or duration <= 0:
            raise ValueError(f"无法读取录音时长：{audio_path}")

        end = elapsed + duration
        scenes.append({
            "image": image_path,
            "audio": audio_path,
            "start": round(elapsed, 3),
            "end": round(end, 3),
            "subtitle": result["text"] if result["success"] else "",
        })

        if not result["success"]:
            print(f"{audio_path} 的镜头已保留，字幕待补")

        elapsed = end

    return {"duration": round(elapsed, 3), "scenes": scenes}


if __name__ == "__main__":
    pairs = [
        ("test_data/images/003.jpg", "test_data/audio/002.wav"),
        ("test_data/images/008.jpg", "test_data/audio/003.wav"),
    ]

    storyboard = build_storyboard(pairs)
    output = ROOT / "results" / "storyboard-demo.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(storyboard, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"分镜已保存到 {output}")