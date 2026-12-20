# 语记时光
本项目「语记时光」是一款专为中年人设计、以方言语音为核心、图片为辅助、零打字门槛的生活化记忆留存平台

## 有声相册和粤语转写

手机端请先看 [接入指南](backend/uniapp/README.md) 和 [uni-app 调用示例](backend/uniapp/album.js)。服务端先保存图音，立即返回记录编号，后台用 [B 的转写模块](ai/ASR.md) 识别原声。识别失败仍可回听。

在 Windows 上安装 Python 3.12 或更新版本后，双击仓库根目录的 `start-album.cmd`。首次运行需要联网安装依赖。浏览器会打开 [本机相册](http://127.0.0.1:8765/)。也可以在仓库根目录手动启动。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8765
```

### 首次安装语音模型

运行后端的电脑只需配置一次。先完成上面的依赖安装，再在仓库根目录打开一个 PowerShell 窗口运行以下命令。

```powershell
.\.venv\Scripts\python.exe -m backend.setup_model
```

脚本从 [SenseVoice 模型仓库](https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17) 下载约 239 MB 文件，校验 SHA-256 后放进 `models/sensevoice/`。无法连接 Hugging Face 时可在命令末尾加 `--mirror` 使用 hf-mirror.com，校验值相同。也可以按 [B 的说明](ai/ASR.md) 手动放入模型和词表。模型和个人素材都不会提交到 Git。缺少模型时，照片和录音仍会保存，安装后点「重新转写」即可。

空相册展示三幅示例插画和电脑合成的中文旁白。点击图片播放，再点暂停或继续，切换照片时上一段会停止。点「添加照片」后选图，现场录音或选择已有录音，选择粤语或自动识别，试听后保存。第一条保存成功后，示例会隐藏。取消不会写入素材。卡片下方会显示转写结果，可以校对。

### 给手机端的接口

本地启动后可查阅[接口文档](http://127.0.0.1:8765/docs)。浏览器用 `yuji_device` Cookie。手机 App 请创建一次匿名会话，后续统一携带 `Authorization: Bearer <token>`，详见[手机端接入指南](backend/uniapp/README.md)。

| 请求 | 用途 |
| --- | --- |
| `GET /api/health` | 测试网络和服务是否可达。 |
| `POST /api/session` | App 首次创建独立相册，保存返回的 token。 |
| `GET /api/memories` | 按保存时间倒序返回当前相册。空相册返回空数组。 |
| `POST /api/memories` | 上传照片和录音，或提交纯语音、重录版本。成功返回 201 和一条记录。 |
| `GET /api/memories/{id}` | 查询记录和转写进度。 |
| `POST /api/memories/{id}/transcribe` | 补转写或重试。 |
| `PATCH /api/memories/{id}/transcript` | 校对文字，保留原声和机器原稿。 |
| `GET /api/memories/{id}/preview` | 读取校正方向后的缩略图。 |
| `GET /api/memories/{id}/photo` | 获取原图。 |
| `GET /api/memories/{id}/audio` | 获取原录音，支持 Range 分段读取。 |

一条记录包含 `id`、`created_at`（UTC）、`duration_ms`、`preview_url`、`photo_url` 和 `audio_url`。三个 URL 都相对服务地址。用同一条记录的预览和音频地址生成卡片，按编号绑定，切勿用排序位置配对。播放只用一个播放器。换图时先停止原音，再播放新音。转写和视频导出独立于保存、回听。

照片支持 JPG、PNG、WebP（20 MiB 以内），录音支持常见 MP3、M4A、WAV、WebM 和 OGG（32 MiB 以内，最长 10 分钟）。后端保留原件，播放兼容性取决于终端。不要把未备份的个人原件只放在此原型里。

### 一键成片

在 HBuilderX 运行仓库的 `frontend` Android 项目，保存至少两张有声照片。首页点「一键成片」，确认编号后点「生成视频」。默认按保存时间从早到晚选中最近 20 张，可清空后按想要的顺序点选。离开页面后后端继续合成，回到「一键成片」可在「我的作品」播放并保存到手机相册。网页测试版和 H5 本地相册不提供这个入口。

| 请求 | 用途 |
| --- | --- |
| `POST /api/videos` | JSON 传有序的 `memory_ids`，返回 202 和任务。 |
| `GET /api/videos/{id}` | 查询排队、合成、完成或失败状态。 |
| `GET /api/videos` | 当前相册的作品和任务，最新在前。 |
| `GET /api/videos/{id}/file.mp4` | 已完成的 MP4，使用同一相册凭据，支持 Range。 |

后端复用已保存的照片、录音和转写，调用 [B 的渲染模块](ai/VIDEO.md)，每次生成 2–20 张、总长不超过 10 分钟的 720×1280 竖屏 MP4。每个镜头使用对应的完整录音，字幕优先采用开始合成时的校对结果。长字幕按字数估算分段时间，转写失败仍保留原声。合成结果保存在 `backend/data/videos/`。详见 [App 调用和验收](backend/uniapp/README.md#一键成片)。

### 验收与边界

自动测试可在虚拟环境安装 `httpx==0.29.0` 后运行 `python -m unittest backend.test_album backend.test_videos`。测试用临时目录，不会改动实际相册。

1. 用不同照片分别说出可核对的内容，保存后重启服务，在原浏览器中乱序点击，核对每张图的声音。
2. 播放中点另一张图，确认没有两段叠音。取消添加或选择损坏的音频后，刷新确认没有空记录。
3. 用另一个浏览器打开同一个原声地址，应返回 404。

这是本机联调版。请用一个 Uvicorn 进程运行，后台线程按顺序处理 SQLite 转写队列，服务重启后继续未完成任务。备份时先停服务，再整体复制 `backend/data/`。清除浏览器 Cookie 或丢失 App 令牌会失去相册入口，正式上线前需要账号与恢复机制。真机测试使用 USB 转发，不要把开发服务直接暴露到公网。
