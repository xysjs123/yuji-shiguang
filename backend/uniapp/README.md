# A 的手机端接入指南

## 先在 OPPO 上连通后端

1. 在连接手机的 Windows 电脑上按[根目录说明](../../README.md)启动后端并安装模型。浏览器打开 [健康检查](http://127.0.0.1:8765/api/health)，应显示 `{"status":"ok"}`。GitHub 只托管代码，拉取代码不会自动启动服务。
2. 安装 [Android SDK Platform Tools](https://developer.android.com/tools/releases/platform-tools)，手机开启 USB 调试，连接数据线并确认授权。在工具目录运行以下命令。第一条应显示一台状态为 `device` 的设备。

```powershell
.\adb.exe devices
.\adb.exe reverse tcp:8765 tcp:8765
```

3. 手机浏览器访问 `http://127.0.0.1:8765/api/health`，再打开 `http://127.0.0.1:8765/`。只有设置了 [USB 端口转发](https://developer.android.com/develop/ui/views/layout/webapps/access-local-server) 后，手机的这个地址才会指向电脑。重连后若访问失败，再执行一次转发。调试包若拒绝 HTTP，请使用受信任的 HTTPS 服务或只在调试构建中允许本机地址。

## 接入 uni-app（Android App 端）

复制 [album.js](album.js) 到项目的 `common/album.js`。录音优先使用 MP3、M4A 或 WAV。调用录音停止事件返回的临时文件路径，等保存成功后再释放文件。原始 AAC、AMR 和 HEIC 暂不支持。App 用 `uni.uploadFile` 的 [files 多文件上传](https://uniapp.dcloud.net.cn/api/request/network-file.html)，无需自己填写 multipart 边界。

```js
import { health, saveMemory, getMemory, listMemories, downloadMedia,
         createAlbumPlayer, retryTranscript } from '@/common/album.js'

// 以下函数放在页面中。将返回值绑定到 Vue 组件的状态，捕获异常并显示提示。
const player = createAlbumPlayer()
async function save(photoPath, audioPath, uuid) {
  const item = await saveMemory({
    photo: photoPath, audio: audioPath, language: 'yue', requestId: uuid
  })
  return item  // 此时已能回听，转写可能还在排队
}
async function load() {
  await health()
  const rows = await listMemories()
  for (const row of rows) {
    if (row.preview_url) row.src = await downloadMedia(row.preview_url)
  }
  return rows
}
// 点图片时调用 player.toggle(row)，页面卸载时调用 player.destroy()。
// 转写中每隔 1~2 秒 await getMemory(row.id)，刷新 row.transcript。
// 结束、页面退出或超时就停止轮询，失败时可 await retryTranscript(row.id, 'auto')。
```

## 不依赖框架的接口约定

- 第一次 `POST /api/session` 返回 `token`。同一设备长期保留它，所有记录及媒体请求发送 `Authorization: Bearer <token>`。示例已自动处理。不要将令牌写入 URL、日志或仓库。浏览器 Cookie 与 App 相册相互独立。返回 401 时检查令牌和服务地址，不要自动新建相册。
- `POST /api/memories` 使用 multipart。必填文件 `audio`，再从以下三种方式选一种。新照片传文件 `photo`，纯语音传 `voice_only=true`，重录传已有记录的 `parent_id`。重录生成新记录，旧记录仍可回听。语言字段 `language` 默认 `yue`，也可选 `auto`。
- 建议每次保存生成 UUID，存入请求头 `Idempotency-Key`。同一次保存失败后沿用它重试。首次成功为 201，相同内容重试为 200，两次返回同一编号。复用编号却更换了内容或语言会返回 409。422 表示格式、大小或字段错误。
- `GET /api/memories` 返回记录数组。`GET /api/memories/{id}` 返回单条记录。用同一个对象的 `preview_url` 和 `audio_url` 配对，纯语音的图片地址为 null。媒体地址是相对路径，都需要鉴权。404 表示记录不存在、不可访问或文件丢失。
- `transcript.status` 从 `pending`、`processing` 进入 `done` 或 `failed`。旧版未转写记录为 `not_requested`。显示 `transcript.text`，失败时显示 `transcript.error`，播放始终使用原录音。长于 30 秒的录音按 25 秒分段识别后拼接，跨段可能断句，没有分句时间戳。
- `POST /api/memories/{id}/transcribe?language=auto` 返回 202，重复点击不会并发转写同一条。已有人工校对优先保留。用 `PATCH /api/memories/{id}/transcript` 发送 JSON `{"text":"校对后的文字"}`，用 `{"text":null}` 恢复机器原稿。校对不修改录音。

## 一键成片

更新后端后重新启动，打开 [接口文档](http://127.0.0.1:8765/docs) 查看「一键成片」。前端请用同一版本的 `frontend` 项目，首页跳转到 `pages/movie/movie.vue`。只使用当前 App 相册已上传的有声照片，直接传编号，无需传文件路径。下面的调用复用保存照片时的 Bearer 令牌。

```js
import { createVideo, getVideo, listVideos, downloadVideo } from '@/common/album.js'

async function exportMovie(orderedIds) {
  let job = await createVideo(orderedIds)
  while (['pending', 'processing'].includes(job.status)) {
    await new Promise(resolve => setTimeout(resolve, 1500))
    job = await getVideo(job.id)
  }
  if (job.status === 'failed') throw new Error(job.error)
  return downloadVideo(job.video_url) // 返回临时路径，交给 <video> 的 src
}
```

1. `POST /api/videos` 发送 JSON，例如 `{"memory_ids":["第一张记录的id","第二张记录的id"]}`。必须是 2–20 个不同的真实编号，总时长不超过 10 分钟。返回 202，响应包含 `id`、`memory_ids`、`created_at`、`duration_ms`、`status`、`video_url` 和 `error`。同一顺序的进行中任务会复用。
2. `GET /api/videos/{id}` 返回同样的字段。等待转写或排队时为 `pending`，合成中为 `processing`，成功为 `done`，失败为 `failed`。完成后修改字幕需重新生成，旧视频保留。
3. 成功后用 `downloadVideo` 下载 `GET /api/videos/{id}/file.mp4`。直接将私有链接放进播放器可能缺少令牌。未完成时取文件返回 409，跨相册或素材缺失返回 404，纯音频、重复选图或超限返回 422。
4. 退出重进时使用 `listVideos()` 查询 `GET /api/videos`，可以继续查看进度或回看已完成的作品。手机端无法连接时先检查 USB 转发，确认实际启动的是含有新接口的后端。

真机验收时，分别录制「第一张」「第二张」「第三张」。点「清空选择」，按第三、第一、第二张的顺序选图并生成，检查换图、原声和字幕。返回首页再进入，播放历史作品，点「保存到手机相册」，最后在系统相册打开 MP4。

## 验收

连续上传三组不同照片和录音。按第三、第一、第二张的顺序点听，切换时只听到当前原声。关掉 App 再打开，记录应仍存在。检查转写，改一个字后再播放，原声应不变。录音转写失败时仍能点听，恢复服务后可重试。模型下载与识别都在后端电脑上完成。
