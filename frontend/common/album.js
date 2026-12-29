// 供 uni-app Android App 使用。USB 转发后使用此地址；部署后换成自己的 HTTPS 域名。
const BASE = 'http://127.0.0.1:8765'
const storageKey = 'yuji.album.' + BASE
let creating

function call(api, options) {
  return new Promise((resolve, reject) => {
    api({
      ...options,
      timeout: 60000,
      success(res) {
        const ok = res.statusCode >= 200 && res.statusCode < 300
        if (ok && res.tempFilePath) return resolve(res.tempFilePath)
        let data = res.data
        if (typeof data === 'string') {
          try { data = JSON.parse(data) } catch { return reject(new Error('服务未返回 JSON')) }
        }
        if (ok) resolve(data)
        else reject(new Error(typeof data?.detail === 'string' ? data.detail : '请求失败 ' + res.statusCode))
      },
      fail: err => reject(new Error(err.errMsg || '连接后端失败'))
    })
  })
}

async function headers() {
  let token = uni.getStorageSync(storageKey)
  if (!token) {
    if (!creating) {
      creating = call(uni.request, {url: BASE + '/api/session', method: 'POST'})
        .then(data => {
          uni.setStorageSync(storageKey, data.token)
          return data.token
        }).finally(() => { creating = null })
    }
    token = await creating
  }
  return {Authorization: 'Bearer ' + token}
}

export const health = () => call(uni.request, {url: BASE + '/api/health'})
export const listMemories = async () => call(uni.request, {
  url: BASE + '/api/memories', header: await headers()
})
export const getMemory = async id => call(uni.request, {
  url: BASE + '/api/memories/' + encodeURIComponent(id), header: await headers()
})
export const createVideo = async (memoryIds, transition = "fade", photoIds) => call(uni.request, {
  url: BASE + '/api/videos', method: 'POST', header: await headers(),
  data: {memory_ids: memoryIds, transition, photo_ids: photoIds}
})
export const getVideo = async id => call(uni.request, {
  url: BASE + '/api/videos/' + encodeURIComponent(id), header: await headers()
})
export const listVideos = async () => call(uni.request, {
  url: BASE + '/api/videos', header: await headers()
})
export async function downloadVideo(path) {
  if (!/^\/api\/videos\/[a-f0-9]{32}\/file\.mp4$/.test(path)) {
    throw new Error('无效的作品地址')
  }
  return call(uni.downloadFile, {url: BASE + path, header: await headers()})
}
export const retryTranscript = async (id, language = 'yue') => call(uni.request, {
  url: BASE + '/api/memories/' + encodeURIComponent(id) + '/transcribe?language=' + encodeURIComponent(language),
  method: 'POST', header: await headers()
})

// requestId 为本次保存的 UUID。网络重试要沿用它，换素材或重新录制要换新编号。
export async function saveMemory({photo, audio, requestId, language = 'yue', parentId, voiceOnly = false}) {
  const files = [{name: 'audio', uri: audio}]
  if (photo) files.push({name: 'photo', uri: photo})
  const formData = {language}
  if (parentId) formData.parent_id = parentId
  if (voiceOnly) formData.voice_only = 'true'
  const header = await headers()
  if (requestId) header['Idempotency-Key'] = requestId
  return call(uni.uploadFile, {url: BASE + '/api/memories', header, files, formData})
}

// 组件不能统一设置请求头，先下载私有素材，再将临时路径交给 image 或播放器。
export async function downloadMedia(path) {
  if (!/^\/api\/memories\/[a-f0-9]{32}\/(preview|photo|audio)$/.test(path)) {
    throw new Error('无效的相册素材地址')
  }
  return call(uni.downloadFile, {url: BASE + path, header: await headers()})
}

export function createAlbumPlayer() {
  const player = uni.createInnerAudioContext()
  let generation = 0
  let current = ''
  return {
    async toggle(item) {
      const mine = ++generation
      if (current === item.id) {
        if (player.paused) player.play()
        else player.pause()
        return
      }
      current = ''
      player.stop()
      const path = await downloadMedia(item.audio_url)
      if (generation !== mine) return
      current = item.id
      player.src = path
      player.play()
    },
    destroy() {
      generation++
      player.destroy()
    }
  }
}
