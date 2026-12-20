"""语记时光：本机联调用的有声照片接口。"""
from contextlib import asynccontextmanager, closing
from datetime import datetime, timezone
from hashlib import file_digest, sha256
from pathlib import Path
import os
import secrets
import shutil
import sqlite3
from typing import Annotated, Literal
from uuid import UUID, uuid4

import av
from fastapi import Depends, FastAPI, Form, Header, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps
from pydantic import BaseModel, Field

from .transcription import Transcriber, recognize
from .videos import VideoWorker

BASE = Path(__file__).resolve().parent
MIB = 1024 * 1024
COOKIE = "yuji_device"
bearer = HTTPBearer(auto_error=False)


Language = Literal["yue", "auto"]


class Transcript(BaseModel):
    status: Literal["pending", "processing", "done", "failed", "not_requested"]
    language: Language
    text: str
    machine_text: str
    corrected: bool
    error: str | None


class Correction(BaseModel):
    text: str | None = Field(max_length=20000, description="传 null 恢复机器转写")


class Memory(BaseModel):
    id: str
    created_at: datetime
    duration_ms: int
    photo_url: str | None
    preview_url: str | None
    audio_url: str
    parent_id: str | None
    transcript: Transcript


class Session(BaseModel):
    token: str


IMAGE_TYPES = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}
SOUND_TYPES = {
    "wav": "audio/wav", "mp3": "audio/mpeg", "mov": "audio/mp4",
    "webm": "audio/webm", "ogg": "audio/ogg",
}


def prepare_photo(photo: UploadFile, folder: Path):
    if not photo.size or photo.size > 20 * MIB:
        raise HTTPException(422, "请选择非空且不超过 20 MB 的照片")
    try:
        with Image.open(photo.file, formats=list(IMAGE_TYPES)) as im:
            if im.width * im.height > 50_000_000:
                raise HTTPException(422, "照片尺寸过大，请选择 5000 万像素以内的照片")
            mime = IMAGE_TYPES[im.format]
            im.thumbnail((1280, 1280))
            preview = ImageOps.exif_transpose(im).convert("RGB")
            preview.save(folder / "preview", "JPEG", quality=87)
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise HTTPException(422, "请使用有效的 JPG、PNG 或 WebP 照片") from exc
    photo.file.seek(0)
    with (folder / "photo").open("wb") as dest:
        shutil.copyfileobj(photo.file, dest)
    return mime


def prepare_audio(audio: UploadFile, folder: Path):
    if not audio.size or audio.size > 32 * MIB:
        raise HTTPException(422, "请选择非空且不超过 32 MB 的录音")
    head = audio.file.read(16)
    audio.file.seek(0)
    if head.startswith(b"RIFF") and head[8:12] == b"WAVE":
        fmt = "wav"
    elif head[4:8] == b"ftyp":
        fmt = "mov"
    elif head.startswith(b"\x1a\x45\xdf\xa3"):
        fmt = "webm"
    elif head.startswith(b"OggS"):
        fmt = "ogg"
    elif head.startswith(b"ID3") or (len(head) >= 2 and head[0] == 255 and head[1] & 224 == 224):
        fmt = "mp3"
    else:
        raise HTTPException(422, "录音格式不支持，请使用 MP3、M4A、WAV、WebM 或 OGG")
    seconds = 0.0
    try:
        with av.open(audio.file, mode="r", format=fmt, options={"protocol_whitelist": "pipe"}) as src:
            if not src.streams.audio or any(
                not (s.disposition & av.stream.Disposition.attached_pic) for s in src.streams.video
            ):
                raise HTTPException(422, "请选择录音文件")
            for frame in src.decode(audio=0):
                seconds += frame.samples / frame.sample_rate
                if seconds > 600.1:
                    raise HTTPException(422, "单段录音最长 10 分钟")
    except (av.FFmpegError, ValueError, ZeroDivisionError) as exc:
        raise HTTPException(422, "无法读取这段录音，请换一个音频文件") from exc
    if not seconds:
        raise HTTPException(422, "没有读到声音，请重新录制")
    audio.file.seek(0)
    with (folder / "audio").open("wb") as dest:
        shutil.copyfileobj(audio.file, dest)
    return SOUND_TYPES[fmt], round(seconds * 1000)


def describe(row):
    prefix = "/api/memories/" + row["id"]
    corrected = row["correction"] is not None
    transcript = Transcript(
        status=row["status"] or "not_requested", language=row["language"] or "yue",
        text=row["correction"] if corrected else row["machine_text"] or "",
        machine_text=row["machine_text"] or "", corrected=corrected, error=row["error"])
    return Memory(id=row["id"], created_at=row["created_at"], duration_ms=row["duration_ms"],
                  photo_url=prefix + "/photo" if row["photo_type"] else None,
                  preview_url=prefix + "/preview" if row["photo_type"] else None,
                  audio_url=prefix + "/audio", parent_id=row["parent_id"], transcript=transcript)


def app_owner(token: str):
    return sha256(("app:" + token).encode()).hexdigest()


def create_app(data: Path, recognize_fn=recognize):
    data.mkdir(parents=True, exist_ok=True)

    def connect():
        db = sqlite3.connect(data / "memories.sqlite3")
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        return db

    worker = Transcriber(connect, data, recognize_fn)
    videos = VideoWorker(connect, data)

    @asynccontextmanager
    async def lifespan(app):
        async with worker.lifespan(app), videos.lifespan(app):
            yield

    app = FastAPI(title="语记时光 · 有声照片", lifespan=lifespan)
    with closing(connect()) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY, owner TEXT NOT NULL, created_at TEXT NOT NULL,
                photo_type TEXT NOT NULL, audio_type TEXT NOT NULL, duration_ms INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS album ON memories(owner, created_at DESC);
            CREATE TABLE IF NOT EXISTS devices (owner TEXT PRIMARY KEY);
            CREATE TABLE IF NOT EXISTS uploads (
                owner TEXT NOT NULL, request_id TEXT NOT NULL, digest TEXT NOT NULL,
                memory_id TEXT NOT NULL REFERENCES memories(id),
                PRIMARY KEY (owner, request_id)
            );
            CREATE TABLE IF NOT EXISTS transcripts (
                memory_id TEXT PRIMARY KEY REFERENCES memories(id),
                language TEXT NOT NULL, status TEXT NOT NULL,
                machine_text TEXT NOT NULL DEFAULT '', correction TEXT, error TEXT,
                parent_id TEXT REFERENCES memories(id)
            );
            CREATE INDEX IF NOT EXISTS asr_queue ON transcripts(status);
            CREATE VIEW IF NOT EXISTS album_entries AS
                SELECT m.*, t.language, t.status, t.machine_text, t.correction, t.error, t.parent_id
                FROM memories m LEFT JOIN transcripts t ON m.id=t.memory_id;
        """)

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.post("/api/session", status_code=201)
    def new_session(response: Response) -> Session:
        """App 首次使用时创建匿名相册。只需创建一次，保存返回的令牌。"""
        token = secrets.token_urlsafe(32)
        with closing(connect()) as db, db:
            db.execute("INSERT INTO devices VALUES(?)", (app_owner(token),))
        response.headers["Cache-Control"] = "no-store"
        return Session(token=token)

    def device(request: Request, response: Response,
               auth: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
        response.headers["Cache-Control"] = "private, no-store"
        if "authorization" in request.headers:
            if auth:
                owner = app_owner(auth.credentials)
                with closing(connect()) as db:
                    if db.execute("SELECT 1 FROM devices WHERE owner=?", (owner,)).fetchone():
                        return owner
            raise HTTPException(401, "相册令牌无效", headers={"WWW-Authenticate": "Bearer"})
        token = request.cookies.get(COOKIE)
        if not token:
            token = secrets.token_urlsafe(32)
            response.set_cookie(COOKIE, token, max_age=365 * 86400, httponly=True,
                                secure=request.url.scheme == "https", samesite="strict")
        # 浏览器和 App 使用不同的令牌空间，保留旧版 Cookie 的关联。
        return sha256(token.encode()).hexdigest()

    def lookup(db, owner, mid):
        row = db.execute("SELECT * FROM album_entries WHERE id=? AND owner=?", (mid, owner)).fetchone()
        if row is None:
            raise HTTPException(404, "找不到这条记忆")
        return row

    @app.get("/api/memories")
    def album(owner: str = Depends(device)) -> list[Memory]:
        """浏览器首次访问建立匿名相册。App 每次携带同一 Bearer 令牌。"""
        with closing(connect()) as db:
            rows = db.execute("SELECT * FROM album_entries "
                              "WHERE owner=? ORDER BY created_at DESC", (owner,))
            return [describe(row) for row in rows]

    @app.get("/api/memories/{mid}")
    def detail(mid: str, owner: str = Depends(device)) -> Memory:
        with closing(connect()) as db:
            return describe(lookup(db, owner, mid))

    @app.post("/api/memories", status_code=201, responses={200: {"model": Memory}, 409: {"description": "重试内容不一致"}})
    def save(response: Response, audio: UploadFile, photo: UploadFile | None = None,
             language: Annotated[Language, Form()] = "yue",
             parent_id: Annotated[str | None, Form()] = None,
             voice_only: Annotated[bool, Form()] = False,
             key: Annotated[UUID | None, Header(alias="Idempotency-Key")] = None,
             owner: str = Depends(device)) -> Memory:
        """提交图音。纯录音传 voice_only=true；重录传 parent_id，保留旧版。"""
        if sum((photo is not None, bool(parent_id), voice_only)) != 1:
            raise HTTPException(422, "请选择照片、原记录编号或纯录音中的一种")
        if parent_id:
            with closing(connect()) as db:
                parent = lookup(db, owner, parent_id)
        mid = uuid4().hex
        folder = data / mid
        folder.mkdir()
        try:
            photo_type = ""
            if photo is not None:
                photo_type = prepare_photo(photo, folder)
            elif parent_id and parent["photo_type"]:
                photo_type = parent["photo_type"]
                for name in ("photo", "preview"):
                    source = data / parent["id"] / name
                    if not source.is_file():
                        raise HTTPException(404, "原照片缺失")
                    shutil.copyfile(source, folder / name)
            audio_type, duration = prepare_audio(audio, folder)
            now = datetime.now(timezone.utc).isoformat()
            if key:
                hashes = [language, parent_id or ""]
                for name in (("photo", "audio") if photo_type else ("audio",)):
                    with (folder / name).open("rb") as stream:
                        hashes.append(file_digest(stream, "sha256").hexdigest())
                digest = ":".join(hashes)
            with closing(connect()) as db, db:
                if key:
                    # 序列化同一请求的并发重试，避免重复写入两组图音。
                    db.execute("BEGIN IMMEDIATE")
                    old = db.execute("SELECT * FROM uploads WHERE owner=? AND request_id=?",
                                     (owner, str(key))).fetchone()
                    if old:
                        if old["digest"] != digest:
                            raise HTTPException(409, "这次保存的照片或录音已改变，请使用新的请求编号")
                        shutil.rmtree(folder)
                        response.status_code = 200
                        return describe(lookup(db, owner, old["memory_id"]))
                db.execute("INSERT INTO memories VALUES(?,?,?,?,?,?)",
                           (mid, owner, now, photo_type, audio_type, duration))
                db.execute("INSERT INTO transcripts(memory_id,language,status,parent_id) VALUES(?,?,'pending',?)",
                           (mid, language, parent_id))
                if key:
                    db.execute("INSERT INTO uploads VALUES(?,?,?,?)", (owner, str(key), digest, mid))
                result = describe(lookup(db, owner, mid))
        except Exception:
            shutil.rmtree(folder, ignore_errors=True)
            raise
        worker.wake.set()
        return result

    @app.post("/api/memories/{mid}/transcribe", status_code=202)
    def retry(mid: str, language: Language | None = None, owner: str = Depends(device)) -> Memory:
        """重试转写，保留已有人工校对。任务进行中重复点击不会重复排队。"""
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = lookup(db, owner, mid)
            if row["status"] in ("pending", "processing"):
                return describe(row)
            db.execute("""INSERT INTO transcripts(memory_id,language,status) VALUES(?,?,'pending')
                ON CONFLICT(memory_id) DO UPDATE SET status='pending', language=excluded.language, error=NULL""",
                       (mid, language or row["language"] or "yue"))
            result = describe(lookup(db, owner, mid))
        worker.wake.set()
        return result

    @app.patch("/api/memories/{mid}/transcript")
    def correct(mid: str, body: Correction, owner: str = Depends(device)) -> Memory:
        """只校对文字，不修改原声和机器原稿。"""
        with closing(connect()) as db, db:
            lookup(db, owner, mid)
            db.execute("""INSERT INTO transcripts(memory_id,language,status,correction)
                          VALUES(?, 'yue', 'not_requested', ?)
                          ON CONFLICT(memory_id) DO UPDATE SET correction=excluded.correction""",
                       (mid, body.text))
            return describe(lookup(db, owner, mid))

    @app.get("/api/memories/{mid}/{kind}", response_class=FileResponse)
    def media(mid: str, kind: Literal["photo", "preview", "audio"], owner: str = Depends(device)):
        with closing(connect()) as db:
            row = lookup(db, owner, mid)
        path = data / row["id"] / kind
        if not path.is_file():
            raise HTTPException(404, "素材文件缺失")
        mime = "image/jpeg" if kind == "preview" else row[kind + "_type"]
        return FileResponse(path, media_type=mime, headers={
            "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})

    videos.register(app, device)
    app.mount("/", StaticFiles(directory=BASE / "web", html=True), name="web")
    return app


app = create_app(Path(os.environ.get("YUJI_DATA", BASE / "data")))
