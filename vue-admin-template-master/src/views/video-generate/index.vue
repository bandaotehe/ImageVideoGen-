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
      :aspect-ratio="aspectRatio"
      :max-segment-duration="maxSegmentDuration"
      :audio-enabled="audioEnabled"
      :stitch-mode="stitchMode"
      :fade-duration="fadeDuration"
      :mode="mode"
      :current-step="currentStep"
      :is-generating="isGenerating"
      :script-generating="scriptGenerating"
      @update:reference-video="referenceVideo = $event"
      @update:script-text="scriptText = $event"
      @update:duration="duration = $event"
      @update:aspect-ratio="aspectRatio = $event"
      @update:max-segment-duration="maxSegmentDuration = $event"
      @update:audio-enabled="audioEnabled = $event"
      @update:stitch-mode="stitchMode = $event"
      @update:fade-duration="fadeDuration = $event"
      @update:mode="handleModeSwitch"
      @reset="handleReset"
      @generate-script="handleGenerateScript"
      @start="handleStart"
      @manual-step="handleManualStep"
    />

    <VideoOutputArea
      :stages="stages"
      :mode="mode"
      :translating="translating"
      :regenerating-shot="regeneratingShot"
      :stitching="stitching"
      @edit-stage="handleEditStage"
      @translate-stage="handleTranslateStage"
      @translate-shot="handleTranslateShot"
      @translate-all-shots="handleTranslateAllShots"
      @regen-stage="handleRegenStage"
      @regen-shot="handleRegenShot"
      @restitch="handleRestitch"
    />
  </div>
</template>

<script>
import VideoInputPanel from './components/VideoInputPanel.vue'
import VideoOutputArea from './components/VideoOutputArea.vue'
import { analyzeVideo, generateScript, previewFrame, splitShots, renderVideo, getTaskStatus, generateScriptFromText, translateText, regenerateShot, restitchVideo } from '@/api/videoGenerate'

function getScriptText(stage) {
  if (!stage || !stage.content) return ''
  const c = stage.content
  return typeof c === 'string' ? c : (c.script || '')
}

function getShots(stage) {
  if (!stage || !stage.content) return []
  const c = stage.content
  return Array.isArray(c) ? c : (Array.isArray(c.shots) ? c.shots : [])
}

function getPreviewUrl(stage) {
  if (!stage || !stage.content) return ''
  const c = stage.content
  if (typeof c === 'string') return c
  return c.preview_image_url || ''
}

function getFirstShotPrompt(stage) {
  if (!stage || !stage.content) return ''
  const c = stage.content
  const shots = Array.isArray(c) ? c : (c.shots || [])
  return shots.length > 0 ? (shots[0].prompt || '') : ''
}

const THEME_KEY = 'video-generate-theme'
const STORAGE_KEY = 'video-generate-state'
const MAX_POLLS = 300

const STAGE_DEFS = [
  { id: 'analyze', name: '视频分析' },
  { id: 'script', name: '生成脚本' },
  { id: 'shots', name: '拆分分镜' },
  { id: 'preview', name: '首帧预览' },
  { id: 'video', name: '完整视频' }
]

function loadFromStorage() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw) return JSON.parse(raw)
  } catch (e) { /* ignore */ }
  return null
}

function saveToStorage(state) {
  try {
    const toSave = {
      referenceVideo: state.referenceVideo ? { url: state.referenceVideo.url, name: state.referenceVideo.name } : null,
      scriptText: state.scriptText,
      duration: state.duration,
      aspectRatio: state.aspectRatio,
      maxSegmentDuration: state.maxSegmentDuration,
      audioEnabled: state.audioEnabled,
      stitchMode: state.stitchMode,
      fadeDuration: state.fadeDuration,
      mode: state.mode,
      currentStep: state.currentStep,
      stages: state.stages
    }
    localStorage.setItem(STORAGE_KEY, JSON.stringify(toSave))
  } catch (e) { /* ignore */ }
}

const restored = loadFromStorage()

export default {
  name: 'VideoGenerate',
  components: { VideoInputPanel, VideoOutputArea },
  data() {
    return {
      theme: localStorage.getItem(THEME_KEY) || 'light',
      referenceVideo: (restored && restored.referenceVideo) || null,
      scriptText: (restored && restored.scriptText) || '',
      duration: (restored && restored.duration) || 30,
      aspectRatio: (restored && restored.aspectRatio) || '16:9',
      maxSegmentDuration: (restored && restored.maxSegmentDuration) || 5,
      audioEnabled: (restored && restored.audioEnabled) || false,
      stitchMode: (restored && restored.stitchMode) || 'crossfade',
      fadeDuration: (restored && restored.fadeDuration) || 0.5,
      mode: (restored && restored.mode) || 'auto',
      currentStep: (restored && restored.currentStep) || 0,
      isGenerating: false,
      scriptGenerating: false,
      translating: false,
      regeneratingShot: 0,
      stitching: false,
      stages: (restored && restored.stages) || []
    }
  },
  watch: {
    referenceVideo: { deep: true, handler() { this.debouncedSave() } },
    scriptText() { this.debouncedSave() },
    duration() { this.debouncedSave() },
    aspectRatio() { this.debouncedSave() },
    maxSegmentDuration() { this.debouncedSave() },
    mode() { this.debouncedSave() },
    currentStep() { this.debouncedSave() },
    stages: { deep: true, handler() { this.debouncedSave() } }
  },
  computed: {
    isDark() { return this.theme === 'dark' }
  },
  beforeDestroy() {
    this.isGenerating = false
  },
  methods: {
    debouncedSave() {
      clearTimeout(this._saveTimer)
      this._saveTimer = setTimeout(() => saveToStorage(this), 500)
    },
    clearStorage() {
      localStorage.removeItem(STORAGE_KEY)
    },
    handleReset() {
      this.$confirm('确定要清空所有内容吗？包括参考视频、脚本和已生成的结果。', '提示', {
        confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning'
      }).then(() => {
        this.referenceVideo = null
        this.scriptText = ''
        this.duration = 30
        this.aspectRatio = '16:9'
        this.maxSegmentDuration = 5
        this.mode = this.mode
        this.currentStep = 0
        this.isGenerating = false
        this.stages = []
        this.clearStorage()
      }).catch(() => {})
    },
    toggleTheme() {
      this.theme = this.isDark ? 'light' : 'dark'
      localStorage.setItem(THEME_KEY, this.theme)
    },
    async handleGenerateScript() {
      const input = this.scriptText.trim()
      if (!input) { this.$message.warning('请先输入一句话描述'); return }
      this.scriptGenerating = true
      try {
        const res = await generateScriptFromText({
          text: input,
          duration: this.duration,
          aspect_ratio: this.aspectRatio,
          max_segment_duration: this.maxSegmentDuration
        })
        const data = res.data || res
        this.scriptText = data.script || data.result || ''
        this.$message.success('脚本已生成')
      } catch (e) {
        this.$message.error('生成脚本失败')
      } finally {
        this.scriptGenerating = false
      }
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
      console.log(`[pollTask] START taskId=${taskId} stageIndex=${stageIndex} isGenerating=${this.isGenerating}`)
      let polls = 0
      while (polls < MAX_POLLS) {
        polls++
        await new Promise(r => setTimeout(r, 3000))
        if (!this.isGenerating) {
          console.log(`[pollTask] BREAK isGenerating=false polls=${polls}`)
          break
        }
        try {
          const res = await getTaskStatus(taskId)
          const data = res.data || res
          console.log(`[pollTask] polls=${polls} taskId=${taskId} status=${data.status} result=${!!data.result}`, JSON.stringify(data).slice(0, 200))
          if (data.status === 'completed') {
            console.log(`[pollTask] COMPLETED stageIndex=${stageIndex}`)
            this.stages[stageIndex].status = 'completed'
            this.stages[stageIndex].content = data.result
            this.stages[stageIndex].loading = false
            this.stages = [...this.stages]
            break
          }
          if (data.status === 'failed') {
            console.log(`[pollTask] FAILED stageIndex=${stageIndex}`)
            this.stages[stageIndex].status = 'failed'
            this.stages[stageIndex].error = data.message || '生成失败'
            this.stages[stageIndex].loading = false
            this.stages = [...this.stages]
            break
          }
        } catch (e) {
          console.error(`[pollTask] ERROR stageIndex=${stageIndex}`, e)
          this.stages[stageIndex].status = 'failed'
          this.stages[stageIndex].error = '查询任务状态失败'
          this.stages[stageIndex].loading = false
          this.stages = [...this.stages]
          break
        }
      }
      if (polls >= MAX_POLLS) {
        console.log(`[pollTask] TIMEOUT after ${polls} polls`)
        this.stages[stageIndex].status = 'failed'
        this.stages[stageIndex].error = '生成超时，请重试'
        this.stages[stageIndex].loading = false
        this.stages = [...this.stages]
      }
    },
    async handleStart() {
      if (!this.scriptText.trim()) { this.$message.warning('请输入脚本或描述'); return }
      this.isGenerating = true
      this.stages = STAGE_DEFS.map(s => ({ ...s, status: 'pending', content: null, loading: false, error: null }))

      for (let i = 0; i < STAGE_DEFS.length; i++) {
        this.currentStep = i + 1

        // Skip analyze step if no reference video — auto-generate style from text
        if (this.stages[i].id === 'analyze' && !this.referenceVideo) {
          this.stages[i].status = 'completed'
          this.stages[i].content = { analysis: 'No reference video — style generated from user text' }
          this.stages = [...this.stages]
          continue
        }

        this.stages[i].status = 'processing'
        this.stages[i].loading = true
        this.stages = [...this.stages]
        try {
          const res = await this.runStage(i)
          if (res.taskId) {
            this.stages[i].taskId = res.taskId
            await this.pollTask(res.taskId, i)
          } else if (res.data && res.data.shots) {
            // Direct result (e.g., auto-generated single shot — no API call)
            this.stages[i].status = 'completed'
            this.stages[i].content = res.data
            this.stages[i].loading = false
            this.stages = [...this.stages]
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
          return await analyzeVideo({ video_url: this.referenceVideo ? this.referenceVideo.url : '', duration: this.duration, aspect_ratio: this.aspectRatio, max_segment_duration: this.maxSegmentDuration })
        case 'script':
          return await generateScript({ video_url: this.referenceVideo ? this.referenceVideo.url : '', script: this.scriptText, duration: this.duration, aspect_ratio: this.aspectRatio, max_segment_duration: this.maxSegmentDuration })
        case 'shots':
          // If no splitting needed (max_segment >= total), auto-generate single shot
          if (this.maxSegmentDuration >= this.duration) {
            const script = getScriptText(this.stages[1])
            return { data: { shots: [{ shot_index: 1, prompt: script, duration: this.duration, description: '单镜完整视频' }] } }
          }
          return await splitShots({ script: getScriptText(this.stages[1]), duration: this.duration, max_segment_duration: this.maxSegmentDuration })
        case 'preview':
          return await previewFrame({ prompt: getFirstShotPrompt(this.stages[2]), duration: this.duration, aspect_ratio: this.aspectRatio })
        case 'video':
          return await renderVideo({ shots: getShots(this.stages[2]), duration: this.duration, aspect_ratio: this.aspectRatio, first_frame_url: getPreviewUrl(this.stages[3]), audio: this.audioEnabled, stitch_mode: this.stitchMode, fade_duration: this.fadeDuration })
        default:
          return {}
      }
    },
    async handleManualStep(stepIndex) {
      if (stepIndex === 0 && !this.referenceVideo) {
        // Auto-complete analyze step without API call
        const def = STAGE_DEFS[0]
        this.stages[0] = { id: def.id, name: def.name, status: 'completed', content: { analysis: 'No reference video — style generated from user text' }, loading: false, error: null }
        this.stages = [...this.stages]
        this.$message.info('已跳过视频分析（无参考视频），将基于文本生成风格')
        return
      }
      if (stepIndex === 1 && !this.scriptText.trim()) { this.$message.warning('请输入脚本或描述'); return }
      this.isGenerating = true
      if (!this.stages[stepIndex]) {
        const def = STAGE_DEFS[stepIndex]
        this.stages[stepIndex] = { id: def.id, name: def.name, status: 'processing', content: null, loading: true, error: null }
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
        } else if (res.data && res.data.shots) {
          this.stages[stepIndex].status = 'completed'
          this.stages[stepIndex].content = res.data
          this.stages[stepIndex].loading = false
          this.stages = [...this.stages]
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
      const stage = this.stages[stageIndex]
      if (!stage || !stage.content) return
      const content = typeof stage.content === 'string' ? stage.content : JSON.stringify(stage.content, null, 2)
      this.$prompt('编辑内容', '编辑 ' + stage.name, {
        confirmButtonText: '保存',
        cancelButtonText: '取消',
        inputType: 'textarea',
        inputValue: content
      }).then(({ value }) => {
        stage.content = value
        this.stages = [...this.stages]
      }).catch(() => {})
    },
    async handleTranslateStage(stageIndex) {
      const stage = this.stages[stageIndex]
      if (!stage || !stage.content) return
      const content = typeof stage.content === 'string' ? stage.content : (stage.content.script || JSON.stringify(stage.content))
      this.translating = true
      this.stages = [...this.stages]
      try {
        const res = await translateText({ text: content, target: 'zh' })
        const data = res.data || res
        stage.content = { script: data.translated, original: content }
        this.stages = [...this.stages]
        this.$message.success('翻译完成')
      } catch (e) {
        this.$message.error('翻译失败')
      } finally {
        this.translating = false
        this.stages = [...this.stages]
      }
    },
    async handleTranslateAllShots(stageIndex) {
      const stage = this.stages[stageIndex]
      if (!stage || !stage.content) return
      const shotsContent = stage.content
      const shots = shotsContent.shots || shotsContent
      if (!shots.length) return

      this.translating = true
      this.stages = [...this.stages]
      try {
        const prompts = shots.map(s => s.prompt || '').join('\n---\n')
        const res = await translateText({ text: prompts, target: 'zh' })
        const data = res.data || res
        const translatedParts = (data.translated || '').split(/\n---\n/)
        shots.forEach((s, i) => {
          if (translatedParts[i]) s.prompt = translatedParts[i].trim()
        })
        this.stages = [...this.stages]
        this.$message.success(`已翻译 ${Math.min(translatedParts.length, shots.length)} 个分镜`)
      } catch (e) {
        this.$message.error('批量翻译失败')
      } finally {
        this.translating = false
        this.stages = [...this.stages]
      }
    },
    async handleRestitch(stageIndex) {
      const stage = this.stages[stageIndex]
      if (!stage || !stage.content) return
      const shotsHash = (stage.content.clips && stage.content.clips[0] && stage.content.clips[0].clip_url || '')
        .match(/video_render\/([a-f0-9]+)\//)
      const hash = shotsHash ? shotsHash[1] : ''
      if (!hash) { this.$message.warning('无法找到分镜缓存, 请重新生成'); return }

      this.stitching = true
      this.isGenerating = true
      this.stages = [...this.stages]
      try {
        const res = await restitchVideo({ shots_hash: hash, stitch_mode: this.stitchMode, fade_duration: this.fadeDuration })
        const data = res.data || res
        if (data.taskId) {
          this.stages[stageIndex].taskId = data.taskId
          await this.pollTask(data.taskId, stageIndex)
          // Merge result with existing clips (backend may return new clip URLs)
          const newResult = this.stages[stageIndex].content || {}
          if (stage.content && stage.content.clips) {
            this.stages[stageIndex].content = { ...newResult, clips: newResult.clips || stage.content.clips }
          }
        }
        this.$message.success('重新拼接完成')
      } catch (e) {
        this.$message.error('拼接失败')
      } finally {
        this.stitching = false
        this.isGenerating = false
        this.stages = [...this.stages]
      }
    },
    async handleTranslateShot(stageIndex, shotIndex, shot) {
      const prompt = shot.prompt || ''
      if (!prompt) return
      this.translating = true
      this.stages = [...this.stages]
      try {
        const res = await translateText({ text: prompt, target: 'zh' })
        const data = res.data || res
        const shotsContent = this.stages[stageIndex].content
        const shots = shotsContent.shots || shotsContent
        if (shots[shotIndex]) {
          shots[shotIndex].prompt = data.translated
          this.stages = [...this.stages]
        }
        this.$message.success('翻译完成')
      } catch (e) {
        this.$message.error('翻译失败')
      } finally {
        this.translating = false
        this.stages = [...this.stages]
      }
    },
    async handleRegenShot(stageIndex, clip) {
      if (!clip || !clip.prompt) return
      this.regeneratingShot = clip.shot_index
      this.stages = [...this.stages]
      try {
        // Get reference image: last frame of previous clip, or first_frame_url
        let refImage = ''
        const videoContent = this.stages[stageIndex].content
        const clips = videoContent.clips || []
        if (clip.shot_index > 1 && clips[clip.shot_index - 2]) {
          // Use previous clip's URL as reference — backend extracts the last frame
          refImage = clips[clip.shot_index - 2].clip_url || ''
        } else {
          // First shot: use preview frame
          refImage = getPreviewUrl(this.stages[2])
        }

        const res = await regenerateShot({
          shot_index: clip.shot_index,
          prompt: clip.prompt,
          shot_duration: clip.duration || 3,
          aspect_ratio: this.aspectRatio,
          reference_image: refImage,
          shots_hash: clips._hash || '',
          audio: this.audioEnabled,
        })
        const data = res.data || res
        if (data.taskId) {
          await this.pollTask(data.taskId, stageIndex)
          // Update clip info from result
          const newClips = (this.stages[stageIndex].content.clips || []).map(c => {
            if (c.shot_index === clip.shot_index) {
              return { ...c, ...data.result?.clips?.[0], is_reused: false }
            }
            return c
          })
          this.stages[stageIndex].content = { ...videoContent, clips: newClips }
        }
        this.$message.success(`分镜 ${clip.shot_index} 已重新生成`)
      } catch (e) {
        this.$message.error('重新生成失败')
      } finally {
        this.regeneratingShot = 0
        this.stages = [...this.stages]
      }
    },
    async handleRegenStage(stageIndex) {
      this.isGenerating = true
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
      this.isGenerating = false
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
