"""Integration checks for /api/videos using an isolated album."""
from io import BytesIO
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic, sleep
import unittest
from unittest.mock import patch

import av
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.test_album import pair
from backend.videos import captions


def engine(*args):
    return {"success": True, "text": "自动字幕"}


class VideoTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.app = create_app(self.root, engine)
        self.client = TestClient(self.app)
        self.auth = self.login()
        self.client.headers.update(self.auth)
        self.ids = [self.client.post("/api/memories", files=pair(n)).json()["id"] for n in (1, 5)]

    def login(self):
        return {"Authorization": "Bearer " + self.client.post("/api/session").json()["token"]}

    def start(self, ids, **kwargs):
        return self.client.post("/api/videos", json={"memory_ids": ids}, **kwargs)

    def wait(self, c, vid, status="done"):
        deadline = monotonic() + 20
        while monotonic() < deadline:
            job = c.get("/api/videos/" + vid).json()
            if job["status"] in ("done", "failed"):
                self.assertEqual(job["status"], status, job)
                return job
            sleep(0.05)
        self.fail("成片超时")

    def test_real_mp4_order_audio_and_album_isolation(self):
        other = self.login()
        ids = self.ids[::-1]
        self.assertEqual(self.start(ids, headers=other).status_code, 404)
        result = self.start(ids)
        self.assertEqual(result.status_code, 202)
        vid = result.json()["id"]
        self.assertEqual(self.start(ids).json()["id"], vid)
        path = "/api/videos/" + vid
        self.assertEqual(self.client.get(path + "/file.mp4").status_code, 409)
        # A new process can pick up a persisted job and wait for transcription.
        with TestClient(create_app(self.root, engine), headers=self.auth) as c:
            job = self.wait(c, vid)
            self.assertEqual(job["memory_ids"], ids)
            self.assertEqual(job["duration_ms"], 600)
            self.assertEqual(c.get("/api/videos").json(), [job])
            url = job["video_url"]
            self.assertEqual(c.get("/api/videos", headers=other).json(), [])
            self.assertEqual(c.get(path, headers=other).status_code, 404)
            self.assertEqual(c.get(url, headers=other).status_code, 404)
            movie = c.get(url)
            self.assertEqual(movie.headers["content-type"], "video/mp4")
            part = c.get(url, headers={"Range": "bytes=0-31"})
            self.assertEqual(part.status_code, 206)
            self.assertEqual(part.content, movie.content[:32])
            with av.open(BytesIO(movie.content)) as src:
                self.assertEqual(src.streams.video[0].name, "h264")
                self.assertEqual(src.streams.audio[0].name, "aac")
                self.assertAlmostEqual(src.duration / 1e6, .6, delta=.08)
                frames = list(src.decode(video=0))
                self.assertEqual(frames[0].to_image().size, (720, 1280))
                self.assertGreater(frames[0].to_image().getpixel((360, 640))[0], 160)
                self.assertLess(frames[-1].to_image().getpixel((360, 640))[0], 80)
            with av.open(BytesIO(movie.content)) as src:
                self.assertGreater(sum(f.samples for f in src.decode(audio=0)), 25000)

    def test_reject_invalid_selections(self):
        a, b = self.ids
        audio = self.client.post("/api/memories", files={"audio": pair(1)["audio"]},
                                 data={"voice_only": "true"}).json()["id"]
        for ids in ([], [a], [b, b], [a, audio], [str(i) for i in range(21)]):
            self.assertEqual(self.start(ids).status_code, 422)
        self.assertEqual(self.start([a, "../missing"]).status_code, 404)
        db = sqlite3.connect(self.root / "memories.sqlite3")
        with db:
            db.execute("UPDATE memories SET duration_ms=600000 WHERE id=?", (a,))
        db.close()
        self.assertEqual(self.start([a, b]).status_code, 422)
        self.assertEqual(self.client.get("/api/videos").json(), [])

    def test_wait_for_asr_and_use_corrections(self):
        gate = Event()
        captured = []

        def slow(*args):
            gate.wait(5)
            return engine()

        def capture(board, output):
            captured.extend(json.loads(board.read_text(encoding="utf-8"))["scenes"])
            output.write_bytes(b"test")

        self.client.patch("/api/memories/" + self.ids[0] + "/transcript", json={"text": "手动校对"})
        vid = self.start(self.ids).json()["id"]
        with patch("backend.videos.render_video", capture), TestClient(
                create_app(self.root, slow), headers=self.auth) as c:
            self.assertEqual(c.get("/api/videos/" + vid).json()["status"], "pending")
            gate.set()
            self.wait(c, vid)
        self.assertEqual([s["subtitle"] for s in captured], ["手动校对", "自动字幕"])
        self.assertEqual([s["start"] for s in captured], [0, .1])
        self.assertEqual([s["end"] for s in captured], [.1, .6])

    def test_failed_render_can_retry_and_does_not_damage_audio(self):
        vid = self.start(self.ids).json()["id"]
        with patch("backend.videos.render_video", side_effect=ValueError("private path")), \
                self.assertLogs(level="ERROR"), TestClient(self.app, headers=self.auth) as c:
            job = self.wait(c, vid, "failed")
            self.assertIsNone(job["video_url"])
            self.assertNotIn("private path", job["error"])
            self.assertEqual(c.get("/api/memories/" + self.ids[0] + "/audio").content, pair(1)["audio"][1])
        self.assertNotEqual(self.start(self.ids).json()["id"], vid)

    def test_caption_timing_and_silent_fallback(self):
        self.assertEqual(captions("", 8000, 12000), [])
        text = "还记得那天在湖边吗？太阳刚出来，水面上只有我们这条小船。"
        cues = captions(text, 8000, 15000)
        self.assertEqual(cues[0]["text"], "还记得那天在湖边吗？")
        self.assertEqual("".join(c["text"] for c in cues), text)
        self.assertEqual(cues[0]["start"], 8)
        self.assertEqual(cues[-1]["end"], 15)
        for first, second in zip(cues, cues[1:]):
            self.assertEqual(first["end"], second["start"])
