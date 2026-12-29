
<template>
  <view class="page">

    <view class="paper-texture"></view>

    <view class="header">
      <view class="header-line"></view>
      <text class="header-caption">岁 月 留 声</text>
      <text class="brand-name">语记时光</text>
      <view class="brand-decoration">
        <view class="thin-line"></view>
        <text class="diamond">◇</text>
        <view class="thin-line"></view>
      </view>
      <text class="brand-sub">光阴不语，往事有声</text>
    </view>

    <view v-if="currentTab === 'home'" class="main">

      <view class="hero">
        <view class="landscape"></view>
        <view class="flower-branch"></view>
        <view class="hero-border"></view>

        <view class="hero-content">
          <text class="hero-small">雨 过 天 青</text>
          <text class="hero-title">一纸烟雨</text>
          <text class="hero-title second-title">半卷光阴</text>
          <view class="hero-divider"></view>
          <text class="hero-sub">以声音收藏岁月</text>
          <text class="hero-sub">以照片寄存思念</text>
        </view>

        <view class="seal">
          <text>拾</text>
          <text>忆</text>
        </view>

        <text class="hero-bottom">山水有相逢 · 岁月可回首</text>
      </view>

      <view class="section-heading">
        <view class="section-line"></view>
        <text class="section-ornament">◇</text>
        <text class="section-title">拾忆</text>
        <text class="section-ornament">◇</text>
        <view class="section-line"></view>
      </view>

      <text class="section-description">
        从一张照片开始，慢慢讲述你的故事
      </text>

      <view class="actions">

        <button
          class="action camera-card"
          @click="selectPhoto('camera')"
        >
          <view class="action-frame"></view>
          <view class="action-flower"></view>

          <view class="icon-medallion">
            <view class="camera-icon">
              <view class="camera-top"></view>
              <view class="camera-lens"></view>
            </view>
          </view>

          <text class="action-title">拍照记录</text>
          <text class="action-sub">留住此刻光阴</text>
          <text class="action-number">壹</text>
        </button>

        <button
          class="action album-card"
          @click="selectPhoto('album')"
        >
          <view class="action-frame"></view>
          <view class="action-flower"></view>

          <view class="icon-medallion">
            <view class="album-icon">
              <view class="album-sun"></view>
              <view class="album-mountain"></view>
            </view>
          </view>

          <text class="action-title">选择照片</text>
          <text class="action-sub">重温旧日时光</text>
          <text class="action-number">贰</text>
        </button>

      </view>

      <view v-if="selectedPhoto" class="selected-card">

        <view class="card-heading">
          <text class="card-title">此刻的回忆</text>
          <text class="small-seal">留声</text>
        </view>

        <view class="photo-frame">
          <image
            :src="selectedPhoto"
            class="selected-photo"
            mode="aspectFit"
            @click="previewPhoto(selectedPhoto)"
          ></image>
        </view>

        <view v-if="storyParent" class="story-guide">
          <text v-if="storyRound" class="story-step">回忆访谈 {{ storyRound }} / 2</text>
          <text class="record-hint">{{ storyQuestion }}</text>
          <view v-if="storyRound && !audioPath && !isRecording" class="button-row">
            <button class="secondary-button" :disabled="busy" @click="advanceStory(true)">跳过这题</button>
            <button class="secondary-button" :disabled="busy" @click="finishStory">结束访谈</button>
          </view>
          <button v-if="storyRound === 1 && !audioPath && !isRecording"
            class="secondary-button" :disabled="busy" @click="storyRound = 0">自由讲述</button>
        </view>
        <text v-else class="record-hint">
          这张照片背后，有着怎样的故事？
        </text>

        <input
          v-model="memoryTitle"
          class="title-input"
          placeholder="为这段回忆取个名字"
          placeholder-class="input-placeholder"
          maxlength="30"
        />

        <view v-if="isRecording" class="recording-panel">
          <view class="recording-wave">
            <view
              v-for="(height, index) in waveHeights"
              :key="index"
              class="wave-bar"
              :style="{
                height: height + 'rpx',
                animationDelay: index * 0.08 + 's'
              }"
            ></view>
          </view>

          <text class="recording-time">
            {{ formatTime(recordSeconds) }}
          </text>

          <text class="recording-text">正在聆听你的故事</text>
        </view>

        <button
          v-if="!audioPath && !isRecording"
          class="primary-button"
          :disabled="busy"
          @click="startRecording"
        >
          为这张照片录音
        </button>

        <button
          v-if="isRecording"
          class="primary-button recording-button"
          @click="stopRecording"
        >
          结束录音
        </button>

        <view v-if="audioPath && !isRecording">

          <view class="audio-ready">
            <text>◇ 这一段声音已记录</text>
            <text>{{ formatTime(recordSeconds) }}</text>
          </view>

          <button
            class="primary-button"
            @click="playAudio(audioPath)"
          >
            {{ playingPath === audioPath ? '停止试听' : '试听录音' }}
          </button>

          <view class="button-row">
            <button
              class="secondary-button"
              :disabled="busy"
              @click="resetRecording"
            >
              重新录音
            </button>

            <button
              class="secondary-button"
              :disabled="busy"
              @click="saveMemory"
            >
              {{ busy ? '正在保存' : (storyRound === 1 ? '保存并继续' : '保存回忆') }}
            </button>
          </view>

        </view>

        <button
          class="cancel-button"
          :disabled="busy || isRecording"
          @click="clearSelection"
        >
          取消本次记录
        </button>

      </view>

      <text v-if="backendState" class="section-description" style="margin-top: 24rpx">
        {{ backendState }}
      </text>
      <button v-if="backendState === '后端连接失败'" class="secondary-button" @click="loadMemories">重新连接</button>

      <view class="section-heading album-heading">
        <view class="section-line"></view>
        <text class="section-ornament">◇</text>
        <text class="section-title">岁月相册</text>
        <text class="section-ornament">◇</text>
        <view class="section-line"></view>
      </view>

      <view v-if="memories.length === 0" class="empty-card">
        <view class="lotus-art"></view>
        <text class="empty-title">静候第一段往事</text>
        <text class="empty-sub">每一张照片，都值得被温柔收藏</text>
      </view>

      <view v-else class="recent-list">
        <view
          v-for="item in memories.slice(0, 3)"
          :key="item.id"
          class="memory-card"
          @click="playMemory(item)"
        >
          <image
            :src="item.photo"
            class="memory-image"
            mode="aspectFill"
          ></image>

          <view class="memory-info">
            <text class="memory-title">{{ item.title }}</text>
            <text class="memory-date">{{ item.date }}</text>
            <text class="memory-duration">
              原声 · {{ formatTime(item.duration) }}
            </text>
          </view>

          <view class="play-circle">
            <text>
              {{ item.audio && playingPath === item.audio ? 'Ⅱ' : '▷' }}
            </text>
          </view>
        </view>

        <button
          class="text-button"
          @click="changeTab('album')"
        >
          翻阅全部回忆
        </button>
      </view>

      <button class="movie-card" @click="createMovie">
        <view class="movie-decoration"></view>

        <view class="movie-icon">
          <text>影</text>
        </view>

        <view class="movie-info">
          <text class="movie-title">一键成片</text>
          <text class="movie-sub">将零散的往事，汇成一卷光阴</text>
        </view>
      </button>

      <view class="footer">
        <text class="footer-ornament">◇ ─── ◇ ─── ◇</text>
        <text>岁月悠长，幸有回忆</text>
      </view>

    </view>

    <view v-if="currentTab === 'album'" class="main">

      <view class="inner-banner">
        <text class="inner-title">岁月相册</text>
        <text class="inner-sub">一帧一画，皆是来时的路</text>
        <text class="inner-count">
          已收藏 {{ memories.length }} 段回忆
        </text>
      </view>

      <view v-if="memories.length === 0" class="empty-card">
        <view class="lotus-art"></view>
        <text class="empty-title">相册尚未落笔</text>
        <text class="empty-sub">去收藏属于你的第一段时光吧</text>

        <button
          class="primary-button empty-button"
          @click="changeTab('home')"
        >
          开始记录
        </button>
      </view>

      <view
        v-for="item in memories"
        :key="item.id"
        class="album-memory"
      >
        <view class="album-photo-frame">
          <image
            :src="item.photo"
            class="album-photo"
            mode="aspectFill"
            @click="previewPhoto(item.photo)"
          ></image>
        </view>

        <view class="album-memory-info">
          <text class="album-memory-title">
            {{ item.title }}
          </text>

          <text class="memory-date">{{ item.date }}</text>

          <text v-if="item.remote" class="memory-date" style="display: block; white-space: pre-wrap; margin: 12rpx 0">
            {{ transcriptLabel(item) }}
          </text>
          <button v-if="item.remote && item.transcript && item.transcript.status === 'failed'"
            class="secondary-button" @click="retryMemory(item)">重新识别</button>
          <view class="album-memory-actions">
            <button
              class="secondary-button"
              @click="playMemory(item)"
            >
              {{ item.audio && playingPath === item.audio ? '停止播放' : '回听故事' }}
            </button>

            <button v-if="item.remote && item.photo" class="secondary-button"
              :disabled="busy || isRecording" @click="startStory(item)">补录故事</button>
            <button
              v-if="!item.remote"
              class="delete-button"
              @click="deleteMemory(item)"
            >
              删除
            </button>
          </view>
        </view>
      </view>

    </view>

    <view v-if="currentTab === 'mine'" class="main">

      <view class="profile-banner">
        <view class="profile-avatar">忆</view>
        <text class="profile-name">时光收藏者</text>
        <text class="profile-sub">把平凡的日子，收藏成诗</text>
      </view>

      <view class="statistics">
        <view class="stat-item">
          <text class="stat-number">{{ memories.length }}</text>
          <text class="stat-label">收藏回忆</text>
        </view>

        <view class="stat-divider"></view>

        <view class="stat-item">
          <text class="stat-number">{{ totalMinutes }}</text>
          <text class="stat-label">留声分钟</text>
        </view>
      </view>

      <view class="settings">

        <view class="setting-item" @click="changeTab('album')">
          <text class="setting-title">我的回忆</text>
          <text class="setting-arrow">›</text>
        </view>

        <view class="setting-item" @click="showPrivacy">
          <text class="setting-title">隐私与存储</text>
          <text class="setting-arrow">›</text>
        </view>

        <view class="setting-item" @click="showAbout">
          <text class="setting-title">关于语记时光</text>
          <text class="setting-arrow">›</text>
        </view>

      </view>

      <view class="footer">
        <text class="footer-ornament">◇ ─── ◇ ─── ◇</text>
        <text>愿每一段时光，都有人记得</text>
        <text class="version">语记时光 · V1.0</text>
      </view>

    </view>

    <view class="tabbar">

      <view
        class="tab"
        :class="{ active: currentTab === 'home' }"
        @click="changeTab('home')"
      >
        <view class="tab-home-icon">
          <view class="home-roof"></view>
          <view class="home-body"></view>
        </view>
        <text>首页</text>
      </view>

      <view
        class="tab"
        :class="{ active: currentTab === 'album' }"
        @click="changeTab('album')"
      >
        <view class="tab-album-icon">
          <view></view>
          <view></view>
          <view></view>
        </view>
        <text>回忆相册</text>
      </view>

      <view
        class="tab"
        :class="{ active: currentTab === 'mine' }"
        @click="changeTab('mine')"
      >
        <view class="tab-user-icon">
          <view class="user-head"></view>
          <view class="user-body"></view>
        </view>
        <text>我的</text>
      </view>

    </view>

  </view>
</template>

<script>
import { health, saveMemory as saveRemoteMemory, listMemories,
  getMemory, downloadMedia, retryTranscript } from '@/common/album.js'

let transcriptTimer = null
let playbackGeneration = 0
let pageActive = false
let loadingMemories = false

function newRequestId() {
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, c => {
    const r = Math.floor(Math.random() * 16)
    return (c === 'x' ? r : (r & 3) | 8).toString(16)
  })
}
const metaKey = 'yuji_remote_metadata_v1'

function readMeta() {
  return uni.getStorageSync(metaKey) || {}
}

function remoteItem(row, old = {}) {
  const meta = readMeta()[row.id] || {}
  const rawDate = row.created_at || row.createdAt || ''
  const date = meta.date || (rawDate ? String(rawDate).slice(0, 10) : '')
  return {
    ...old,
    id: row.id,
    remote: true,
    title: meta.title || '一段旧时光',
    date,
    duration: Number(meta.duration ?? row.duration_seconds ?? row.duration ?? 0) || 0,
    photo: old.photo || '',
    audio: old.audio || '',
    preview_url: row.preview_url,
    audio_url: row.audio_url,
    transcript: row.transcript || { status: 'not_requested' }
  }
}
let recorder = null
let webRecorder = null
let webStream = null
let player = null
let timer = null
let startedAt = 0
let audioBlob = null
let objectUrls = []

function isWeb() {
  const info = uni.getSystemInfoSync()
  return info.uniPlatform === 'web' ||
    info.uniPlatform === 'h5'
}

function openDatabase() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open('YuJiShiGuang', 1)

    request.onupgradeneeded = function () {
      const db = request.result

      if (!db.objectStoreNames.contains('memories')) {
        db.createObjectStore('memories', {
          keyPath: 'id'
        })
      }
    }

    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
}

async function databaseAction(mode, action) {
  const db = await openDatabase()

  return new Promise((resolve, reject) => {
    const transaction = db.transaction('memories', mode)
    const store = transaction.objectStore('memories')
    const request = action(store)

    transaction.oncomplete = () => {
      const result = request.result
      db.close()
      resolve(result)
    }

    transaction.onerror = () => {
      db.close()
      reject(transaction.error)
    }

    transaction.onabort = () => {
      db.close()
      reject(transaction.error)
    }
  })
}

function makeUrl(blob) {
  const url = URL.createObjectURL(blob)
  objectUrls.push(url)
  return url
}

function saveLocalFile(path) {
  return new Promise((resolve, reject) => {
    uni.saveFile({
      tempFilePath: path,
      success: res => resolve(res.savedFilePath),
      fail: reject
    })
  })
}

export default {
  data() {
    return {
      currentTab: 'home',
      selectedPhoto: '',
      storyParent: '',
      storyRound: 0,
      storySkippedFirst: false,
      memoryTitle: '',
      audioPath: '',
      isRecording: false,
      recordSeconds: 0,
      playingPath: '',
      busy: false,
      requestId: '',
      backendState: '',
      pollingTranscripts: false,
      memories: [],
      waveHeights: [
        18, 32, 48, 25, 65, 40, 78,
        48, 25, 62, 38, 52, 20
      ]
    }
  },

  computed: {
    storyQuestion() {
      if (this.storyRound === 1) return '您还记得这张照片大概是什么时候、在哪里拍的吗？'
      if (this.storyRound === 2) {
        return this.storySkippedFirst
          ? '现在看到这张照片，您最先想起的是一件什么事？'
          : '那一天有没有一件小事，或者一种感受，是您想留下来的？'
      }
      return '您想给这张照片留下一段什么故事？'
    },
    totalMinutes() {
      const seconds = this.memories.reduce(
        (sum, item) => sum + (item.duration || 0),
        0
      )

      return (seconds / 60).toFixed(1)
    }
  },

  onLoad() {
    pageActive = true
    this.loadMemories()
    if (!isWeb()) {
      transcriptTimer = setInterval(() => this.refreshTranscripts(), 2000)
    }

    if (!isWeb()) {
      recorder = uni.getRecorderManager()

      recorder.onStart(() => {
        this.beginTimer()
        this.isRecording = true
        this.busy = false
      })

      recorder.onStop(res => {
        this.finishTimer()
        this.requestId = newRequestId()
        this.audioPath = res.tempFilePath
        this.isRecording = false
        this.busy = false
      })

      recorder.onError(() => {
        this.finishTimer()
        this.isRecording = false
        this.busy = false
        this.notify('录音失败，请检查麦克风权限')
      })
    }
  },

  onUnload() {
    pageActive = false
    clearInterval(transcriptTimer)
    transcriptTimer = null
    clearInterval(timer)
    this.stopAudio()

    if (webStream) {
      webStream.getTracks().forEach(track => track.stop())
    }

    if (this.isRecording && recorder && !isWeb()) {
      recorder.stop()
    }

    if (isWeb()) {
      objectUrls.forEach(url => URL.revokeObjectURL(url))
      objectUrls = []
    }
  },

  methods: {
    notify(title) {
      uni.showToast({
        title,
        icon: 'none',
        duration: 2200
      })
    },

    changeTab(tab) {
      if (this.isRecording || this.busy) {
        this.notify('请先完成当前操作')
        return
      }

      this.stopAudio()
      this.currentTab = tab
      if (tab === 'album' && !isWeb()) this.loadMemories()

      uni.pageScrollTo({
        scrollTop: 0,
        duration: 200
      })
    },

    startStory(item) {
      if (this.busy || this.isRecording || !item.remote || !item.photo) return
      if (this.audioPath) {
        this.notify('请先保存或取消当前录音')
        return
      }
      this.clearSelection()
      this.storyParent = item.id
      this.storyRound = 1
      this.selectedPhoto = item.photo
      this.memoryTitle = item.title || ''
      this.currentTab = 'home'
      this.$nextTick(() => uni.pageScrollTo({ selector: '.selected-card', duration: 300 }))
    },

    advanceStory(skipped) {
      if (this.busy || this.isRecording) return
      if (this.storyRound !== 1) {
        this.finishStory()
        return
      }
      this.resetRecording()
      this.storySkippedFirst = skipped
      this.storyRound = 2
    },

    finishStory() {
      this.clearSelection()
      this.currentTab = 'album'
    },

    selectPhoto(source) {
      if (this.isRecording || this.busy) {
        this.notify('请先完成当前操作')
        return
      }

      uni.chooseImage({
        count: 1,
        sizeType: ['compressed'],
        sourceType: [source],

        success: res => {
          this.stopAudio()
          this.requestId = ''
          this.clearSelection()
          this.selectedPhoto = res.tempFilePaths[0]
          this.audioPath = ''
          this.memoryTitle = ''
          this.recordSeconds = 0
          audioBlob = null
          this.currentTab = 'home'

          this.$nextTick(() => {
            uni.pageScrollTo({
              selector: '.selected-card',
              duration: 350
            })
          })
        },

        fail: err => {
          if (!String(err.errMsg).includes('cancel')) {
            this.notify('未能选择照片，请重试')
          }
        }
      })
    },

    previewPhoto(path) {
      uni.previewImage({
        current: path,
        urls: [path]
      })
    },

    beginTimer() {
      clearInterval(timer)
      this.recordSeconds = 0
      startedAt = Date.now()

      timer = setInterval(() => {
        this.recordSeconds = Math.floor(
          (Date.now() - startedAt) / 1000
        )
      }, 250)
    },

    finishTimer() {
      clearInterval(timer)

      if (startedAt) {
        this.recordSeconds = Math.max(
          1,
          Math.round((Date.now() - startedAt) / 1000)
        )
      }

      startedAt = 0
    },

    formatTime(seconds) {
      const value = Math.max(0, Number(seconds) || 0)
      const minutes = Math.floor(value / 60)
      const remaining = Math.floor(value % 60)

      return String(minutes).padStart(2, '0') +
        ':' +
        String(remaining).padStart(2, '0')
    },

    async startRecording() {
      if (this.isRecording || this.busy) return

      this.stopAudio()
      this.busy = true

      if (isWeb()) {
        try {
          if (
            !navigator.mediaDevices ||
            !navigator.mediaDevices.getUserMedia ||
            typeof MediaRecorder === 'undefined'
          ) {
            throw new Error('unsupported')
          }

          webStream = await navigator.mediaDevices.getUserMedia({
            audio: true
          })

          webRecorder = new MediaRecorder(webStream)

          const chunks = []

          webRecorder.ondataavailable = event => {
            if (event.data.size > 0) {
              chunks.push(event.data)
            }
          }

          webRecorder.onstop = () => {
            audioBlob = new Blob(chunks, {
              type: webRecorder.mimeType || 'audio/webm'
            })

            this.audioPath = makeUrl(audioBlob)
            this.finishTimer()
            this.isRecording = false
            this.busy = false

            webStream.getTracks().forEach(
              track => track.stop()
            )

            webStream = null
          }

          webRecorder.onerror = () => {
            this.finishTimer()
            this.isRecording = false
            this.busy = false

            if (webStream) {
              webStream.getTracks().forEach(
                track => track.stop()
              )
            }

            this.notify('录音失败，请重新尝试')
          }

          webRecorder.start()
          this.beginTimer()
          this.isRecording = true
          this.busy = false

        } catch (error) {
          this.busy = false

          if (webStream) {
            webStream.getTracks().forEach(
              track => track.stop()
            )
            webStream = null
          }

          this.notify('请允许麦克风权限，或更换浏览器')
        }

      } else {
        try {
          recorder.start({
            duration: 600000,
            sampleRate: 16000,
            numberOfChannels: 1,
            format: 'mp3'
          })
        } catch (error) {
          this.busy = false
          this.notify('无法启动录音')
        }
      }
    },

    stopRecording() {
      if (!this.isRecording) return

      if (isWeb()) {
        if (webRecorder && webRecorder.state === 'recording') {
          webRecorder.stop()
        }
      } else if (recorder) {
        recorder.stop()
      }
    },

    playAudio(path) {
      if (!path) {
        this.notify('暂无录音')
        return
      }

      if (this.playingPath === path) {
        this.stopAudio()
        return
      }

      this.stopAudio()
      this.playingPath = path

      if (isWeb()) {
        player = new Audio(path)

        player.onended = () => {
          this.playingPath = ''
        }

        player.onerror = () => {
          this.playingPath = ''
          this.notify('音频播放失败')
        }

        player.play().catch(() => {
          this.playingPath = ''
          this.notify('无法播放录音')
        })

      } else {
        player = uni.createInnerAudioContext()
        player.src = path

        player.onEnded(() => {
          this.playingPath = ''
        })

        player.onError(() => {
          this.playingPath = ''
          this.notify('音频播放失败')
        })

        player.play()
      }
    },

    stopAudio() {
      playbackGeneration++
      if (player) {
        if (isWeb()) {
          player.pause()
        } else {
          player.stop()
          player.destroy()
        }

        player = null
      }

      this.playingPath = ''
    },

    resetRecording() {
      this.requestId = ''
      this.stopAudio()
      this.audioPath = ''
      this.recordSeconds = 0
      audioBlob = null
    },

    clearSelection() {
      if (this.isRecording || this.busy) return
      this.requestId = ''

      this.stopAudio()
      this.selectedPhoto = ''
      this.storyParent = ''
      this.storyRound = 0
      this.storySkippedFirst = false
      this.audioPath = ''
      this.memoryTitle = ''
      this.recordSeconds = 0
      audioBlob = null
    },

    async loadMemories() {
      try {
        if (isWeb()) {
          const records = await databaseAction(
            'readonly',
            store => store.getAll()
          )

          this.memories = records.map(item => ({
            id: item.id,
            title: item.title,
            date: item.date,
            duration: item.duration,
            photo: makeUrl(item.photo),
            audio: makeUrl(item.audio)
          }))

          this.memories.sort((a, b) => b.id - a.id)

        } else {
          if (loadingMemories) return
          loadingMemories = true
          const local = uni.getStorageSync('yuji_memories') || []
          try {
            await health()
            const rows = await listMemories()
            const old = new Map(this.memories.filter(m => m.remote).map(m => [m.id, m]))
            const remote = rows.map(row => remoteItem(row, old.get(row.id)))
            if (!pageActive) return
            this.memories = [...remote, ...local]
            this.backendState = '后端已连接'
            for (const item of remote) {
              if (!pageActive) break
              if (item.preview_url && !item.photo) {
                try {
                  const path = await downloadMedia(item.preview_url)
                  if (pageActive) {
                    const target = this.memories.find(m => m.id === item.id && m.remote)
                    if (target) target.photo = path
                  }
                } catch (_) { /* 单张图片失败不影响原声 */ }
              }
            }
          } catch (error) {
            this.backendState = '后端连接失败'
            if (!this.memories.length) this.memories = local
            this.notify(error.message || '无法连接后端')
          } finally {
            loadingMemories = false
          }
        }

      } catch (error) {
        this.notify('暂时无法读取本地相册')
      }
    },

    async refreshTranscripts() {
      if (!pageActive || this.pollingTranscripts) return
      const pending = this.memories.filter(m => m.remote &&
        ['pending', 'processing'].includes(m.transcript?.status))
      if (!pending.length) return
      this.pollingTranscripts = true
      try {
        for (const item of pending) {
          try {
            const row = await getMemory(item.id)
            if (!pageActive) return
            const target = this.memories.find(m => m.remote && m.id === item.id)
            if (target) target.transcript = row.transcript || target.transcript
          } catch (_) { /* 下次轮询再试 */ }
        }
      } finally {
        this.pollingTranscripts = false
      }
    },

    async retryMemory(item) {
      try {
        await retryTranscript(item.id, 'auto')
        item.transcript = { status: 'pending' }
        this.notify('已提交重新识别')
      } catch (error) {
        this.notify(error.message || '重新识别失败')
      }
    },

    transcriptLabel(item) {
      const t = item.transcript || {}
      if (t.status === 'done') return t.text || '暂无识别文字'
      if (t.status === 'failed') return '识别失败，原声仍可回听'
      if (t.status === 'pending' || t.status === 'processing') return '正在识别语音…'
      return '尚未转写'
    },

    async playMemory(item) {
      if (!item.remote || item.audio) {
        this.playAudio(item.audio)
        return
      }
      this.stopAudio()
      const mine = playbackGeneration
      try {
        const path = await downloadMedia(item.audio_url)
        if (!pageActive || mine !== playbackGeneration) return
        item.audio = path
        this.playAudio(path)
      } catch (error) {
        if (mine === playbackGeneration) this.notify(error.message || '原声下载失败')
      }
    },

    async saveMemory() {
      if (this.busy) return

      if (!this.selectedPhoto || !this.audioPath) {
        this.notify('请先选择照片并完成录音')
        return
      }

      this.stopAudio()
      this.busy = true

      const now = new Date()

      const item = {
        id: Date.now(),
        title: this.memoryTitle.trim() || '一段旧时光',
        date: now.getFullYear() + '年' +
          (now.getMonth() + 1) + '月' +
          now.getDate() + '日',
        duration: this.recordSeconds,
        photo: '',
        audio: ''
      }

      try {
        if (isWeb()) {
          const response = await fetch(this.selectedPhoto)
          const photoBlob = await response.blob()

          await databaseAction(
            'readwrite',
            store => store.put({
              ...item,
              photo: photoBlob,
              audio: audioBlob
            })
          )

          item.photo = makeUrl(photoBlob)
          item.audio = makeUrl(audioBlob)

        } else {
          if (!this.requestId) this.requestId = newRequestId()
          const row = await saveRemoteMemory({
            photo: this.storyParent ? undefined : this.selectedPhoto,
            parentId: this.storyParent || undefined,
            audio: this.audioPath,
            requestId: this.requestId,
            language: 'yue'
          })
          // 接口目前不接收标题，标题和计时信息仅保存在本机。
          try {
            const meta = readMeta()
            meta[row.id] = { title: item.title, date: item.date, duration: item.duration }
            uni.setStorageSync(metaKey, meta)
          } catch (_) {
            this.notify('原声已上传，但本机标题保存失败')
          }
          const saved = remoteItem(row)
          saved.title = item.title
          saved.date = item.date
          saved.duration = item.duration
          try {
            if (saved.preview_url) saved.photo = await downloadMedia(saved.preview_url)
          } catch (_) { saved.photo = this.selectedPhoto }
          this.memories = [saved, ...this.memories.filter(m => m.id !== saved.id)]
          this.busy = false
          if (this.storyRound === 1) this.advanceStory(false)
          else if (this.storyParent) this.finishStory()
          else this.clearSelection()
          this.backendState = '后端已连接'
          this.notify('这段时光已珍藏')
          return
        }

        this.memories.unshift(item)
        this.busy = false
        this.clearSelection()
        this.notify('这段时光已珍藏')

      } catch (error) {
        this.busy = false
        this.notify(error.message || '保存失败，请重试')
      }
    },

    deleteMemory(item) {
      if (item.remote) {
        this.notify('后端暂未提供删除接口')
        return
      }
      uni.showModal({
        title: '删除回忆',
        content: '确定删除这张照片及其录音吗？删除后无法恢复。',
        confirmColor: '#426B60',

        success: async res => {
          if (!res.confirm) return

          this.stopAudio()

          try {
            const next = this.memories.filter(
              memory => memory.id !== item.id
            )

            if (isWeb()) {
              await databaseAction(
                'readwrite',
                store => store.delete(item.id)
              )
            } else {
              uni.setStorageSync('yuji_memories', next.filter(m => !m.remote))

              uni.removeSavedFile({
                filePath: item.photo
              })

              uni.removeSavedFile({
                filePath: item.audio
              })
            }

            this.memories = next
            this.notify('已删除这段回忆')

          } catch (error) {
            this.notify('删除失败，请重试')
          }
        }
      })
    },

    createMovie() {
      if (this.isRecording || this.busy) return this.notify('请先完成当前操作')
      if (isWeb()) return this.notify('请在手机 App 中使用已上传的有声照片成片')
      this.stopAudio()
      uni.navigateTo({ url: '/pages/movie/movie' })
    },

    showPrivacy() {
      uni.showModal({
        title: '隐私与存储',
        content: isWeb()
          ? '网页版照片与录音保存在本地浏览器。清除浏览器数据可能导致回忆丢失。'
          : '新照片与原声会上传至当前连接的后端。标题保存在本机，旧版回忆仍保存在本机。请勿上传未经同意的私人素材。',
        showCancel: false,
        confirmColor: '#426B60'
      })
    },

    showAbout() {
      uni.showModal({
        title: '语记时光',
        content: '让照片有声音，让岁月有回响。用一张照片、一段原声，收藏属于自己的珍贵回忆。',
        showCancel: false,
        confirmColor: '#426B60'
      })
    }
  }
}
</script>

<style>
page {
  background: #EDF2EB;
  color: #304F46;
  font-family: "Songti SC", "SimSun", serif;
}

.page {
  position: relative;
  min-height: 100vh;
  max-width: 900px;
  margin: 0 auto;
  padding-bottom: 180rpx;
  overflow: hidden;
  background: #EDF2EB;
  box-sizing: border-box;
}

.paper-texture {
  position: absolute;
  inset: 0;
  pointer-events: none;
  opacity: .35;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='160'%3E%3Cg fill='none' stroke='%2396B5A7' stroke-width='.65' opacity='.35'%3E%3Cpath d='M0 32 L45 15 81 58 65 105 0 125 M45 15 L58 0 M81 58 L133 42 180 76 M133 42 L147 0 M65 105 L118 137 180 109 M118 137 L112 160 M0 145 L22 160'/%3E%3C/g%3E%3C/svg%3E");
}

.header {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 42rpx 36rpx 34rpx;
}

.header-line {
  position: absolute;
  top: 22rpx;
  left: 30rpx;
  right: 30rpx;
  height: 54rpx;
  border-top: 1rpx solid #9EB8AB;
  border-left: 1rpx solid #9EB8AB;
  border-right: 1rpx solid #9EB8AB;
}

.header-caption {
  font-size: 20rpx;
  letter-spacing: 8rpx;
  color: #64877A;
  margin-bottom: 14rpx;
}

.brand-name {
  font-family: "STKaiti", "KaiTi", "Songti SC", serif;
  font-size: 66rpx;
  letter-spacing: 14rpx;
  font-weight: 500;
  color: #34584D;
  padding-left: 14rpx;
}

.brand-decoration {
  display: flex;
  align-items: center;
  margin: 16rpx 0;
}

.thin-line {
  width: 80rpx;
  height: 1rpx;
  background: #9CB8AB;
}

.diamond {
  font-size: 24rpx;
  margin: 0 16rpx;
  color: #729889;
}

.brand-sub {
  font-size: 24rpx;
  color: #5B7C70;
  letter-spacing: 5rpx;
}

.main {
  position: relative;
  padding: 0 30rpx;
}

.hero {
  position: relative;
  min-height: 530rpx;
  overflow: hidden;
  background: linear-gradient(
    180deg,
    #C7DDD3 0%,
    #E3EDE4 52%,
    #D7E5DB 100%
  );
  border: 1rpx solid #91B0A1;
}

.hero-border {
  position: absolute;
  inset: 12rpx;
  border: 1rpx solid rgba(91, 132, 114, .45);
  pointer-events: none;
}

.landscape {
  position: absolute;
  inset: 0;
  background-position: center bottom;
  background-repeat: no-repeat;
  background-size: 100% 100%;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 700 540' preserveAspectRatio='none'%3E%3Cdefs%3E%3ClinearGradient id='a' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop stop-color='%237F9F91'/%3E%3Cstop offset='1' stop-color='%23D9E7DC' stop-opacity='.1'/%3E%3C/linearGradient%3E%3ClinearGradient id='b' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop stop-color='%235F8879'/%3E%3Cstop offset='1' stop-color='%23BDD4C5' stop-opacity='.3'/%3E%3C/linearGradient%3E%3C/defs%3E%3Ccircle cx='548' cy='150' r='72' fill='%23EDF3E9' opacity='.65'/%3E%3Cpath d='M0 295 L42 251 67 264 111 209 149 230 184 189 225 249 259 235 304 287 355 262 390 275 442 217 473 234 519 174 557 207 591 156 626 197 659 183 700 242 V470 H0Z' fill='%23ABC6B6' opacity='.65'/%3E%3Cpath d='M0 353 L41 296 76 320 109 270 151 308 185 286 222 333 258 317 305 371 350 345 396 359 438 300 479 319 524 256 556 290 596 245 641 283 672 271 700 311 V490 H0Z' fill='url(%23a)'/%3E%3Cpath d='M0 393 Q47 344 86 359 Q124 320 170 377 Q209 355 260 406 L310 423 H0Z M700 352 Q665 311 631 337 Q601 291 563 341 Q526 329 487 390 L443 424 H700Z' fill='url(%23b)' opacity='.65'/%3E%3Cg fill='none' stroke='%2388AC99' stroke-width='1.2' opacity='.6'%3E%3Cpath d='M0 419 Q105 407 205 419 M269 428 Q450 414 700 426 M40 450 H188 M235 463 H358 M447 448 H650 M115 480 H260 M385 487 H520'/%3E%3C/g%3E%3Cg fill='%235A7F70'%3E%3Cpath d='M452 437 Q485 445 522 436 L511 447 H466Z'/%3E%3Cpath d='M468 437 Q485 409 504 437Z' fill='%2386A99A'/%3E%3Cpath d='M520 437 L539 409' stroke='%235A7F70' stroke-width='1.8'/%3E%3C/g%3E%3Cg fill='none' stroke='%236A8E7D' stroke-width='1.5' opacity='.7'%3E%3Cpath d='M465 114 Q472 107 479 114 Q486 106 494 113 M515 95 Q521 89 527 95 Q533 89 539 95'/%3E%3C/g%3E%3Cg stroke='%237F9F91' stroke-width='1' opacity='.14'%3E%3Cpath d='M110 60 l-12 32 M185 30 l-12 32 M260 105 l-12 32 M365 45 l-12 32 M445 85 l-12 32 M590 40 l-12 32 M650 100 l-12 32 M90 180 l-12 32 M620 200 l-12 32'/%3E%3C/g%3E%3C/svg%3E");
}

.flower-branch {
  position: absolute;
  top: -10rpx;
  left: -12rpx;
  width: 250rpx;
  height: 350rpx;
  background-size: contain;
  background-repeat: no-repeat;
  pointer-events: none;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 250 350'%3E%3Cg fill='none' stroke='%236C8D79' stroke-linecap='round'%3E%3Cpath d='M-15 8 Q48 34 87 101 Q120 158 152 293' stroke-width='3'/%3E%3Cpath d='M44 47 Q101 18 158 39 M79 90 Q142 69 202 108 M112 163 Q69 186 82 239 M139 239 Q187 218 221 241' stroke-width='1.5'/%3E%3C/g%3E%3Cg fill='%238EAD99' stroke='%237B9C89' stroke-width='.7'%3E%3Cpath d='M44 47 Q4 16 6 65 Q27 80 44 47Z M70 76 Q95 34 117 51 Q119 76 70 76Z M88 105 Q42 79 45 117 Q68 138 88 105Z M112 163 Q151 117 169 143 Q170 167 112 163Z M82 220 Q39 188 43 231 Q65 250 82 220Z M148 268 Q189 236 201 258 Q183 282 148 268Z M165 90 Q190 48 211 66 Q211 90 165 90Z'/%3E%3C/g%3E%3Cg fill='%23E7EFE4' stroke='%2386A795' stroke-width='.9'%3E%3Cg transform='translate(158 39)'%3E%3Cellipse cy='-12' rx='9' ry='16'/%3E%3Cellipse cy='-12' rx='9' ry='16' transform='rotate(72)'/%3E%3Cellipse cy='-12' rx='9' ry='16' transform='rotate(144)'/%3E%3Cellipse cy='-12' rx='9' ry='16' transform='rotate(216)'/%3E%3Cellipse cy='-12' rx='9' ry='16' transform='rotate(288)'/%3E%3Ccircle r='5' fill='%237E9F8B'/%3E%3C/g%3E%3Cg transform='translate(202 108) scale(.85)'%3E%3Cellipse cy='-12' rx='9' ry='16'/%3E%3Cellipse cy='-12' rx='9' ry='16' transform='rotate(72)'/%3E%3Cellipse cy='-12' rx='9' ry='16' transform='rotate(144)'/%3E%3Cellipse cy='-12' rx='9' ry='16' transform='rotate(216)'/%3E%3Cellipse cy='-12' rx='9' ry='16' transform='rotate(288)'/%3E%3Ccircle r='5' fill='%237E9F8B'/%3E%3C/g%3E%3Cg transform='translate(82 239) scale(.7)'%3E%3Cellipse cy='-12' rx='9' ry='16'/%3E%3Cellipse cy='-12' rx='9' ry='16' transform='rotate(72)'/%3E%3Cellipse cy='-12' rx='9' ry='16' transform='rotate(144)'/%3E%3Cellipse cy='-12' rx='9' ry='16' transform='rotate(216)'/%3E%3Cellipse cy='-12' rx='9' ry='16' transform='rotate(288)'/%3E%3Ccircle r='5' fill='%237E9F8B'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E");
}

.hero-content {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding-top: 48rpx;
  z-index: 2;
}

.hero-small {
  color: #52786A;
  font-size: 23rpx;
  letter-spacing: 9rpx;
  margin-bottom: 26rpx;
}

.hero-title {
  font-family: "STKaiti", "KaiTi", "Songti SC", serif;
  font-size: 66rpx;
  font-weight: 400;
  letter-spacing: 12rpx;
  line-height: 1.45;
  color: #34584D;
  padding-left: 12rpx;
}

.second-title {
  margin-left: 35rpx;
}

.hero-divider {
  width: 1rpx;
  height: 30rpx;
  background: #8AAE9C;
  margin: 16rpx 0;
}

.hero-sub {
  font-size: 25rpx;
  color: #4C7264;
  letter-spacing: 5rpx;
  line-height: 1.8;
}

.seal {
  position: absolute;
  right: 68rpx;
  top: 240rpx;
  width: 36rpx;
  padding: 8rpx 0;
  background: #648B7A;
  border: 3rpx double #D5E4D8;
  display: flex;
  flex-direction: column;
  align-items: center;
  color: #F0F5EC;
  font-family: "KaiTi", serif;
  font-size: 24rpx;
  line-height: 1.25;
}

.hero-bottom {
  position: absolute;
  bottom: 28rpx;
  left: 0;
  right: 0;
  text-align: center;
  color: #52786A;
  font-size: 21rpx;
  letter-spacing: 4rpx;
}

.section-heading {
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: 44rpx;
  margin-bottom: 16rpx;
}

.section-line {
  flex: 1;
  height: 1rpx;
  background: #A8C0B1;
}

.section-title {
  font-family: "STKaiti", "KaiTi", "SimSun", serif;
  font-size: 38rpx;
  letter-spacing: 7rpx;
  padding-left: 7rpx;
  color: #34584D;
  margin: 0 18rpx;
}

.section-ornament {
  color: #8BAE9B;
  font-size: 20rpx;
  margin: 0 8rpx;
}

.section-description {
  display: block;
  text-align: center;
  font-size: 24rpx;
  letter-spacing: 1rpx;
  color: #5B7C70;
  margin-bottom: 30rpx;
}

.actions {
  display: flex;
  gap: 22rpx;
}

button {
  font-family: inherit;
  box-sizing: border-box;
}

button::after {
  border: none;
}

.action {
  flex: 1;
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 280rpx;
  padding: 24rpx 12rpx;
  margin: 0;
  overflow: hidden;
  border-radius: 4rpx;
  line-height: 1.5;
}

.camera-card {
  background: linear-gradient(
    145deg,
    #C7DDD1,
    #AAC9B9
  );
  border: 1rpx solid #82A995;
}

.album-card {
  background: linear-gradient(
    145deg,
    #E5EEE4,
    #D1E2D6
  );
  border: 1rpx solid #9AB8A8;
}

.action:active {
  opacity: .8;
}

.action-frame {
  position: absolute;
  inset: 10rpx;
  border: 1rpx solid rgba(85, 125, 106, .45);
  pointer-events: none;
}

.action-frame::before,
.action-frame::after {
  content: "";
  position: absolute;
  width: 24rpx;
  height: 24rpx;
  border: 4rpx double #789E8B;
}

.action-frame::before {
  left: 0;
  top: 0;
  border-right: 0;
  border-bottom: 0;
}

.action-frame::after {
  right: 0;
  bottom: 0;
  border-left: 0;
  border-top: 0;
}

.action-flower {
  position: absolute;
  right: 5rpx;
  bottom: 10rpx;
  width: 115rpx;
  height: 180rpx;
  opacity: .55;
  pointer-events: none;
  background-repeat: no-repeat;
  background-size: contain;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 120 180'%3E%3Cg fill='none' stroke='%23769C87' stroke-width='1.5'%3E%3Cpath d='M75 180 Q40 118 68 72 Q89 40 80 0 M61 123 Q91 119 109 87 M58 103 Q20 81 25 47 M72 62 Q41 42 46 12'/%3E%3C/g%3E%3Cg fill='%2397B6A2' stroke='%23769C87' stroke-width='.8'%3E%3Cpath d='M61 123 Q77 89 98 104 Q92 126 61 123Z M58 103 Q20 107 17 70 Q48 70 58 103Z M72 62 Q40 65 37 31 Q64 33 72 62Z M80 28 Q85 0 106 10 Q103 31 80 28Z'/%3E%3C/g%3E%3Cg transform='translate(109 87)' fill='%23EDF3E9' stroke='%2384A793' stroke-width='.8'%3E%3Cellipse cy='-7' rx='5' ry='10'/%3E%3Cellipse cy='-7' rx='5' ry='10' transform='rotate(72)'/%3E%3Cellipse cy='-7' rx='5' ry='10' transform='rotate(144)'/%3E%3Cellipse cy='-7' rx='5' ry='10' transform='rotate(216)'/%3E%3Cellipse cy='-7' rx='5' ry='10' transform='rotate(288)'/%3E%3Ccircle r='3' fill='%23789E8B'/%3E%3C/g%3E%3C/svg%3E");
}

.icon-medallion {
  position: relative;
  width: 92rpx;
  height: 92rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 3rpx double #719984;
  border-radius: 50%;
  background: rgba(237, 244, 235, .55);
  margin-bottom: 20rpx;
}

.camera-icon {
  position: relative;
  width: 48rpx;
  height: 34rpx;
  border: 3rpx solid #426B5C;
  border-radius: 5rpx;
}

.camera-top {
  position: absolute;
  width: 20rpx;
  height: 8rpx;
  border: 3rpx solid #426B5C;
  border-bottom: 0;
  top: -11rpx;
  left: 11rpx;
  border-radius: 3rpx 3rpx 0 0;
}

.camera-lens {
  position: absolute;
  width: 17rpx;
  height: 17rpx;
  border: 3rpx solid #426B5C;
  border-radius: 50%;
  left: 12rpx;
  top: 6rpx;
}

.album-icon {
  position: relative;
  width: 46rpx;
  height: 38rpx;
  border: 3rpx solid #426B5C;
  border-radius: 3rpx;
  overflow: hidden;
}

.album-sun {
  position: absolute;
  width: 9rpx;
  height: 9rpx;
  border-radius: 50%;
  background: #729B86;
  right: 6rpx;
  top: 5rpx;
}

.album-mountain {
  position: absolute;
  left: 0;
  bottom: -15rpx;
  width: 37rpx;
  height: 37rpx;
  background: #729B86;
  transform: rotate(45deg);
}

.action-title {
  position: relative;
  font-size: 36rpx;
  font-weight: 600;
  letter-spacing: 3rpx;
  color: #34584D;
}

.action-sub {
  position: relative;
  margin-top: 8rpx;
  font-size: 23rpx;
  color: #4F7665;
  letter-spacing: 2rpx;
}

.action-number {
  position: absolute;
  top: 23rpx;
  right: 23rpx;
  font-size: 20rpx;
  color: #608976;
}

.selected-card {
  margin-top: 32rpx;
  padding: 28rpx;
  background: #F2F5ED;
  border: 1rpx solid #A4BFAE;
}

.card-heading {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24rpx;
}

.card-title {
  font-size: 34rpx;
  color: #34584D;
  letter-spacing: 4rpx;
}

.small-seal {
  color: #5F8874;
  font-size: 22rpx;
  padding: 5rpx 10rpx;
  border: 3rpx double #86A994;
}

.photo-frame {
  padding: 12rpx;
  border: 1rpx solid #A6BFAF;
  background: #E1EBDF;
}

.selected-photo {
  display: block;
  width: 100%;
  height: 420rpx;
  background: #DCE8DC;
}

.record-hint {
  display: block;
  text-align: center;
  font-size: 27rpx;
  line-height: 1.7;
  color: #52786A;
  margin: 28rpx 0;
}

.title-input {
  height: 84rpx;
  border: 1rpx solid #A7C0B0;
  padding: 0 22rpx;
  font-size: 28rpx;
  background: #EAF0E6;
  color: #34584D;
  margin-bottom: 24rpx;
}

.input-placeholder {
  color: #718F80;
}

.primary-button {
  width: 100%;
  min-height: 90rpx;
  line-height: 1.5;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20rpx;
  color: #F2F6ED;
  background: #507B69;
  border: 4rpx double #A9C6B3;
  border-radius: 4rpx;
  font-size: 32rpx;
  letter-spacing: 3rpx;
}

.primary-button:active {
  background: #3F6857;
}

.button-row {
  display: flex;
  gap: 20rpx;
  margin-top: 20rpx;
}

.secondary-button {
  flex: 1;
  min-height: 80rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #DFEAE0;
  color: #34584D;
  border: 1rpx solid #91B09D;
  border-radius: 4rpx;
  font-size: 28rpx;
  line-height: 1.5;
  padding: 16rpx 12rpx;
}

.cancel-button {
  background: transparent;
  color: #648575;
  font-size: 25rpx;
  margin-top: 20rpx;
  line-height: 2;
}

.recording-panel {
  padding: 28rpx 0;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.recording-wave {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 90rpx;
  gap: 9rpx;
}

.wave-bar {
  width: 7rpx;
  border-radius: 5rpx;
  background: #719C86;
  animation: wave 1s ease-in-out infinite alternate;
}

@keyframes wave {
  from {
    transform: scaleY(.4);
  }
  to {
    transform: scaleY(1);
  }
}

.recording-time {
  font-size: 46rpx;
  letter-spacing: 4rpx;
  color: #34584D;
  margin: 12rpx 0;
}

.recording-text {
  font-size: 24rpx;
  color: #5F8574;
}

.recording-button {
  background: #34584D;
}

.audio-ready {
  display: flex;
  justify-content: space-between;
  padding: 22rpx 0;
  font-size: 25rpx;
  color: #52786A;
}

.album-heading {
  margin-top: 48rpx;
}

.empty-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 28rpx 10rpx 38rpx;
}

.lotus-art {
  width: 220rpx;
  height: 160rpx;
  background-size: contain;
  background-position: center;
  background-repeat: no-repeat;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 160'%3E%3Cg stroke='%237EA38E' stroke-width='1.2' fill='%23CDDFD0'%3E%3Cpath d='M110 112 Q39 114 23 53 Q72 52 110 112 Q148 52 197 53 Q181 114 110 112Z'/%3E%3Cpath d='M110 109 Q55 80 62 26 Q98 40 110 109 Q122 40 158 26 Q165 80 110 109Z' fill='%23DBE8DA'/%3E%3Cpath d='M110 108 Q71 62 110 9 Q149 62 110 108Z' fill='%23E9F0E5'/%3E%3Cpath d='M110 108 Q100 53 110 9 M110 108 Q78 72 62 26 M110 108 Q142 72 158 26' fill='none'/%3E%3Cpath d='M15 122 Q110 146 205 122 M42 140 Q110 154 178 140' fill='none'/%3E%3C/g%3E%3C/svg%3E");
}

.empty-title {
  font-family: "STKaiti", "KaiTi", "SimSun", serif;
  font-size: 34rpx;
  letter-spacing: 4rpx;
  color: #426B5C;
  margin: 16rpx 0;
}

.empty-sub {
  font-size: 24rpx;
  text-align: center;
  line-height: 1.8;
  color: #628575;
}

.recent-list {
  padding: 12rpx 0;
}

.memory-card {
  display: flex;
  align-items: center;
  padding: 18rpx;
  background: #E8EFE5;
  border: 1rpx solid #A9C0B0;
  margin-bottom: 18rpx;
}

.memory-image {
  width: 140rpx;
  height: 140rpx;
  border: 5rpx solid #F2F5EC;
  box-sizing: border-box;
}

.memory-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  margin-left: 24rpx;
}

.memory-title {
  font-size: 31rpx;
  color: #34584D;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.memory-date {
  font-size: 23rpx;
  color: #648575;
  margin-top: 10rpx;
}

.memory-duration {
  font-size: 23rpx;
  color: #648575;
  margin-top: 10rpx;
}

.play-circle {
  width: 65rpx;
  height: 65rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1rpx solid #8DAE9B;
  border-radius: 50%;
  color: #426B5C;
  font-size: 38rpx;
  margin-left: 12rpx;
}

.text-button {
  background: transparent;
  color: #52786A;
  font-size: 27rpx;
  letter-spacing: 3rpx;
}

.movie-card {
  position: relative;
  display: flex;
  align-items: center;
  width: 100%;
  padding: 30rpx 26rpx;
  overflow: hidden;
  background: #C9DED0;
  border: 4rpx double #8DAD9B;
  border-radius: 4rpx;
  text-align: left;
}

.movie-decoration {
  position: absolute;
  right: -60rpx;
  top: -70rpx;
  width: 270rpx;
  height: 270rpx;
  border: 12rpx double rgba(100, 139, 120, .15);
  border-radius: 50%;
  pointer-events: none;
}

.movie-icon {
  position: relative;
  width: 85rpx;
  height: 85rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #E4EDE2;
  border: 3rpx double #83A591;
  color: #426B5C;
  font-family: "KaiTi", serif;
  font-size: 42rpx;
}

.movie-info {
  position: relative;
  display: flex;
  flex-direction: column;
  margin-left: 25rpx;
  flex: 1;
}

.movie-title {
  font-size: 34rpx;
  color: #34584D;
  letter-spacing: 4rpx;
  line-height: 1.5;
}

.movie-sub {
  font-size: 23rpx;
  color: #52786A;
  line-height: 1.7;
  margin-top: 8rpx;
}

.footer {
  display: flex;
  flex-direction: column;
  align-items: center;
  color: #648575;
  font-size: 23rpx;
  letter-spacing: 3rpx;
  padding: 44rpx 0 30rpx;
  line-height: 1.8;
}

.footer-ornament {
  color: #8BAC98;
  margin-bottom: 14rpx;
}

.inner-banner {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 50rpx 20rpx;
  border: 4rpx double #96B4A2;
  background: linear-gradient(
    180deg,
    #C8DDD0,
    #E3EDE2
  );
  margin-bottom: 30rpx;
}

.inner-title {
  font-family: "STKaiti", "KaiTi", serif;
  font-size: 52rpx;
  letter-spacing: 10rpx;
  color: #34584D;
}

.inner-sub {
  font-size: 25rpx;
  color: #52786A;
  margin-top: 20rpx;
  letter-spacing: 3rpx;
}

.inner-count {
  font-size: 24rpx;
  color: #648575;
  margin-top: 28rpx;
}

.empty-button {
  width: 75%;
  margin-top: 35rpx;
}

.album-memory {
  border: 1rpx solid #A4BFAE;
  background: #F2F5ED;
  padding: 20rpx;
  margin-bottom: 28rpx;
}

.album-photo-frame {
  border: 1rpx solid #A4BFAE;
  padding: 10rpx;
  background: #DFEADF;
}

.album-photo {
  display: block;
  width: 100%;
  height: 350rpx;
}

.album-memory-info {
  display: flex;
  flex-direction: column;
  padding: 24rpx 4rpx 4rpx;
}

.album-memory-title {
  font-size: 36rpx;
  color: #34584D;
  letter-spacing: 3rpx;
}

.album-memory-actions {
  display: flex;
  align-items: center;
  gap: 20rpx;
  margin-top: 24rpx;
}

.delete-button {
  width: 150rpx;
  min-height: 80rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1rpx solid #B1C5B6;
  background: transparent;
  color: #648575;
  font-size: 26rpx;
  border-radius: 4rpx;
}

.profile-banner {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 44rpx 0;
  border: 4rpx double #96B4A2;
  background: #DCE9DD;
}

.profile-avatar {
  width: 145rpx;
  height: 145rpx;
  border-radius: 50%;
  border: 5rpx double #88AA95;
  background: #BDD6C5;
  color: #426B5C;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: "KaiTi", serif;
  font-size: 76rpx;
}

.profile-name {
  font-size: 38rpx;
  letter-spacing: 5rpx;
  color: #34584D;
  margin-top: 24rpx;
}

.profile-sub {
  font-size: 25rpx;
  color: #52786A;
  margin-top: 16rpx;
}

.statistics {
  display: flex;
  align-items: center;
  margin-top: 28rpx;
  padding: 35rpx 0;
  border-top: 1rpx solid #A4BFAE;
  border-bottom: 1rpx solid #A4BFAE;
  background: #E3ECE1;
}

.stat-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.stat-number {
  font-size: 48rpx;
  color: #34584D;
}

.stat-label {
  font-size: 25rpx;
  color: #648575;
  margin-top: 10rpx;
}

.stat-divider {
  width: 1rpx;
  height: 70rpx;
  background: #A4BFAE;
}

.settings {
  margin-top: 35rpx;
  border-top: 1rpx solid #A4BFAE;
}

.setting-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 105rpx;
  padding: 0 24rpx;
  border-bottom: 1rpx solid #A4BFAE;
  background: #E8EFE5;
}

.setting-title {
  font-size: 30rpx;
  color: #34584D;
}

.setting-arrow {
  font-size: 42rpx;
  color: #719582;
}

.version {
  margin-top: 20rpx;
  font-size: 20rpx;
  letter-spacing: 2rpx;
}

.tabbar {
  position: fixed;
  bottom: 0;
  left: 50%;
  transform: translateX(-50%);
  width: 100%;
  max-width: 900px;
  z-index: 20;
  display: flex;
  align-items: center;
  padding: 20rpx 0;
  padding-bottom: calc(20rpx + env(safe-area-inset-bottom));
  background: #E2ECE1;
  border-top: 4rpx double #A0BBA9;
}

.tab {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 82rpx;
  font-size: 25rpx;
  letter-spacing: 2rpx;
  color: #648575;
}

.tab.active {
  color: #34584D;
  font-weight: 600;
}

.tab-home-icon,
.tab-album-icon,
.tab-user-icon {
  position: relative;
  width: 44rpx;
  height: 44rpx;
  margin-bottom: 12rpx;
  box-sizing: border-box;
}

.home-roof {
  position: absolute;
  top: 4rpx;
  left: 8rpx;
  width: 27rpx;
  height: 27rpx;
  border-top: 3rpx solid currentColor;
  border-left: 3rpx solid currentColor;
  transform: rotate(45deg);
}

.home-body {
  position: absolute;
  bottom: 0;
  left: 5rpx;
  width: 33rpx;
  height: 27rpx;
  border: 3rpx solid currentColor;
  border-top: 0;
  box-sizing: border-box;
}

.tab-album-icon {
  border: 3rpx solid currentColor;
  display: flex;
  flex-direction: column;
  justify-content: space-evenly;
  padding: 0 6rpx;
}

.tab-album-icon view {
  height: 2rpx;
  background: currentColor;
}

.user-head {
  position: absolute;
  top: 0;
  left: 13rpx;
  width: 18rpx;
  height: 18rpx;
  border: 3rpx solid currentColor;
  border-radius: 50%;
  box-sizing: border-box;
}

.user-body {
  position: absolute;
  bottom: 0;
  left: 3rpx;
  width: 38rpx;
  height: 22rpx;
  border: 3rpx solid currentColor;
  border-radius: 25rpx 25rpx 3rpx 3rpx;
  box-sizing: border-box;
}

@media (prefers-reduced-motion: reduce) {
  .wave-bar {
    animation: none;
  }
}
</style>
