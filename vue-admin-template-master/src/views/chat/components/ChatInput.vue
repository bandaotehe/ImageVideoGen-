<template>
  <div
    class="input-wrapper"
    :class="{ centered: centered }"
    @dragover.prevent="dragOver = true"
    @dragleave.prevent="dragOver = false"
    @drop.prevent="handleDrop"
  >
    <div v-if="dragOver" class="drop-overlay">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="40" height="40">
        <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/>
      </svg>
      <span>释放文件以上传图片</span>
    </div>

    <div class="input-card" :class="{ focused: isFocused }">
      <!-- 图片预览区 -->
      <div v-if="selectedImages.length > 0" class="image-strip">
        <div v-for="(img, index) in selectedImages" :key="'prod-' + index" class="thumb">
          <img :src="img.preview" @click="$emit('preview-image', img.preview)">
          <div v-if="img.uploading" class="thumb-spinner"><i class="el-icon-loading" /></div>
          <button v-else class="thumb-remove" @click.stop="removeImage(index)">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
          </button>
        </div>
      </div>

      <div class="input-row">
        <textarea
          ref="textarea"
          v-model="localInputText"
          :placeholder="placeholder"
          :rows="1"
          @focus="isFocused = true; autoResize()"
          @blur="isFocused = false"
          @input="autoResize"
          @keydown.enter.exact.prevent="handleSend"
          @keydown.enter.shift.exact="newline"
          @paste="handlePaste"
        />
      </div>

      <div class="input-footer">
        <div class="footer-left">
          <el-dropdown trigger="click" @command="handleRatioChange">
            <button class="footer-btn ratio-btn" title="选择图片比例">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="17" height="17">
                <rect x="2" y="6" width="20" height="12" rx="2"/><line x1="2" y1="10" x2="22" y2="10"/>
              </svg>
              <span class="ratio-label">{{ selectedRatio }}</span>
            </button>
            <el-dropdown-menu slot="dropdown">
              <el-dropdown-item
                v-for="r in ratioOptions"
                :key="r.value"
                :command="r.value"
                :class="{ 'is-active': selectedRatio === r.value }"
              >
                {{ r.label }}
              </el-dropdown-item>
            </el-dropdown-menu>
          </el-dropdown>
          <button class="footer-btn" title="上传图片" @click="triggerFileInput">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="18" height="18">
              <rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/>
            </svg>
          </button>
          <button class="footer-btn optimize-btn" title="优化提示词" @click="$emit('optimize-prompt')">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="17" height="17">
              <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>
            </svg>
          </button>
        </div>
        <div class="footer-right">
          <span v-if="localInputText" class="char-hint">{{ localInputText.length }}</span>
          <button
            v-if="isStreaming"
            class="stop-btn"
            title="停止生成"
            @click="$emit('cancel')"
          >
            <svg viewBox="0 0 24 24" fill="currentColor" width="16" height="16"><rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/></svg>
          </button>
          <button
            v-else
            class="send-btn"
            :class="{ active: localInputText.trim() && !disabled }"
            :disabled="!localInputText.trim() || disabled"
            @click="handleSend"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18">
              <line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>
            </svg>
          </button>
        </div>
      </div>
    </div>

    <input ref="fileInput" type="file" accept="image/*" multiple style="display:none" @change="handleFileSelect">
  </div>
</template>

<script>
import { uploadImage } from '@/api/decode'

export default {
  name: 'ChatInput',
  props: {
    value: { type: String, default: '' },
    disabled: { type: Boolean, default: false },
    isStreaming: { type: Boolean, default: false },
    centered: { type: Boolean, default: false },
    messagesCount: { type: Number, default: 0 }
  },
  data() {
    return {
      isFocused: false,
      dragOver: false,
      selectedImages: [],
      uploadedImageUrls: [],
      placeholder: '输入消息，Enter 发送，Shift+Enter 换行',
      selectedRatio: '1:1',
      ratioOptions: [
        { label: '1:1 (正方形 / 电商主图)', value: '1:1' },
        { label: '16:9 (横版 / 封面)', value: '16:9' },
        { label: '9:16 (竖版 / 故事)', value: '9:16' },
        { label: '4:3 (标准横版)', value: '4:3' },
        { label: '3:4 (标准竖版)', value: '3:4' }
      ]
    }
  },
  computed: {
    localInputText: {
      get() { return this.value },
      set(val) { this.$emit('input', val) }
    }
  },
  methods: {
    handleRatioChange(val) {
      this.selectedRatio = val
    },
    handleSend() {
      const msg = this.localInputText.trim()
      if (!msg || this.disabled) return
      this.$emit('send', { message: msg, images: [...this.uploadedImageUrls], ratio: this.selectedRatio })
    },
    newline(e) {
      const el = e.target
      const start = el.selectionStart
      const end = el.selectionEnd
      this.localInputText = this.localInputText.slice(0, start) + '\n' + this.localInputText.slice(end)
      this.$nextTick(() => { el.selectionStart = el.selectionEnd = start + 1; this.autoResize() })
    },
    autoResize() {
      this.$nextTick(() => {
        const el = this.$refs.textarea
        if (!el) return
        el.style.height = 'auto'
        el.style.height = Math.min(el.scrollHeight, 200) + 'px'
      })
    },
    triggerFileInput() { this.$refs.fileInput.click() },

    async handleFileSelect(e) { await this._process(e.target.files, this.selectedImages, 'uploadedImageUrls'); e.target.value = '' },
    async handleDrop(e) { this.dragOver = false; if (e.dataTransfer.files.length) await this._process(e.dataTransfer.files, this.selectedImages, 'uploadedImageUrls') },
    async handlePaste(e) {
      const cb = e.clipboardData || window.clipboardData
      if (!cb) return
      let files = Array.from(cb.files || [])
      if (!files.length && cb.items) {
        for (const item of Array.from(cb.items)) {
          if (item.kind === 'file' && item.type?.startsWith('image/')) { const f = item.getAsFile(); if (f) files.push(f) }
        }
      }
      if (!files.length) return
      e.preventDefault()
      await this._process(files, this.selectedImages, 'uploadedImageUrls')
    },

    async _process(files, arr, urlKey) {
      for (const file of Array.from(files)) {
        if (!file.type?.startsWith('image/')) { this.$message.warning('请选择图片文件'); continue }
        if (file.size > 10 * 1024 * 1024) { this.$message.warning('图片大小不能超过10MB'); continue }
        const preview = await new Promise(r => { const rd = new FileReader(); rd.onload = e => r(e.target.result); rd.readAsDataURL(file) })
        const item = { file, preview, uploading: false, url: null }
        arr.push(item)
        const idx = arr.length - 1
        try {
          item.uploading = true
          const res = await uploadImage(file)
          const imageUrl = res.data?.file_url || res.file_url
          if (imageUrl) { item.url = imageUrl; if (urlKey === 'uploadedImageUrls') this.uploadedImageUrls.push(imageUrl); this.$message.success('上传成功') }
          else throw new Error('未获取到图片URL')
        } catch (err) { this.$message.error('上传失败：' + (err.message || '未知错误')); arr.splice(idx, 1) }
        finally { item.uploading = false }
      }
    },
    removeImage(i) { const u = this.selectedImages[i]?.url; if (u) { const idx = this.uploadedImageUrls.indexOf(u); if (idx > -1) this.uploadedImageUrls.splice(idx, 1) }; this.selectedImages.splice(i, 1) },
    clearImages() { this.selectedImages = []; this.uploadedImageUrls = [] },
    focus() { this.$refs.textarea?.focus() }
  }
}
</script>

<style lang="scss" scoped>
.input-wrapper {
  position: relative;
  padding: 0 20px 20px;

  &.centered {
    max-width: 780px;
    margin: 0 auto;
    width: 100%;
    padding: 0 24px 54px;
  }
}

.drop-overlay {
  position: absolute;
  inset: 0;
  background: rgba(99,102,241,0.08);
  border: 2px dashed rgba(99,102,241,0.4);
  border-radius: 20px;
  z-index: 20;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: var(--c-accent-light);
  font-size: 14px;
  gap: 8px;
  backdrop-filter: blur(4px);
}

.input-card {
  background: var(--c-input-bg);
  border: 1px solid var(--c-input-border);
  border-radius: 18px;
  padding: 14px 18px;
  transition: all 0.25s ease;
  backdrop-filter: blur(8px);

  &.focused {
    border-color: var(--c-input-focus);
    box-shadow: var(--c-input-shadow);
    background: var(--c-surface-hover);
  }
}

.image-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 10px;
}

.thumb {
  position: relative;
  width: 64px;
  height: 64px;
  border-radius: 10px;
  overflow: hidden;
  border: 1px solid var(--c-border);

  img { width: 100%; height: 100%; object-fit: cover; cursor: pointer; }
}

.thumb-spinner {
  position: absolute; inset: 0;
  background: rgba(0,0,0,0.5);
  display: flex; align-items: center; justify-content: center;
  color: #fff; font-size: 18px;
}

.thumb-remove {
  position: absolute; top: 3px; right: 3px;
  background: rgba(0,0,0,0.6); border: none; color: #fff;
  border-radius: 50%; width: 20px; height: 20px;
  display: flex; align-items: center; justify-content: center;
  cursor: pointer; opacity: 0; transition: opacity 0.15s;
}
.thumb:hover .thumb-remove { opacity: 1; }

.input-row {
  textarea {
    width: 100%;
    border: none;
    outline: none;
    resize: none;
    background: transparent;
    color: var(--c-text);
    font-size: 15px;
    line-height: 1.65;
    font-family: inherit;
    min-height: 26px;
    max-height: 200px;

    &::placeholder { color: var(--c-text-muted); }
  }
}

.input-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 10px;
}

.footer-left, .footer-right {
  display: flex;
  align-items: center;
  gap: 4px;
}

.footer-btn {
  background: none;
  border: none;
  color: var(--c-icon);
  cursor: pointer;
  padding: 6px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  transition: all 0.15s;

  &:hover { color: var(--c-accent-light); background: var(--c-surface-hover); }
  &.optimize-btn:hover { color: var(--c-warning); }
}

.ratio-btn {
  gap: 4px;
  .ratio-label {
    font-size: 11px;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
  }
  &:hover { color: var(--c-accent-light); }
}

.char-hint {
  font-size: 11px;
  color: var(--c-text-muted);
  margin-right: 8px;
  font-variant-numeric: tabular-nums;
}

.send-btn {
  background: var(--c-elevated);
  border: 1px solid var(--c-border);
  border-radius: 10px;
  color: var(--c-icon);
  width: 34px;
  height: 34px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.2s;

  &.active {
    background: var(--c-accent-grad);
    border-color: transparent;
    color: #fff;
    box-shadow: 0 2px 12px rgba(99,102,241,0.3);

    &:hover {
      transform: scale(1.06);
      box-shadow: 0 4px 18px rgba(99,102,241,0.4);
    }
  }

  &:disabled {
    cursor: not-allowed;
    opacity: 0.5;
  }
}

.stop-btn {
  background: var(--c-danger-bg);
  border: 1px solid var(--c-danger);
  border-radius: 10px;
  color: var(--c-danger);
  width: 34px;
  height: 34px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.2s;

  &:hover {
    background: rgba(239,68,68,0.25);
    transform: scale(1.06);
  }
}
</style>
