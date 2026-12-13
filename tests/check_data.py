"""本地检查录音与照片标注，不上传或打印私人内容。"""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "test_data"


def check(data):
    rows = json.loads((data / "labels.json").read_text(encoding="utf-8-sig"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("请填写至少一条标注")
    seen = set()
    errors = []
    for number, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            errors.append(f"第{number}条格式错误")
            continue
        uid = row.get("id")
        if not isinstance(uid, str) or not uid.strip() or uid in seen:
            errors.append(f"第{number}条编号缺失或重复")
        else:
            seen.add(uid)
        for key in ("text", "dialect"):
            if not isinstance(row.get(key), str) or row[key].strip() in ("", "待填写"):
                errors.append(f"第{number}条请填写 {key}")
        for key, folder in (("audio", "audio"), ("image", "images")):
            name = row.get(key)
            if key == "image" and key in row and name is None:
                continue
            if not isinstance(name, str) or not name or Path(name).name != name:
                errors.append(f"第{number}条 {key} 文件名无效")
                continue
            path = data / folder / name
            if not path.is_file() or path.stat().st_size == 0:
                errors.append(f"第{number}条 {key} 文件缺失或为空")
    return errors


if __name__ == "__main__":
    try:
        problems = check(DATA)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"请检查 test_data/labels.json 文件及格式：{exc}")
    if problems:
        raise SystemExit("\n".join(problems))
    print("文件及标注基础检查通过，尚未验证媒体能否播放。")
