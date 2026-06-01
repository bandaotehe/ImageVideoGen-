<template>
  <div class="ref-video">
    <div v-if="!video" class="ref-placeholder">
      <el-upload
        class="upload-area"
        action="#"
        :auto-upload="false"
        :show-file-list="false"
        accept=".mp4,.mov"
        :disabled="uploading"
        :on-change="handleFileChange"
      >
        <div class="upload-trigger">
          <svg v-if="!uploading" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="24" height="24">
            <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/>
          </svg>
          <span v-if="uploading" class="upload-spinner"></span>
          <span class="upload-text">{{ uploading ? '上传中 ' + uploadPercent + '%' : '上传参考视频' }}</span>
          <span class="upload-hint" v-if="!uploading">mp4 / mov，最大 200MB</span>
          <el-progress v-if="uploading" :percentage="uploadPercent" :show-text="false" class="upload-progress" />
        </div>
      </el-upload>
      <div class="url-row">
        <el-input v-model="urlInput" placeholder="或粘贴视频链接" size="small" class="url-input" @keyup.enter.native="handleUrlSubmit" />
        <el-button size="small" :disabled="!urlInput.trim()" @click="handleUrlSubmit">确认</el-button>
      </div>
    </div>

    <div v-else class="ref-preview">
      <video :src="video.url" class="preview-video" muted />
      <div class="preview-overlay">
        <span class="preview-name">{{ video.name || video.url }}</span>
        <svg class="preview-remove" @click="removeVideo" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18">
          <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
        </svg>
      </div>
    </div>
  </div>
</template>

<script>
import { uploadVideo } from '@/api/videoGenerate'

export default {
  name: 'ReferenceVideo',
  props: { value: { type: Object, default: null } },
  data() {
    return {
      urlInput: '',
      uploading: false,
      uploadPercent: 0
    }
  },
  computed: {
    video() { return this.value }
  },
  methods: {
    handleFileChange(file) {
      if (!file || !file.raw) return

      const maxSize = 200 * 1024 * 1024
      if (file.size > maxSize) { this.$message.error('视频大小不能超过 200MB'); return }

      this.uploading = true
      this.uploadPercent = 0
      const formData = new FormData()
      formData.append('file', file.raw)

      uploadVideo(formData).then(res => {
        const data = res.data || res
        if (data.code === 20000 && data.file_url) {
          this.$emit('input', { file: file.raw, url: data.file_url, name: file.name })
          this.$message.success('视频上传成功')
        } else {
          this.$message.error('上传失败: ' + (data.message || '未知错误'))
        }
      }).catch(() => {
        this.$message.error('上传失败，请重试')
      }).finally(() => {
        this.uploading = false
      })
    },
    handleUrlSubmit() {
      const url = this.urlInput.trim()
      if (!url) return
      this.$emit('input', { file: null, url, name: url.split('/').pop() })
      this.urlInput = ''
    },
    removeVideo() {
      this.$emit('input', null)
    }
  }
}
</script>

<style lang="scss" scoped>
.ref-video { width: 100%; }

.ref-placeholder {
  border: 2px dashed var(--c-border);
  border-radius: 14px;
  padding: 20px 16px 16px;
  text-align: center;
  transition: all 0.2s;
  &:hover { border-color: rgba(var(--c-dim-alpha), 0.2); }
}

.upload-trigger {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  color: var(--c-text-muted);
  svg { opacity: 0.6; }
  &:hover svg { opacity: 1; color: var(--c-accent-light); }
}

.upload-text { font-size: 13px; color: var(--c-text-secondary); }
.upload-hint { font-size: 11px; color: var(--c-text-muted); }

.upload-spinner {
  width: 24px; height: 24px;
  border: 2px solid var(--c-border);
  border-top-color: var(--c-accent);
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}

.upload-progress { width: 200px; margin-top: 4px; }

.url-row {
  display: flex;
  gap: 8px;
  margin-top: 12px;
}

.ref-preview {
  position: relative;
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid var(--c-border);
  background: #000;
}

.preview-video {
  width: 100%;
  height: 160px;
  object-fit: cover;
  display: block;
}

.preview-overlay {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  background: linear-gradient(transparent, rgba(0,0,0,0.7));
}

.preview-name {
  font-size: 12px;
  color: #fff;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 280px;
}

.preview-remove {
  cursor: pointer;
  stroke: rgba(255,255,255,0.6);
  flex-shrink: 0;
  &:hover { stroke: #f87171; }
}

@keyframes spin { to { transform: rotate(360deg); } }
</style>
