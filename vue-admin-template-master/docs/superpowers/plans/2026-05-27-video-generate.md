# Video Generate Page Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a full-screen AI video generation page with left input panel (reference video, script, duration, mode toggle) and right waterfall display area for stage results.

**Architecture:** Single-page component at `/video-generate` with full-screen layout (no sidebar/navbar). 7 child components under `components/`. State managed locally via component data, no Vuex. Follows chat page patterns: CSS custom properties theming, Element UI components, scoped SCSS.

**Tech Stack:** Vue 2.6, Element UI 2.13, SCSS, axios (via `@/utils/request`)

**Spec:** `docs/superpowers/specs/2026-05-27-video-generate-design.md`

---

## File Structure

| Action | File | Purpose |
|--------|------|---------|
| Create | `src/api/videoGenerate.js` | API functions for video generation endpoints |
| Create | `src/views/video-generate/index.vue` | Main page, two-column full-screen layout |
| Create | `src/views/video-generate/components/VideoInputPanel.vue` | Left panel container, scrollable |
| Create | `src/views/video-generate/components/ReferenceVideo.vue` | Video upload + URL input + thumbnail |
| Create | `src/views/video-generate/components/ScriptInput.vue` | Textarea for script/description |
| Create | `src/views/video-generate/components/DurationSelector.vue` | Slider + input-number, bidirectional binding |
| Create | `src/views/video-generate/components/ModeToggle.vue` | Auto/manual toggle + action buttons |
| Create | `src/views/video-generate/components/VideoOutputArea.vue` | Right waterfall container, scrollable |
| Create | `src/views/video-generate/components/OutputCard.vue` | Stage card: header, content area, action bar |
| Modify | `src/router/index.js` | Add `/video-generate` route |

---

### Task 1: API Module

**Files:**
- Create: `src/api/videoGenerate.js`

- [ ] **Step 1: Create API module**

```js
import request from '@/utils/request'

export function uploadVideo(formData) {
  return request({
    url: '/uploadVideo',
    method: 'post',
    data: formData,
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

export function analyzeVideo(data) {
  return request({ url: '/video/analyze', method: 'post', data })
}

export function generateScript(data) {
  return request({ url: '/video/script', method: 'post', data })
}

export function previewFrame(data) {
  return request({ url: '/video/preview-frame', method: 'post', data })
}

export function splitShots(data) {
  return request({ url: '/video/split-shots', method: 'post', data })
}

export function renderVideo(data) {
  return request({ url: '/video/render', method: 'post', data })
}

export function getTaskStatus(taskId) {
  return request({ url: `/video/status/${taskId}`, method: 'get' })
}
```

- [ ] **Step 2: Verify file created**

Run: `ls src/api/videoGenerate.js`

---

### Task 2: Register Route

**Files:**
- Modify: `src/router/index.js`

- [ ] **Step 1: Add route entry before the closing `]` of `constantRoutes`**

Read the router file to find the insertion point, then add:

```js
{
  path: '/video-generate',
  component: Layout,
  redirect: '/video-generate/index',
  name: 'VideoGenerate',
  meta: { title: '视频生成', icon: 'el-icon-video-camera' },
  children: [{
    path: 'index',
    name: 'VideoGenerateIndex',
    component: () => import('@/views/video-generate/index'),
    meta: { title: '视频生成', icon: 'el-icon-video-camera', hideLayoutSidebar: true }
  }]
}
```

---

### Task 3: Main Page (index.vue)

**Files:**
- Create: `src/views/video-generate/index.vue`

- [ ] **Step 1: Create main page with two-column full-screen layout**

```vue
<template>
  <div class="video-generate-app" :data-theme="theme">
    <button class="theme-float-btn" :title="isDark ? '切换到白天模式' : '切换到夜晚模式'" @click="toggleTheme">
      <svg v-if="isDark" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="17" height="17">
        <circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/>
      </svg>
      <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="17" height="17">
        <path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z"/>
      </svg>
    </button>

    <VideoInputPanel
      :reference-video="referenceVideo"
      :script-text="scriptText"
      :duration="duration"
      :mode="mode"
      :current-step="currentStep"
      :is-generating="isGenerating"
      @update:reference-video="referenceVideo = $event"
      @update:script-text="scriptText = $event"
      @update:duration="duration = $event"
      @update:mode="handleModeSwitch"
      @start="handleStart"
      @manual-step="handleManualStep"
    />

    <VideoOutputArea
      :stages="stages"
      :mode="mode"
      @edit-stage="handleEditStage"
      @regen-stage="handleRegenStage"
    />
  </div>
</template>

<script>
import VideoInputPanel from './components/VideoInputPanel.vue'
import VideoOutputArea from './components/VideoOutputArea.vue'
import { uploadVideo, analyzeVideo, generateScript, previewFrame, splitShots, renderVideo, getTaskStatus } from '@/api/videoGenerate'

const THEME_KEY = 'video-generate-theme'

export default {
  name: 'VideoGenerate',
  components: { VideoInputPanel, VideoOutputArea },
  data() {
    return {
      theme: localStorage.getItem(THEME_KEY) || 'light',
      referenceVideo: null,
      scriptText: '',
      duration: 30,
      mode: 'auto',
      currentStep: 0,
      isGenerating: false,
      stages: []
    }
  },
  computed: {
    isDark() { return this.theme === 'dark' }
  },
  methods: {
    toggleTheme() {
      this.theme = this.isDark ? 'light' : 'dark'
      localStorage.setItem(THEME_KEY, this.theme)
    },
    handleModeSwitch(newMode) {
      if (this.isGenerating && this.stages.length > 0) {
        this.$confirm('切换模式将丢失当前生成进度，确定切换吗？', '提示', {
          confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning'
        }).then(() => {
          this.mode = newMode
          this.stages = []
          this.currentStep = 0
        }).catch(() => {})
      } else {
        this.mode = newMode
      }
    },
    async pollTask(taskId, stageIndex) {
      while (true) {
        await new Promise(r => setTimeout(r, 3000))
        try {
          const res = await getTaskStatus(taskId)
          const data = res.data || res
          if (data.status === 'completed') {
            this.stages[stageIndex].status = 'completed'
            this.stages[stageIndex].content = data.result
            this.stages[stageIndex].loading = false
            this.stages = [...this.stages]
            break
          }
          if (data.status === 'failed') {
            this.stages[stageIndex].status = 'failed'
            this.stages[stageIndex].error = data.message || '生成失败'
            this.stages[stageIndex].loading = false
            this.stages = [...this.stages]
            break
          }
        } catch (e) {
          this.stages[stageIndex].status = 'failed'
          this.stages[stageIndex].error = '查询任务状态失败'
          this.stages[stageIndex].loading = false
          this.stages = [...this.stages]
          break
        }
      }
    },
    async handleStart() {
      if (!this.referenceVideo) { this.$message.warning('请先上传参考视频'); return }
      if (!this.scriptText.trim()) { this.$message.warning('请输入脚本或描述'); return }
      this.isGenerating = true
      this.stages = [
        { id: 'analyze', name: '视频分析', icon: 'el-icon-view', status: 'pending', content: null, loading: false, error: null },
        { id: 'script', name: '生成脚本', icon: 'el-icon-document', status: 'pending', content: null, loading: false, error: null },
        { id: 'preview', name: '首帧预览', icon: 'el-icon-picture', status: 'pending', content: null, loading: false, error: null },
        { id: 'shots', name: '分镜列表', icon: 'el-icon-film', status: 'pending', content: null, loading: false, error: null },
        { id: 'video', name: '完整视频', icon: 'el-icon-video-play', status: 'pending', content: null, loading: false, error: null }
      ]

      const stageOrder = ['analyze', 'script', 'preview', 'shots', 'video']
      for (let i = 0; i < stageOrder.length; i++) {
        this.currentStep = i + 1
        this.stages[i].status = 'processing'
        this.stages[i].loading = true
        this.stages = [...this.stages]
        try {
          const res = await this.runStage(i)
          if (res.taskId) {
            this.stages[i].taskId = res.taskId
            await this.pollTask(res.taskId, i)
          }
          if (this.stages[i].status === 'failed') {
            this.isGenerating = false
            return
          }
        } catch (e) {
          this.stages[i].status = 'failed'
          this.stages[i].error = e.message || '请求失败'
          this.stages[i].loading = false
          this.stages = [...this.stages]
          this.isGenerating = false
          return
        }
      }
      this.isGenerating = false
    },
    async runStage(index) {
      const stageId = this.stages[index].id
      switch (stageId) {
        case 'analyze':
          return await analyzeVideo({ video_url: this.referenceVideo.url, duration: this.duration })
        case 'script':
          return await generateScript({ video_url: this.referenceVideo.url, script: this.scriptText, duration: this.duration })
        case 'preview':
          return await previewFrame({ script: this.stages[1].content, duration: this.duration })
        case 'shots':
          return await splitShots({ script: this.stages[1].content, duration: this.duration })
        case 'video':
          return await renderVideo({ shots: this.stages[3].content, duration: this.duration })
        default:
          return {}
      }
    },
    async handleManualStep(stepIndex) {
      if (!this.referenceVideo && stepIndex === 0) { this.$message.warning('请先上传参考视频'); return }
      if (stepIndex === 1 && !this.scriptText.trim()) { this.$message.warning('请输入脚本或描述'); return }
      this.isGenerating = true
      if (!this.stages[stepIndex]) {
        const stageDefs = [
          { id: 'analyze', name: '视频分析', icon: 'el-icon-view' },
          { id: 'script', name: '生成脚本', icon: 'el-icon-document' },
          { id: 'preview', name: '首帧预览', icon: 'el-icon-picture' },
          { id: 'shots', name: '分镜列表', icon: 'el-icon-film' },
          { id: 'video', name: '完整视频', icon: 'el-icon-video-play' }
        ]
        const def = stageDefs[stepIndex]
        this.stages[stepIndex] = { id: def.id, name: def.name, icon: def.icon, status: 'processing', content: null, loading: true, error: null }
      } else {
        this.stages[stepIndex].status = 'processing'
        this.stages[stepIndex].loading = true
      }
      this.stages = [...this.stages]
      this.currentStep = stepIndex + 1
      try {
        const res = await this.runStage(stepIndex)
        if (res.taskId) {
          this.stages[stepIndex].taskId = res.taskId
          await this.pollTask(res.taskId, stepIndex)
        }
      } catch (e) {
        this.stages[stepIndex].status = 'failed'
        this.stages[stepIndex].error = e.message || '请求失败'
        this.stages = [...this.stages]
      }
      this.stages[stepIndex].loading = false
      this.stages = [...this.stages]
      this.isGenerating = false
    },
    handleEditStage(stageIndex) {
      this.stages = [...this.stages]
    },
    async handleRegenStage(stageIndex) {
      this.stages[stageIndex].status = 'processing'
      this.stages[stageIndex].loading = true
      this.stages[stageIndex].error = null
      this.stages = [...this.stages]
      try {
        const res = await this.runStage(stageIndex)
        if (res.taskId) {
          this.stages[stageIndex].taskId = res.taskId
          await this.pollTask(res.taskId, stageIndex)
        }
      } catch (e) {
        this.stages[stageIndex].status = 'failed'
        this.stages[stageIndex].error = e.message || '请求失败'
      }
      this.stages[stageIndex].loading = false
      this.stages = [...this.stages]
    }
  }
}
</script>

<style lang="scss" scoped>
.video-generate-app {
  display: flex;
  width: 100%;
  height: 100vh;
  overflow: hidden;
  font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;

  --c-bg:            #0f0f1a;
  --c-panel-bg:      #1a1a2e;
  --c-text:          #e0e0ee;
  --c-text-secondary:rgba(255,255,255,0.55);
  --c-text-muted:    rgba(255,255,255,0.30);
  --c-border:        rgba(255,255,255,0.08);
  --c-border-light:  rgba(255,255,255,0.05);
  --c-surface:       rgba(255,255,255,0.04);
  --c-surface-hover: rgba(255,255,255,0.08);
  --c-elevated:      rgba(255,255,255,0.06);
  --c-accent:        #6366f1;
  --c-accent-light:  #a5b4fc;
  --c-accent-grad:   linear-gradient(135deg, #6366f1, #8b5cf6);
  --c-icon:          rgba(255,255,255,0.35);
  --c-icon-hover:    #a5b4fc;
  --c-danger:        #f87171;
  --c-warning:       #fbbf24;
  --c-success:       #6ee7b7;
  --c-card-bg:       rgba(255,255,255,0.03);
  --c-card-border:   rgba(255,255,255,0.06);
  --c-card-hover:    rgba(255,255,255,0.06);
  --c-status-text:   rgba(255,255,255,0.3);
  --c-scrollbar:     rgba(255,255,255,0.06);
  --c-scrollbar-hov: rgba(255,255,255,0.15);
  --c-dim-alpha:     255, 255, 255;

  &[data-theme="light"] {
    --c-bg:            #f5f5f7;
    --c-panel-bg:      #fafbfc;
    --c-text:          #303133;
    --c-text-secondary:#606266;
    --c-text-muted:    #909399;
    --c-border:        #e4e7ed;
    --c-border-light:  #ebeef5;
    --c-surface:       #ffffff;
    --c-surface-hover: #f0f2f5;
    --c-elevated:      #f5f7fa;
    --c-accent:        #6366f1;
    --c-accent-light:  #8b5cf6;
    --c-accent-grad:   linear-gradient(135deg, #6366f1, #8b5cf6);
    --c-icon:          #909399;
    --c-icon-hover:    #6366f1;
    --c-danger:        #f56c6c;
    --c-warning:       #e6a23c;
    --c-success:       #67c23a;
    --c-card-bg:       #ffffff;
    --c-card-border:   #e4e7ed;
    --c-card-hover:    #f0f2ff;
    --c-status-text:   #909399;
    --c-scrollbar:     #dcdfe6;
    --c-scrollbar-hov: #c0c4cc;
    --c-dim-alpha:     0, 0, 0;
  }

  background: var(--c-bg);
  color: var(--c-text);
}

.theme-float-btn {
  position: absolute;
  top: 16px;
  right: 24px;
  z-index: 10;
  width: 38px;
  height: 38px;
  border-radius: 12px;
  border: 1px solid var(--c-border);
  background: var(--c-surface);
  color: var(--c-icon);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.2s ease;
  backdrop-filter: blur(8px);

  &:hover {
    background: var(--c-surface-hover);
    color: var(--c-warning);
    border-color: rgba(var(--c-dim-alpha), 0.2);
    transform: scale(1.06);
  }
  &:active { transform: scale(0.95); }
}
</style>
```

---

### Task 4: VideoInputPanel — Left Panel Container

**Files:**
- Create: `src/views/video-generate/components/VideoInputPanel.vue`

- [ ] **Step 1: Create the left panel container**

```vue
<template>
  <aside class="input-panel">
    <div class="panel-header">
      <h2 class="panel-title">视频生成</h2>
      <span class="panel-subtitle">AI Video Generator</span>
    </div>

    <div class="panel-section">
      <label class="section-label">参考视频</label>
      <ReferenceVideo :value="referenceVideo" @input="$emit('update:reference-video', $event)" />
    </div>

    <div class="panel-section">
      <label class="section-label">脚本 / 描述</label>
      <ScriptInput :value="scriptText" @input="$emit('update:script-text', $event)" />
    </div>

    <div class="panel-section">
      <label class="section-label">视频时长</label>
      <DurationSelector :value="duration" @input="$emit('update:duration', $event)" />
    </div>

    <div class="panel-section">
      <ModeToggle
        :mode="mode"
        :current-step="currentStep"
        :is-generating="isGenerating"
        @update:mode="$emit('update:mode', $event)"
        @start="$emit('start')"
        @manual-step="$emit('manual-step', $event)"
      />
    </div>

    <div class="panel-footer">
      <span class="footer-brand">AI Video Studio</span>
    </div>
  </aside>
</template>

<script>
import ReferenceVideo from './ReferenceVideo.vue'
import ScriptInput from './ScriptInput.vue'
import DurationSelector from './DurationSelector.vue'
import ModeToggle from './ModeToggle.vue'

export default {
  name: 'VideoInputPanel',
  components: { ReferenceVideo, ScriptInput, DurationSelector, ModeToggle },
  props: {
    referenceVideo: { type: Object, default: null },
    scriptText: { type: String, default: '' },
    duration: { type: Number, default: 30 },
    mode: { type: String, default: 'auto' },
    currentStep: { type: Number, default: 0 },
    isGenerating: { type: Boolean, default: false }
  }
}
</script>

<style lang="scss" scoped>
.input-panel {
  width: 380px;
  height: 100%;
  background: var(--c-panel-bg);
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  border-right: 1px solid var(--c-border);
  overflow-y: auto;

  &::-webkit-scrollbar { width: 3px; }
  &::-webkit-scrollbar-thumb { background: var(--c-scrollbar); border-radius: 2px; }
}

.panel-header {
  padding: 24px 20px 16px;
}

.panel-title {
  font-size: 20px;
  font-weight: 600;
  margin: 0;
  color: var(--c-text);
  letter-spacing: -0.3px;
}

.panel-subtitle {
  font-size: 11.5px;
  color: var(--c-text-muted);
  margin-top: 2px;
  display: block;
}

.panel-section {
  padding: 12px 20px;
}

.section-label {
  font-size: 12px;
  font-weight: 500;
  color: var(--c-text-secondary);
  margin-bottom: 8px;
  display: block;
  letter-spacing: 0.3px;
}

.panel-footer {
  margin-top: auto;
  padding: 16px 20px;
  border-top: 1px solid var(--c-border-light);
}

.footer-brand {
  font-size: 12px;
  color: var(--c-text-muted);
  font-weight: 500;
  letter-spacing: 0.3px;
}
</style>
```

---

### Task 5: ReferenceVideo — Upload + URL Input

**Files:**
- Create: `src/views/video-generate/components/ReferenceVideo.vue`

- [ ] **Step 1: Create reference video component**

```vue
<template>
  <div class="ref-video">
    <div v-if="!video" class="ref-placeholder">
      <el-upload
        class="upload-area"
        action="#"
        :auto-upload="false"
        :show-file-list="false"
        accept=".mp4,.mov"
        :before-upload="handleBeforeUpload"
      >
        <div class="upload-trigger">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="24" height="24">
            <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/>
          </svg>
          <span class="upload-text">上传参考视频</span>
          <span class="upload-hint">mp4 / mov，最大 200MB</span>
        </div>
      </el-upload>
      <div class="url-row">
        <el-input v-model="urlInput" placeholder="或粘贴视频链接" size="small" class="url-input" @keyup.enter.native="handleUrlSubmit" />
        <el-button size="small" :disabled="!urlInput.trim()" @click="handleUrlSubmit">确认</el-button>
      </div>
    </div>

    <div v-else class="ref-preview">
      <video :src="video.url" class="preview-video" muted @loadeddata="onLoaded" />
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
export default {
  name: 'ReferenceVideo',
  props: { value: { type: Object, default: null } },
  data() {
    return { urlInput: '' }
  },
  computed: {
    video() { return this.value }
  },
  methods: {
    handleBeforeUpload(file) {
      const maxSize = 200 * 1024 * 1024
      if (file.size > maxSize) { this.$message.error('视频大小不能超过 200MB'); return false }
      const url = URL.createObjectURL(file)
      this.$emit('input', { file, url, name: file.name })
      return false
    },
    handleUrlSubmit() {
      const url = this.urlInput.trim()
      if (!url) return
      this.$emit('input', { file: null, url, name: url.split('/').pop() })
      this.urlInput = ''
    },
    removeVideo() {
      this.$emit('input', null)
    },
    onLoaded() {}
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
</style>
```

---

### Task 6: ScriptInput — Textarea

**Files:**
- Create: `src/views/video-generate/components/ScriptInput.vue`

- [ ] **Step 1: Create script input component**

```vue
<template>
  <div class="script-input">
    <el-input
      type="textarea"
      :value="value"
      @input="$emit('input', $event)"
      :rows="5"
      placeholder="输入视频脚本、画面描述或任何创意想法..."
      class="script-textarea"
    />
    <div class="script-footer">
      <span class="char-count">{{ (value || '').length }} 字</span>
    </div>
  </div>
</template>

<script>
export default {
  name: 'ScriptInput',
  props: { value: { type: String, default: '' } }
}
</script>

<style lang="scss" scoped>
.script-input { width: 100%; }

.script-textarea ::v-deep textarea {
  background: var(--c-surface);
  border-color: var(--c-border);
  color: var(--c-text);
  border-radius: 10px;
  font-size: 13px;
  font-family: inherit;
  resize: vertical;
  &::placeholder { color: var(--c-text-muted); }
  &:focus { border-color: rgba(var(--c-dim-alpha), 0.2); }
}

.script-footer {
  display: flex;
  justify-content: flex-end;
  margin-top: 4px;
}

.char-count {
  font-size: 11px;
  color: var(--c-text-muted);
}
</style>
```

---

### Task 7: DurationSelector — Slider + Input

**Files:**
- Create: `src/views/video-generate/components/DurationSelector.vue`

- [ ] **Step 1: Create duration selector component**

```vue
<template>
  <div class="duration-selector">
    <div class="duration-row">
      <el-slider
        :value="value"
        @input="$emit('input', $event)"
        :min="5"
        :max="120"
        :step="5"
        :disabled="disabled"
        class="duration-slider"
        :show-tooltip="true"
      />
      <el-input-number
        :value="value"
        @input="$emit('input', $event)"
        :min="5"
        :max="120"
        :step="5"
        :disabled="disabled"
        size="small"
        class="duration-input"
      />
    </div>
    <span class="duration-label">秒</span>
  </div>
</template>

<script>
export default {
  name: 'DurationSelector',
  props: {
    value: { type: Number, default: 30 },
    disabled: { type: Boolean, default: false }
  }
}
</script>

<style lang="scss" scoped>
.duration-selector {
  display: flex;
  align-items: center;
  gap: 10px;
}

.duration-row {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 14px;
}

.duration-slider { flex: 1; }

.duration-slider ::v-deep .el-slider__runway {
  background: var(--c-surface-hover);
}
.duration-slider ::v-deep .el-slider__bar {
  background: var(--c-accent-grad);
}
.duration-slider ::v-deep .el-slider__button {
  border-color: var(--c-accent);
}

.duration-input { width: 90px; }

.duration-input ::v-deep .el-input__inner {
  background: var(--c-surface);
  border-color: var(--c-border);
  color: var(--c-text);
}

.duration-label {
  font-size: 13px;
  color: var(--c-text-muted);
}
</style>
```

---

### Task 8: ModeToggle — Mode Switch + Action Buttons

**Files:**
- Create: `src/views/video-generate/components/ModeToggle.vue`

- [ ] **Step 1: Create mode toggle component**

```vue
<template>
  <div class="mode-toggle">
    <div class="mode-switch">
      <button
        :class="['mode-btn', { active: mode === 'auto' }]"
        @click="$emit('update:mode', 'auto')"
      >一键生成</button>
      <button
        :class="['mode-btn', { active: mode === 'manual' }]"
        @click="$emit('update:mode', 'manual')"
      >手动推进</button>
    </div>

    <div v-if="mode === 'auto'" class="action-area">
      <button class="start-btn" :disabled="isGenerating" @click="$emit('start')">
        <svg v-if="!isGenerating" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18">
          <polygon points="5 3 19 12 5 21 5 3"/>
        </svg>
        <span v-if="isGenerating" class="btn-spinner"></span>
        {{ isGenerating ? '生成中...' : '开始生成' }}
      </button>
    </div>

    <div v-else class="action-area">
      <div class="step-list">
        <button
          v-for="(step, i) in steps"
          :key="i"
          :class="stepBtnClass(i)"
          :disabled="isStepDisabled(i)"
          @click="$emit('manual-step', i)"
        >
          <span class="step-num">{{ i + 1 }}</span>
          <span class="step-label">{{ step }}</span>
          <svg v-if="i < currentStep" class="step-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="14" height="14">
            <polyline points="20 6 9 17 4 12"/>
          </svg>
          <span v-if="isGenerating && currentStep === i + 1" class="step-spinner"></span>
        </button>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'ModeToggle',
  props: {
    mode: { type: String, default: 'auto' },
    currentStep: { type: Number, default: 0 },
    isGenerating: { type: Boolean, default: false }
  },
  data() {
    return {
      steps: ['分析参考视频', '生成脚本', '生成首帧', '拆分分镜', '渲染视频']
    }
  },
  methods: {
    stepBtnClass(i) {
      if (i < this.currentStep - 1) return 'step-btn done'
      if (this.isGenerating && i === this.currentStep - 1) return 'step-btn active'
      return 'step-btn'
    },
    isStepDisabled(i) {
      if (this.isGenerating) return true
      if (i > 0 && this.currentStep < i) return true
      return false
    }
  }
}
</script>

<style lang="scss" scoped>
.mode-toggle { width: 100%; }

.mode-switch {
  display: flex;
  background: var(--c-surface);
  border-radius: 10px;
  padding: 3px;
  margin-bottom: 16px;
}

.mode-btn {
  flex: 1;
  padding: 8px 12px;
  border: none;
  background: transparent;
  color: var(--c-text-muted);
  font-size: 13px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  font-family: inherit;
  &.active {
    background: var(--c-accent);
    color: #fff;
    font-weight: 500;
  }
  &:not(.active):hover { color: var(--c-text-secondary); }
}

.action-area { width: 100%; }

.start-btn {
  width: 100%;
  padding: 14px 24px;
  background: var(--c-accent-grad);
  color: #fff;
  border: none;
  border-radius: 12px;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  transition: all 0.2s;
  font-family: inherit;
  &:hover:not(:disabled) { transform: translateY(-1px); box-shadow: 0 4px 20px rgba(99,102,241,0.3); }
  &:disabled { opacity: 0.6; cursor: not-allowed; }
}

.btn-spinner {
  width: 18px; height: 18px;
  border: 2px solid rgba(255,255,255,0.3);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}

.step-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.step-btn {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  background: var(--c-surface);
  border: 1px solid var(--c-border);
  border-radius: 10px;
  color: var(--c-text-muted);
  font-size: 13px;
  cursor: pointer;
  transition: all 0.15s;
  font-family: inherit;
  &:hover:not(:disabled) { background: var(--c-surface-hover); color: var(--c-text); }

  &.active {
    border-color: var(--c-accent);
    color: var(--c-accent-light);
    .step-num { background: var(--c-accent); color: #fff; }
  }
  &.done {
    color: var(--c-success);
    border-color: rgba(110, 231, 183, 0.3);
    .step-num { background: rgba(110,231,183,0.2); color: var(--c-success); }
  }
  &:disabled { opacity: 0.5; cursor: not-allowed; }
}

.step-num {
  width: 22px; height: 22px;
  border-radius: 50%;
  background: var(--c-surface-hover);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  font-weight: 600;
  flex-shrink: 0;
}

.step-label { flex: 1; text-align: left; }
.step-check { flex-shrink: 0; }

.step-spinner {
  width: 14px; height: 14px;
  border: 2px solid var(--c-border);
  border-top-color: var(--c-accent);
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
  flex-shrink: 0;
}

@keyframes spin { to { transform: rotate(360deg); } }
</style>
```

---

### Task 9: VideoOutputArea — Right Waterfall Container

**Files:**
- Create: `src/views/video-generate/components/VideoOutputArea.vue`

- [ ] **Step 1: Create output area component**

```vue
<template>
  <main class="output-area" ref="scrollArea">
    <div class="output-inner">
      <div v-if="stages.length === 0" class="output-empty">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1" width="48" height="48">
          <polygon points="23 7 16 12 23 17 23 7"/>
          <rect x="1" y="5" width="15" height="14" rx="2" ry="2"/>
        </svg>
        <h3 class="empty-title">上传参考视频，开始创作</h3>
        <p class="empty-desc">在左侧面板上传参考视频、输入脚本或描述，AI 将为你生成匹配风格的分镜视频</p>
      </div>

      <template v-else>
        <OutputCard
          v-for="(stage, i) in stages"
          :key="i"
          :stage="stage"
          :index="i"
          :mode="mode"
          @edit="$emit('edit-stage', i)"
          @regen="$emit('regen-stage', i)"
        />
      </template>
    </div>
  </main>
</template>

<script>
import OutputCard from './OutputCard.vue'

export default {
  name: 'VideoOutputArea',
  components: { OutputCard },
  props: {
    stages: { type: Array, default: () => [] },
    mode: { type: String, default: 'auto' }
  },
  watch: {
    stages: {
      handler() {
        this.$nextTick(() => {
          const el = this.$refs.scrollArea
          if (el) el.scrollTop = el.scrollHeight
        })
      },
      deep: true
    }
  }
}
</script>

<style lang="scss" scoped>
.output-area {
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;

  &::-webkit-scrollbar { width: 5px; }
  &::-webkit-scrollbar-thumb {
    background: var(--c-scrollbar);
    border-radius: 3px;
    &:hover { background: var(--c-scrollbar-hov); }
  }
}

.output-inner {
  max-width: 820px;
  margin: 0 auto;
  padding: 32px 32px 80px;
}

.output-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 60vh;
  text-align: center;
  color: var(--c-text-muted);

  svg { stroke: rgba(var(--c-dim-alpha), 0.15); margin-bottom: 16px; }
}

.empty-title { font-size: 18px; color: var(--c-text-secondary); margin: 0 0 8px; }
.empty-desc { font-size: 13.5px; line-height: 1.6; margin: 0; max-width: 360px; }
</style>
```

---

### Task 10: OutputCard — Stage Result Card

**Files:**
- Create: `src/views/video-generate/components/OutputCard.vue`

- [ ] **Step 1: Create stage card component**

```vue
<template>
  <div :class="['output-card', statusClass]">
    <div class="card-header" @click="collapsed = !collapsed">
      <div class="header-left">
        <span class="stage-icon">
          <svg v-if="stage.status === 'completed'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="16" height="16">
            <polyline points="20 6 9 17 4 12"/>
          </svg>
          <span v-else-if="stage.loading" class="mini-spinner"></span>
          <svg v-else-if="stage.status === 'failed'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16">
            <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
          </svg>
          <span v-else class="stage-dot"></span>
        </span>
        <span class="stage-name">{{ stage.name }}</span>
      </div>
      <div class="header-right">
        <span v-if="stage.status === 'processing'" class="stage-status">生成中...</span>
        <span v-else-if="stage.status === 'completed'" class="stage-status done">完成</span>
        <span v-else-if="stage.status === 'failed'" class="stage-status failed">失败</span>
        <svg :class="['collapse-arrow', { open: !collapsed }]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14">
          <polyline points="6 9 12 15 18 9"/>
        </svg>
      </div>
    </div>

    <div v-show="!collapsed" class="card-body">
      <div v-if="stage.status === 'failed'" class="body-error">
        <p>{{ stage.error || '未知错误' }}</p>
      </div>

      <div v-else-if="stage.content" class="body-content">
        <!-- Text content: analysis, script -->
        <div v-if="isTextStage" class="content-text">
          <pre class="text-block">{{ stage.content }}</pre>
        </div>

        <!-- Image content: first frame -->
        <div v-else-if="stage.id === 'preview'" class="content-image">
          <el-image
            :src="stage.content"
            :preview-src-list="[stage.content]"
            fit="contain"
            class="preview-img"
          />
        </div>

        <!-- Shot list: grid of shot cards -->
        <div v-else-if="stage.id === 'shots'" class="content-shots">
          <div v-for="(shot, si) in stage.content" :key="si" class="shot-card">
            <div class="shot-thumb">
              <el-image v-if="shot.thumb" :src="shot.thumb" fit="cover" class="shot-img" />
              <div v-else class="shot-placeholder">{{ si + 1 }}</div>
            </div>
            <div class="shot-info">
              <span class="shot-index">分镜 {{ si + 1 }}</span>
              <p class="shot-prompt">{{ shot.prompt || shot }}</p>
            </div>
          </div>
        </div>

        <!-- Video content: full video -->
        <div v-else-if="stage.id === 'video'" class="content-video">
          <video :src="stage.content" controls class="final-video" />
        </div>
      </div>

      <div v-if="mode === 'manual' && (stage.status === 'completed' || stage.status === 'failed')" class="card-actions">
        <el-button v-if="isTextStage" size="small" icon="el-icon-edit" @click="$emit('edit')">编辑</el-button>
        <el-button size="small" icon="el-icon-refresh" @click="$emit('regen')">重新生成</el-button>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'OutputCard',
  props: {
    stage: { type: Object, required: true },
    index: { type: Number, default: 0 },
    mode: { type: String, default: 'auto' }
  },
  data() {
    return { collapsed: false }
  },
  computed: {
    statusClass() {
      if (this.stage.status === 'processing') return 'is-processing'
      if (this.stage.status === 'completed') return 'is-done'
      if (this.stage.status === 'failed') return 'is-error'
      return ''
    },
    isTextStage() {
      return ['analyze', 'script'].includes(this.stage.id)
    }
  }
}
</script>

<style lang="scss" scoped>
.output-card {
  background: var(--c-card-bg);
  border: 1px solid var(--c-card-border);
  border-radius: 14px;
  margin-bottom: 12px;
  transition: all 0.3s ease;
  animation: cardSlideIn 0.35s cubic-bezier(0.16, 1, 0.3, 1);

  &.is-processing { border-color: rgba(99,102,241,0.25); }
  &.is-done { border-color: var(--c-card-border); }
  &.is-error { border-color: rgba(248,113,113,0.3); }
}

@keyframes cardSlideIn {
  from { opacity: 0; transform: translateY(16px); }
  to   { opacity: 1; transform: translateY(0); }
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 18px;
  cursor: pointer;
  user-select: none;

  &:hover { background: rgba(var(--c-dim-alpha), 0.02); }
}

.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.stage-icon {
  width: 22px;
  height: 22px;
  display: flex;
  align-items: center;
  justify-content: center;
  stroke: var(--c-success);
}

.stage-dot {
  width: 8px; height: 8px;
  border-radius: 50%;
  background: var(--c-text-muted);
}

.mini-spinner {
  width: 16px; height: 16px;
  border: 2px solid var(--c-border);
  border-top-color: var(--c-accent);
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}

.stage-name {
  font-size: 14px;
  font-weight: 500;
  color: var(--c-text);
}

.header-right {
  display: flex;
  align-items: center;
  gap: 10px;
}

.stage-status {
  font-size: 12px;
  color: var(--c-text-muted);
  &.done { color: var(--c-success); }
  &.failed { color: var(--c-danger); }
}

.collapse-arrow {
  stroke: var(--c-icon);
  transition: transform 0.2s;
  &.open { transform: rotate(-180deg); }
}

.card-body {
  padding: 0 18px 18px;
}

.body-error {
  padding: 12px;
  background: rgba(248,113,113,0.08);
  border-radius: 8px;
  p { margin: 0; font-size: 13px; color: var(--c-danger); }
}

.body-content { width: 100%; }

.content-text {
  .text-block {
    background: rgba(var(--c-dim-alpha), 0.03);
    border: 1px solid var(--c-border-light);
    border-radius: 8px;
    padding: 14px;
    font-size: 13px;
    line-height: 1.7;
    color: var(--c-text-secondary);
    white-space: pre-wrap;
    word-break: break-word;
    font-family: inherit;
    margin: 0;
  }
}

.content-image {
  .preview-img {
    width: 100%;
    max-height: 400px;
    border-radius: 10px;
    overflow: hidden;
    background: #000;
    ::v-deep img { object-fit: contain; max-height: 400px; }
  }
}

.content-shots {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 10px;
}

.shot-card {
  background: rgba(var(--c-dim-alpha), 0.03);
  border: 1px solid var(--c-border-light);
  border-radius: 10px;
  overflow: hidden;
}

.shot-thumb {
  width: 100%;
  height: 120px;
  background: #000;
  display: flex;
  align-items: center;
  justify-content: center;

  .shot-img { width: 100%; height: 100%; ::v-deep img { object-fit: cover; } }
}

.shot-placeholder {
  font-size: 24px;
  font-weight: 600;
  color: rgba(var(--c-dim-alpha), 0.15);
}

.shot-info {
  padding: 10px 12px;
}

.shot-index {
  font-size: 11px;
  font-weight: 500;
  color: var(--c-accent-light);
}

.shot-prompt {
  margin: 4px 0 0;
  font-size: 12px;
  color: var(--c-text-muted);
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.content-video {
  .final-video {
    width: 100%;
    border-radius: 10px;
    background: #000;
    outline: none;
  }
}

.card-actions {
  display: flex;
  gap: 8px;
  margin-top: 14px;
  padding-top: 14px;
  border-top: 1px solid var(--c-border-light);
}

@keyframes spin { to { transform: rotate(360deg); } }
</style>
```

---

### Task 11: Wire It Up — Verify Build

**Files:** (none, verification only)

- [ ] **Step 1: Verify the project builds without errors**

Run: `cd c:\Users\Administrator\PycharmProjects\vue-admin-template-master && npm run dev`

Check that:
- No compilation errors in console
- `/video-generate` page loads correctly
- Sidebar shows "视频生成" entry
- Full-screen layout works (no sidebar/navbar visible on the page)

---

### Task 12: Commit

- [ ] **Step 1: Commit all changes**

```bash
git add src/api/videoGenerate.js
git add src/views/video-generate/
git add src/router/index.js
git commit -m "feat: add video generation page with dual-panel layout"
```
