"""从 test_data/yue_reference.json 读取人工原文，比较本地两套 ASR 输出。"""
import json
import unicodedata
from pathlib import Path
from opencc import OpenCC

ROOT = Path(__file__).resolve().parents[1]
cc = OpenCC("t2s")


def normalize(text):
    text = cc.convert(unicodedata.normalize("NFC", text))
    return "".join(c for c in text if not c.isspace() and not unicodedata.category(c).startswith("P"))


def distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row = row, [i]
        for j, y in enumerate(b, 1):
            row.append(min(prev[j]+1, row[-1]+1, prev[j-1]+(x != y)))
    return row[-1]


def main():
    refs = json.loads((ROOT / "test_data/yue_reference.json").read_text(encoding="utf-8-sig"))
    models = {"Whisper Base (zh)": "transcripts", "SenseVoiceSmall INT8 (yue)": "sensevoice/yue"}
    totals = dict.fromkeys(models, 0)
    count = 0
    lines = ["语记时光 | 粤语短录音转写核对", "按文件名与人工原文配对。OpenCC t2s 转简体，去标点及空白，保留粤语用字差异。",
             "CER = 字符编辑距离 / 人工原文字数。越低越好。总计按全部原文字数加权。"]
    for stem, ref in refs.items():
        a = normalize(ref)
        if not a:
            raise ValueError(stem)
        count += len(a)
        lines.extend(["", stem, "人工原文  " + ref, "计分原文  " + a])
        for model, folder in models.items():
            path = ROOT / "results" / folder / (stem + ".json")
            text = json.loads(path.read_text(encoding="utf-8-sig"))["text"]
            b = normalize(text)
            errors = distance(a, b)
            totals[model] += errors
            lines.extend([f"{model}  {errors}/{len(a)} = {errors/len(a):.2%}", text, "计分文本  " + b])
    lines.append("\n汇总")
    for name, errors in totals.items():
        lines.append(f"{name}  {errors}/{count} = {errors/count:.2%}")
    lines.append("仅代表本批样本和当前设置。001 未提供完整原文，不计入本轮。")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
