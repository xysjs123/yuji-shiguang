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
    <view v-if="reviewItem" class="review">
      <text class="heading">确认配图 {{ reviewIndex + 1 }} / {{ selected.length }}</text>
      <image class="review-photo" v-if="reviewPhoto && reviewPhoto.src" :src="reviewPhoto.src" mode="aspectFit" />
      <text v-else class="hint">照片预览暂不可用，请换图。</text>
      <text class="hint" v-if="reviewItem.transcript && reviewItem.transcript.text">{{ reviewItem.transcript.text }}</text>
      <button :disabled="!!busy" @click="listen">试听原声</button>
      <button class="primary review-button" :disabled="!!busy || !reviewPhoto || !reviewPhoto.src"
        @click="confirmPhoto">配对正确，下一段</button>
      <button class="review-button" :disabled="!!busy" @click="choosing = !choosing">配错了，换张图</button>
      <view v-if="choosing" class="grid">
        <view v-for="photo in photos" :key="photo.id" class="tile" @click="choosePhoto(photo.id)">
          <image v-if="photo.src" :src="photo.src" mode="aspectFill" />
        </view>
      </view>
      <button class="review-cancel" size="mini" @click="cancelReview">返回选择</button>
    </view>
    <view v-else-if="photos.length >= 2">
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
      <view class="line">
        <text>转场效果</text>
        <picker :range="transitionOptions" range-key="label" :value="transitionIndex"
          :disabled="!!busy" @change="transitionIndex = Number($event.detail.value)">
          <text>{{ transitionOptions[transitionIndex].label }} ▾</text>
        </picker>
      </view>
      <button class="primary" :disabled="!!busy || selected.length < 2 || total > 600000"
        @click="reviewDone ? generate() : beginReview()">{{ total > 600000 ? '超过 10 分钟，请减少照片' : reviewDone ? '生成视频' : '逐段确认配图' }}</button>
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
    return {
      reviewIndex: -1, reviewPhotos: [], choosing: false, reviewDone: false,
      transitionIndex: 0,
      transitionOptions: [
        { label: '简约 · 淡出淡入', value: 'fade' },
        { label: '动感 · 滑动入场', value: 'slide' }
      ],
      photos: [], selected: [], works: [], source: '', error: '', busy: '',
      loaded: false, active: true, pollTimer: null }
  },
  computed: {
    reviewItem() {
      return this.photos.find(photo => photo.id === this.selected[this.reviewIndex])
    },
    reviewPhoto() {
      return this.photos.find(photo => photo.id === this.reviewPhotos[this.reviewIndex])
    },
    total() {
      return this.photos.reduce((sum, p) => sum + (this.selected.includes(p.id) ? p.duration_ms : 0), 0)
    }
  },
  onLoad() { this.load() },
  onUnload() {
    this.active = false
    clearTimeout(this.pollTimer)
    this.stopAudio()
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
      this.cancelReview()
      this.selected = this.selected.length ? [] : this.photos.slice(-20).map(p => p.id)
    },
    toggle(id) {
      if (this.busy) return
      this.cancelReview()
      if (this.selected.includes(id)) this.selected = this.selected.filter(x => x !== id)
      else if (this.selected.length < 20) this.selected.push(id)
      else uni.showToast({ title: '每次最多选 20 张', icon: 'none' })
    },
    beginReview() {
      if (this.busy || this.selected.length < 2 || this.total > 600000) return
      this.reviewPhotos = [...this.selected]
      this.reviewIndex = 0
      this.reviewDone = false
      uni.pageScrollTo({ scrollTop: 0 })
    },
    cancelReview() {
      this.stopAudio()
      this.reviewIndex = -1
      this.reviewDone = false
      this.choosing = false
      this.reviewPhotos = []
    },
    choosePhoto(id) {
      if (this.busy) return
      this.reviewPhotos.splice(this.reviewIndex, 1, id)
      this.choosing = false
    },
    confirmPhoto() {
      if (this.busy || !this.reviewPhoto || !this.reviewPhoto.src) return
      this.stopAudio()
      this.choosing = false
      if (this.reviewIndex + 1 === this.selected.length) {
        this.reviewIndex = -1
        this.reviewDone = true
      } else {
        this.reviewIndex += 1
      }
    },
    stopAudio() {
      if (this.reviewAudio) {
        this.reviewAudio.destroy()
        this.reviewAudio = null
      }
    },
    async listen() {
      const index = this.reviewIndex
      const item = this.reviewItem
      if (!item || this.busy) return
      this.stopAudio()
      this.busy = '正在读取原声…'
      try {
        const path = await downloadMedia(item.audio_url)
        if (!this.active || this.reviewIndex !== index) return
        this.reviewAudio = uni.createInnerAudioContext()
        this.reviewAudio.src = path
        this.reviewAudio.onError(() => { this.error = '原声播放失败，请重试' })
        this.reviewAudio.play()
      } catch (err) { this.fail(err) }
      finally { this.busy = '' }
    },
    async generate() {
      if (this.busy || !this.reviewDone || this.selected.length < 2 || this.total > 600000) return
      this.source = ''
      this.error = ''
      this.busy = '正在提交…'
      uni.pageScrollTo({ scrollTop: 0 })
      try { this.track(await createVideo(this.selected, this.transitionOptions[this.transitionIndex].value, this.reviewPhotos)) } catch (err) { this.fail(err) }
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
.review-photo { display: block; width: 100%; height: 46vh; background: #dbe7db; }
.review-button { min-height: 96rpx; margin: 20rpx 0; font-weight: bold; }
.review-cancel { margin-top: 20rpx; }
</style>
