"""Single-process, persistent ASR queue. SQLite is the source of pending work."""
from contextlib import closing
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
import wave

from .worker import QueueWorker

log = logging.getLogger(__name__)


def recognize(path: Path, language: str, duration_ms: int):
    """B's model handles short clips. Split longer input without modifying the original."""
    from ai.asr_service import transcribe
    from ai.prepare_audio import prepare_audio

    if duration_ms <= 30000:
        return transcribe(path, language)
    with TemporaryDirectory() as tmp:
        wav = prepare_audio(path, tmp)
        clip = Path(tmp) / "segment.wav"
        texts = []
        with wave.open(str(wav), "rb") as source:
            while frames := source.readframes(25 * source.getframerate()):
                if not any(frames):
                    continue
                with wave.open(str(clip), "wb") as out:
                    out.setparams(source.getparams())
                    out.writeframes(frames)
                result = transcribe(clip, language)
                if not result["success"]:
                    return result
                texts.append(result["text"])
        return {"success": bool(texts), "text": "\n".join(texts), "error": "录音为静音"}


class Transcriber(QueueWorker):
    def __init__(self, connect, data, recognize_fn):
        super().__init__(connect, data, "yuji-asr")
        self.recognize = recognize_fn

    def recover(self, db):
        db.execute("UPDATE transcripts SET status='pending' WHERE status='processing'")

    def process_one(self):
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            job = db.execute("""
                SELECT m.id, m.duration_ms, t.language
                FROM transcripts t JOIN memories m ON m.id=t.memory_id
                WHERE t.status='pending' ORDER BY t.rowid LIMIT 1
            """).fetchone()
            if not job:
                return False
            mid = job["id"]
            db.execute("UPDATE transcripts SET status='processing' WHERE memory_id=?", (mid,))

        # Never hold the database lock while decoding audio or loading the model.
        try:
            result = self.recognize(self.data / mid / "audio", job["language"], job["duration_ms"])
            text = result["text"].strip() if result["success"] else ""
            error = None if text else result.get("error") or "未识别到文字"
        except (ImportError, ModuleNotFoundError):
            text, error = "", "未安装语音识别依赖，请检查后端环境"
        except Exception as exc:
            log.warning("转写失败 %s %s", mid, type(exc).__name__)
            text, error = "", "转写失败，请检查模型或录音后重试"
        with closing(self.connect()) as db, db:
            db.execute("""UPDATE transcripts SET status=?, machine_text=?, error=?
                          WHERE memory_id=? AND status='processing'""",
                       ("done" if text else "failed", text, error, mid))
        return True
