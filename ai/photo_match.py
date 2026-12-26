"""从录音转写和候选照片描述中生成待用户确认的候选列表。"""
import math
import re

patterns = [
    r"人|朋友|people|person",
    r"一齐|一起|小聚|聚会|合影|凑在一起|group of people|two people",
    r"围桌|小聚|聚会|group of people.*around the table",
    r"食饭|吃饭|聚餐|餐桌|food items|dining|meal",
    r"烤肉|燒烤|烧烤|grill|barbecue",
    r"种植|自己种|菜苗|发芽|plants?|seedling|growing",
    r"洋葱|onions?",
    r"老照片|舊相|旧相|old photo|old photograph",
    r"年纪小|细个|小时候|childhood|young",
    r"做饭|煮饭|煮飯|做嘢食|cook(?:ing)?|kitchen",
    r"海边|海水|water|ship|sea",
    r"桥|bridge|road|street",
    r"建筑|buildings?|door",
]



def features(text):
    return {i for i, pattern in enumerate(patterns) if re.search(pattern, text, re.I)}


def suggest_photos(text, photos):
    """photos 每项含唯一 id（或 file）及 description。返回候选和下一步操作。"""
    query = features(text)
    docs = []
    used = set()
    for photo in photos:
        photo_id = photo.get("id", photo.get("file"))
        if not isinstance(photo_id, str) or not photo_id.strip() or photo_id in used:
            raise ValueError("候选照片需要非空且唯一的编号")
        used.add(photo_id)
        docs.append((photo_id, features(photo["description"])))

    weights = [
        (math.log((len(docs) + 1) / (1 + sum(i in tags for _, tags in docs))) + 1) ** 2
        for i in range(len(patterns))
    ]
    query_norm = sum(weights[i] for i in query)
    ranked = []
    for photo_id, tags in docs:
        common = tags & query
        if common:
            norm = math.sqrt(query_norm * sum(weights[i] for i in tags))
            ranked.append((photo_id, sum(weights[i] for i in common) / norm))
    ranked.sort(key=lambda item: (-item[1], item[0]))
    return {
        "action": "confirm" if ranked else "manual_select",
        "candidates": [
            {"photo_id": photo_id, "score": round(score, 4)}
            for photo_id, score in ranked[:3]
        ],
    }


def suggest_from_audio(audio_path, photos, language="yue"):
    """复用本地转写模块，转写失败时也允许用户手动选图。"""
    from .asr_service import transcribe

    result = transcribe(audio_path, language=language)
    output = suggest_photos(result["text"] if result["success"] else "", photos)
    return {**output, "text": result["text"], "transcription_error": result["error"]}
