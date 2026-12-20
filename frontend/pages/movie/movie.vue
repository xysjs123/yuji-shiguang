<template>
  <view class="movie">
    <text class="heading">把往事连成一部短片</text>
    <text class="hint">按编号依次播放照片和原声，自动配上已有字幕。</text>
    <view v-if="error" class="notice">
      <text>{{ error }}</text>
      <button size="mini" @click="load">刷新</button>
    </view>
    <view v-if="source" class="result">
      <video :src="source" controls object-fit="contain" @error="playError"></video>
      <button class="primary" @click="save">保存到手机相册</button>
    </view>
    <text v-if="busy" class="status">{{ busy }}</text>
    <view v-if="loaded && photos.length < 2" class="hint">请先在首页保存至少两张有声照片。</view>
    <view v-if="photos.length >= 2">
      <view class="line">
        <text>已选 {{ selected.length }} 张 · {{ duration(total) }}</text>
        <button size="mini" @click="reset">{{ selected.length ? '清空选择' : '按时间选择' }}</button>
      </view>
      <text class="hint">点照片可取消或追加到末尾。选 2–20 张，总长不超过 10 分钟。</text>
      <view class="grid">
        <view v-for="photo in photos" :key="photo.id" class="tile" @click="toggle(photo.id)">
          <image v-if="photo.src" :src="photo.src" mode="aspectFill"></image>
          <text v-else class="missing">{{ photo.created_at.slice(0, 10) }}</text>
          <text class="number" :class="{ chosen: selected.includes(photo.id) }">
            {{ selected.indexOf(photo.id) + 1 || '＋' }}
          </text>
          <text class="length">{{ duration(photo.duration_ms) }}</text>
        </view>
      </view>
      <button class="primary" :disabled="!!busy || selected.length < 2 || total > 600000"
        @click="generate">{{ total > 600000 ? '超过 10 分钟，请减少照片' : '生成视频' }}</button>
    </view>
    <view v-if="works.length" class="history">
      <text class="heading">我的作品</text>
      <view v-for="item in works" :key="item.id" class="line">
        <text>{{ dateLabel(item.created_at) }} · {{ item.memory_ids.length }} 张 · {{ duration(item.duration_ms) }}</text>
        <button size="mini" :disabled="!!busy" @click="preview(item)">播放</button>
      </view>
    </view>
  </view>
</template>

<script>
import { listMemories, downloadMedia, createVideo, getVideo, listVideos, downloadVideo } from '@/common/album.js'

export default {
  data() {
    return { photos: [], selected: [], works: [], source: '', error: '', busy: '',
      loaded: false, active: true, pollTimer: null }
  },
  computed: {
    total() {
      return this.photos.reduce((sum, p) => sum + (this.selected.includes(p.id) ? p.duration_ms : 0), 0)
    }
  },
  onLoad() { this.load() },
  onUnload() {
    this.active = false
    clearTimeout(this.pollTimer)
  },
  methods: {
    duration(ms) {
      const s = Math.ceil(ms / 1000)
      return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0')
    },
    dateLabel(date) {
      const d = new Date(date)
      return (d.getMonth() + 1) + '月' + d.getDate() + '日 ' + d.getHours() + ':' + String(d.getMinutes()).padStart(2, '0')
    },
    fail(err) {
      this.busy = ''
      this.error = err.message || '连接失败，请刷新查看作品'
    },
    async load() {
      if (this.busy) return
      this.busy = '正在读取相册…'
      this.error = ''
      try {
        const [rows, jobs] = await Promise.all([listMemories(), listVideos()])
        if (!this.active) return
        this.works = jobs.filter(j => j.status === 'done')
        this.photos = rows.filter(p => p.preview_url).reverse()
        if (!this.loaded) this.reset()
        this.loaded = true
        this.busy = ''
        const running = jobs.find(j => ['pending', 'processing'].includes(j.status))
        if (running) this.track(running)
        for (const photo of this.photos) {
          if (!this.active) break
          try { photo.src = await downloadMedia(photo.preview_url) } catch (_) { /* 日期仍可见 */ }
        }
      } catch (err) { this.fail(err) }
    },
    reset() {
      if (this.loaded && this.busy) return
      this.selected = this.selected.length ? [] : this.photos.slice(-20).map(p => p.id)
    },
    toggle(id) {
      if (this.busy) return
      if (this.selected.includes(id)) this.selected = this.selected.filter(x => x !== id)
      else if (this.selected.length < 20) this.selected.push(id)
      else uni.showToast({ title: '每次最多选 20 张', icon: 'none' })
    },
    async generate() {
      if (this.busy || this.selected.length < 2 || this.total > 600000) return
      this.source = ''
      this.error = ''
      this.busy = '正在提交…'
      uni.pageScrollTo({ scrollTop: 0 })
      try { this.track(await createVideo(this.selected)) } catch (err) { this.fail(err) }
    },
    track(job) {
      if (!this.active) return
      if (job.status === 'failed') return this.fail(new Error(job.error))
      if (job.status === 'done') {
        this.works = [job, ...this.works.filter(v => v.id !== job.id)]
        this.busy = ''
        return this.preview(job)
      }
      this.busy = job.status === 'pending' ? '等待转写或排队中…' : '正在合成视频，可稍后回来查看…'
      this.pollTimer = setTimeout(async () => {
        try { this.track(await getVideo(job.id)) } catch (err) { this.fail(err) }
      }, 1500)
    },
    async preview(item) {
      if (this.busy) return
      this.source = ''
      this.error = ''
      this.busy = '正在下载作品…'
      uni.pageScrollTo({ scrollTop: 0 })
      try {
        this.source = await downloadVideo(item.video_url)
        this.busy = ''
      } catch (err) { this.fail(err) }
    },
    playError() {
      this.error = '视频播放失败，可尝试保存到系统相册查看'
    },
    save() {
      uni.saveVideoToPhotosAlbum({
        filePath: this.source,
        success: () => uni.showToast({ title: '已保存到相册' }),
        fail: () => uni.showToast({ title: '保存失败，请检查相册权限', icon: 'none' })
      })
    }
  }
}
</script>

<style scoped>
.movie { min-height: 100vh; box-sizing: border-box; padding: 44rpx 36rpx 90rpx; background: #f6f2e9; color: #34584d; }
.heading { display: block; font: bold 42rpx/1.6 "KaiTi", serif; }
.hint, .status { display: block; font-size: 27rpx; line-height: 1.6; color: #52786a; margin: 12rpx 0 28rpx; }
.status, .notice { background: #e4ede2; padding: 24rpx; margin-bottom: 20rpx; }
.notice { color: #923e29; background: #f6dfcd; }
.line, .notice { display: flex; align-items: center; justify-content: space-between; font-size: 28rpx; }
.line { padding: 20rpx 0; border-bottom: 1px solid #d4dacd; }
button { margin: 0; color: #34584d; background: #dbe7db; }
.primary { background: #34584d; color: white; margin: 24rpx 0 40rpx; }
.primary[disabled] { background: #dbe7db; color: #52786a; }
.grid { display: flex; flex-wrap: wrap; justify-content: flex-start; }
.tile { width: 214rpx; height: 234rpx; margin: 6rpx; position: relative; background: #dbe7db; border-radius: 12rpx; overflow: hidden; }
.missing { display: block; font-size: 24rpx; text-align: center; line-height: 234rpx; }
image { width: 100%; height: 100%; }
.number, .length { position: absolute; color: white; background: rgba(0,0,0,.56); font-size: 25rpx; }
.number { top: 10rpx; left: 10rpx; border: 2px solid white; border-radius: 50%; width: 48rpx; line-height: 48rpx; text-align: center; }
.chosen { background: #346354; }
.length { bottom: 8rpx; right: 8rpx; padding: 4rpx 10rpx; border-radius: 8rpx; }
video { display: block; background: #101a15; width: 100%; height: 54vh; }
</style>
