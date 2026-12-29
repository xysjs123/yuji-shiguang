"""按当前相册的有序记录生成可回看的竖屏 MP4。"""
from contextlib import closing
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from typing import Literal
from uuid import uuid4

from fastapi import Depends, HTTPException
from fastapi.responses import FileResponse
from PIL import Image, ImageEnhance, ImageFilter, ImageOps
from pydantic import BaseModel, Field

from ai.render_video import render_video
from .worker import QueueWorker


class Selection(BaseModel):
    photo_ids: list[str] | None = Field(default=None, min_length=2, max_length=20)
    transition: Literal["fade", "slide"] = "fade"
    memory_ids: list[str] = Field(min_length=2, max_length=20, description="按播放顺序传有声照片编号")


class Video(BaseModel):
    id: str
    created_at: datetime
    memory_ids: list[str]
    duration_ms: int
    status: Literal["pending", "processing", "done", "failed"]
    video_url: str | None
    error: str | None


def describe(row):
    url = f"/api/videos/{row['id']}/file.mp4" if row["status"] == "done" else None
    return Video(id=row["id"], created_at=row["created_at"], memory_ids=json.loads(row["memory_ids"]),
                 duration_ms=row["duration_ms"], status=row["status"], video_url=url, error=row["error"])


def entries(db, owner, ids):
    # json_each.key keeps the phone's selection order, independently of album sorting.
    rows = db.execute("""
        SELECT a.* FROM json_each(?) AS selected
        JOIN album_entries AS a ON a.id=selected.value AND a.owner=?
        ORDER BY selected.key
    """, (ids, owner)).fetchall()
    if len(rows) != len(json.loads(ids)):
        raise HTTPException(404, "找不到所选的有声照片")
    return rows


def portrait(source, target):
    """Keep the full, EXIF-corrected photo over a muted backdrop."""
    with Image.open(source) as photo:
        backdrop = ImageOps.fit(photo, (180, 320)).filter(ImageFilter.GaussianBlur(12))
        canvas = ImageEnhance.Brightness(backdrop).enhance(0.53).resize((720, 1280))
        front = ImageOps.contain(photo, canvas.size)
        canvas.paste(front, ((720 - front.width) // 2, (1280 - front.height) // 2))
        canvas.save(target, quality=94)


def captions(text, start, end):
    """Estimate cue boundaries from phrase lengths until ASR provides timestamps."""
    text = " ".join(text.split())
    cues = []
    offset = 0
    while offset < len(text):
        stop = min(offset + 18, len(text))
        if stop < len(text):
            phrase = text[offset:stop]
            breaks = list(re.finditer(r"[。！？!?]", phrase)) or list(re.finditer(r"[，；、,;\s]", phrase))
            if breaks and breaks[-1].end() >= 6:
                stop = offset + breaks[-1].end()
            elif text[stop] in "，。！？；、,!?;":
                stop += 1
            elif len(text) - stop < 5:
                stop = offset + (len(text) - offset) // 2
        cues.append(dict(start=(start + (end - start) * offset / len(text)) / 1000,
                         end=(start + (end - start) * stop / len(text)) / 1000,
                         text=text[offset:stop]))
        offset = stop
    return cues


def storyboard(data, rows, folder, transition="fade", photo_ids=None):
    elapsed = 0
    scenes = []
    for index, row in enumerate(rows):
        original = data / row["id"]
        image = folder / (row["id"] + ".jpg")
        photo = data / (photo_ids[index] if photo_ids is not None else row["id"])
        portrait(photo / "preview", image)
        start = elapsed
        elapsed += row["duration_ms"]
        text = row["correction"] if row["correction"] is not None else row["machine_text"] or ""
        scene = dict(image=str(image), audio=str(original / "audio"),
                     start=start / 1000, end=elapsed / 1000, subtitle=text,
                     captions=captions(text, start, elapsed))
        scenes.append(scene)
    return {"duration": elapsed / 1000, "scenes": scenes, "transition": transition}


class VideoWorker(QueueWorker):
    def __init__(self, connect, data):
        super().__init__(connect, data.resolve(), "yuji-video")
        self.folder = self.data / "videos"
        with closing(connect()) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS videos (
                    id TEXT PRIMARY KEY, owner TEXT NOT NULL, created_at TEXT NOT NULL,
                    memory_ids TEXT NOT NULL, duration_ms INTEGER NOT NULL,
                    status TEXT NOT NULL, error TEXT
                );
                CREATE INDEX IF NOT EXISTS video_album ON videos(owner, created_at DESC);
                CREATE INDEX IF NOT EXISTS video_queue ON videos(status);
            """)

            columns = {row[1] for row in db.execute("PRAGMA table_info(videos)")}
            if "transition" not in columns:
                db.execute("ALTER TABLE videos ADD COLUMN transition TEXT NOT NULL DEFAULT 'fade'")

            if "photo_ids" not in columns:
                db.execute("ALTER TABLE videos ADD COLUMN photo_ids TEXT")

    def recover(self, db):
        db.execute("UPDATE videos SET status='pending' WHERE status='processing'")

    def process_one(self):
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            # Wait for outstanding ASR without holding up another album's ready job.
            job = db.execute("""
                SELECT * FROM videos AS v WHERE status='pending' AND NOT EXISTS (
                    SELECT 1 FROM json_each(v.memory_ids) AS m JOIN transcripts AS t
                    ON t.memory_id=m.value WHERE t.status IN ('pending','processing')
                    AND t.correction IS NULL
                ) ORDER BY v.rowid LIMIT 1
            """).fetchone()
            if not job:
                return False
            vid = job["id"]
            db.execute("UPDATE videos SET status='processing' WHERE id=?", (vid,))

        output = self.folder / (vid + ".mp4")
        error = None
        try:
            with closing(self.connect()) as db:
                rows = entries(db, job["owner"], job["memory_ids"])
            # render_video publishes by rename. A crash may leave a complete file
            # while the SQLite row still says processing.
            if not output.is_file():
                self.folder.mkdir(exist_ok=True)
                with TemporaryDirectory(dir=self.folder) as tmp:
                    board = Path(tmp) / "scenes.json"
                    board.write_text(json.dumps(storyboard(self.data, rows, board.parent, job["transition"],
                                                           json.loads(job["photo_ids"]) if job["photo_ids"] else None), ensure_ascii=False),
                                     encoding="utf-8")
                    render_video(board, output)
        except Exception:
            logging.exception("成片失败 %s", vid)
            error = "视频合成失败，请检查照片和录音后重新生成"
        with closing(self.connect()) as db, db:
            db.execute("UPDATE videos SET status=?, error=? WHERE id=?",
                       ("failed" if error else "done", error, vid))
        return True

    def register(self, app, device):
        def lookup(db, owner, vid):
            row = db.execute("SELECT * FROM videos WHERE id=? AND owner=?", (vid, owner)).fetchone()
            if row is None:
                raise HTTPException(404, "找不到这部作品")
            return row

        @app.post("/api/videos", status_code=202, tags=["一键成片"])
        def create_video(body: Selection, owner: str = Depends(device)) -> Video:
            """提交任务。转写完成后合成，同一相册的相同进行中任务会复用。"""
            if len(set(body.memory_ids)) != len(body.memory_ids):
                raise HTTPException(422, "请勿重复选择同一条记录")
            if body.photo_ids is not None and len(body.photo_ids) != len(body.memory_ids):
                raise HTTPException(422, "每段录音需要确认一张照片")
            ids = json.dumps(body.memory_ids)
            photo_ids = json.dumps(body.photo_ids or body.memory_ids)
            with closing(self.connect()) as db, db:
                db.execute("BEGIN IMMEDIATE")
                rows = entries(db, owner, ids)
                for row in rows:
                    if not row["photo_type"] or row["duration_ms"] < 1:
                        raise HTTPException(422, "请选择带照片和有效录音的记录")
                    if not all((self.data / row["id"] / f).is_file() for f in ("preview", "audio")):
                        raise HTTPException(404, "所选照片或录音文件缺失")
                photos = entries(db, owner, photo_ids)
                if any(not row["photo_type"] or not (self.data / row["id"] / "preview").is_file()
                       for row in photos):
                    raise HTTPException(422, "替换照片不可用")
                total = sum(row["duration_ms"] for row in rows)
                if total > 600000:
                    raise HTTPException(422, "每部视频最长 10 分钟，请减少照片")
                active = db.execute("""SELECT * FROM videos WHERE owner=? AND memory_ids=?
                    AND transition=? AND COALESCE(photo_ids, memory_ids)=? AND status IN ('pending','processing')""", (owner, ids, body.transition, photo_ids)).fetchone()
                if active:
                    return describe(active)
                vid = uuid4().hex
                db.execute("INSERT INTO videos(id, owner, created_at, memory_ids, duration_ms, status, error, transition, photo_ids) VALUES(?,?,?,?,?,'pending',NULL,?,?)",
                           (vid, owner, datetime.now(timezone.utc).isoformat(), ids, total, body.transition, photo_ids))
                result = describe(lookup(db, owner, vid))
            self.wake.set()
            return result

        @app.get("/api/videos", tags=["一键成片"])
        def list_videos(owner: str = Depends(device)) -> list[Video]:
            with closing(self.connect()) as db:
                return [describe(row) for row in db.execute(
                    "SELECT * FROM videos WHERE owner=? ORDER BY created_at DESC", (owner,))]

        @app.get("/api/videos/{vid}", tags=["一键成片"])
        def video_status(vid: str, owner: str = Depends(device)) -> Video:
            with closing(self.connect()) as db:
                return describe(lookup(db, owner, vid))

        @app.get("/api/videos/{vid}/file.mp4", response_class=FileResponse, tags=["一键成片"])
        def video_file(vid: str, owner: str = Depends(device)):
            with closing(self.connect()) as db:
                row = lookup(db, owner, vid)
            if row["status"] != "done":
                raise HTTPException(409, row["error"] or "视频尚未生成")
            path = self.folder / (row["id"] + ".mp4")
            if not path.is_file():
                raise HTTPException(404, "视频文件缺失，请重新生成")
            return FileResponse(path, media_type="video/mp4", filename=path.name,
                                content_disposition_type="inline",
                                headers={"Cache-Control": "private, no-store"})
