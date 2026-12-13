"""Run from the repository root with python -m unittest backend.test_album."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic, sleep
import unittest
from uuid import uuid4
import wave

from fastapi.testclient import TestClient
from PIL import Image

from backend.main import create_app


def pair(number):
    image, sound = BytesIO(), BytesIO()
    Image.new("RGB", (32, 32), (number * 40, 120, 80)).save(image, "PNG")
    with wave.open(sound, "wb") as recording:
        recording.setparams((1, 1, 8000, 0, "NONE", ""))
        recording.writeframes(bytes((80, 180)) * (number * 400))
    return {"photo": ("image.png", image.getvalue()), "audio": ("sound.wav", sound.getvalue())}


class AlbumTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.client = TestClient(create_app(self.root))

    def wait_for(self, client, path, status):
        deadline = monotonic() + 5
        while monotonic() < deadline:
            row = client.get(path).json()
            if row["transcript"]["status"] == status:
                return row
            sleep(0.03)
        self.fail(f"未进入 {status} 状态，最后结果为 {row}")

    def test_mobile_auth_retries_and_versions(self):
        c = self.client
        token = c.post("/api/session").json()["token"]
        c.headers["Authorization"] = "Bearer " + token
        url = "/api/memories"
        headers = {"Idempotency-Key": str(uuid4())}
        first = c.post(url, files=pair(1), headers=headers)
        self.assertEqual(first.status_code, 201)
        retry = c.post(url, files=pair(1), headers=headers)
        self.assertEqual(retry.status_code, 200)
        self.assertEqual(retry.json(), first.json())
        self.assertEqual(c.post(url, files=pair(2), headers=headers).status_code, 409)
        self.assertEqual(len(c.get(url).json()), 1)
        old = first.json()
        self.assertEqual(c.get(old["audio_url"], headers={"Range": "bytes=0-9"}).content,
                         pair(1)["audio"][1][:10])
        new = c.post(url, data={"parent_id": old["id"]}, files={"audio":pair(2)["audio"]}).json()
        self.assertEqual(new["parent_id"], old["id"])
        self.assertEqual(c.get(new["photo_url"]).content, pair(1)["photo"][1])
        self.assertEqual(c.get(new["audio_url"]).content, pair(2)["audio"][1])
        self.assertEqual(c.get(old["audio_url"]).content, pair(1)["audio"][1])
        other = TestClient(create_app(self.root))
        other.headers["Authorization"] = "Bearer " + other.post("/api/session").json()["token"]
        path = url + "/" + old["id"]
        self.assertEqual(other.get(path).status_code, 404)
        self.assertEqual(other.get(old["audio_url"]).status_code, 404)
        self.assertEqual(other.post(path + "/transcribe").status_code, 404)
        self.assertEqual(other.patch(path + "/transcript", json={"text":"改字"}).status_code, 404)
        self.assertEqual(other.post(url, data={"parent_id":old["id"]}, files={"audio":pair(1)["audio"]}).status_code, 404)
        self.assertEqual(other.get(url, headers={"Authorization":"Bearer invalid"}).status_code, 401)

    def test_async_failure_retry_and_correction(self):
        release = Event()
        calls = []

        def engine(path, language, duration):
            calls.append((path.read_bytes(), language, duration))
            if len(calls) == 1:
                release.wait(3)
                raise RuntimeError("模拟模型不可用")
            return {"success":True, "text":"识别原稿"}

        with TestClient(create_app(self.root, engine)) as c:
            saved = c.post("/api/memories", files=pair(1)).json()
            path = "/api/memories/" + saved["id"]
            self.wait_for(c, path, "processing")
            self.assertEqual(c.get(saved["audio_url"]).content, pair(1)["audio"][1])
            self.assertEqual(c.post(path + "/transcribe").json()["transcript"]["status"], "processing")
            release.set()
            self.wait_for(c, path, "failed")
            self.assertEqual(c.post(path + "/transcribe?language=auto").status_code, 202)
            self.wait_for(c, path, "done")
            self.assertEqual(calls, [(pair(1)["audio"][1], lang, 100) for lang in ("yue", "auto")])
            fixed = c.patch(path + "/transcript", json={"text":"校对后"}).json()["transcript"]
            self.assertEqual((fixed["text"], fixed["machine_text"]), ("校对后", "识别原稿"))
            self.assertEqual(c.get(saved["audio_url"]).content, pair(1)["audio"][1])
            self.assertEqual(c.patch(path + "/transcript", json={"text":None}).json()["transcript"]["text"], "识别原稿")

    def test_pending_audio_only_survives_restart(self):
        audio = {"audio":pair(1)["audio"]}
        self.assertEqual(self.client.post("/api/memories", files=audio).status_code, 422)
        saved = self.client.post("/api/memories", files=audio, data={"voice_only":"true"}).json()
        self.assertIsNone(saved["photo_url"])
        with TestClient(create_app(self.root, lambda *_: {"success":True, "text":"重启补转"})) as c:
            c.cookies.update(self.client.cookies)
            row = self.wait_for(c, "/api/memories/" + saved["id"], "done")
            self.assertEqual(row["transcript"]["text"], "重启补转")

    def test_reopen_shuffle_and_isolation(self):
        rows = {}
        for n in range(1, 6):
            result = self.client.post("/api/memories", files=pair(n))
            self.assertEqual(result.status_code, 201, result.text)
            rows[n] = result.json()
        reopened = TestClient(create_app(self.root))
        reopened.cookies.update(self.client.cookies)
        other = TestClient(create_app(self.root))
        self.assertEqual(other.get("/api/memories").json(), [])
        self.assertEqual(len(reopened.get("/api/memories").json()), 5)
        for n in [4, 2, 5, 1, 3]:
            row = rows[n]
            for kind, (_, expected) in pair(n).items():
                url = row[kind + "_url"]
                self.assertEqual(reopened.get(url).content, expected)
                self.assertEqual(other.get(url).status_code, 404)
            self.assertEqual(row["duration_ms"], n * 100)

    def test_invalid_pair_leaves_no_record_or_file(self):
        for key in ["photo", "audio"]:
            files = pair(1)
            files[key] = ("empty", b"invalid")
            self.assertEqual(self.client.post("/api/memories", files=files).status_code, 422)
        self.assertEqual(self.client.get("/api/memories").json(), [])
        self.assertFalse(any(path.is_dir() for path in self.root.iterdir()))
