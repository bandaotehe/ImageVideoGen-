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
        <div v-if="isTextStage" class="content-text">
          <pre class="text-block">{{ displayText }}</pre>
        </div>

        <div v-else-if="stage.id === 'preview'" class="content-image">
          <el-image
            :src="contentUrl"
            :preview-src-list="[contentUrl]"
            fit="contain"
            class="preview-img"
          />
        </div>

        <div v-else-if="stage.id === 'shots'" class="content-shots">
          <div v-for="(shot, si) in contentData.shots || contentData" :key="si" class="shot-card">
            <div class="shot-thumb">
              <el-image v-if="shot.thumb" :src="shot.thumb" fit="cover" class="shot-img" />
              <div v-else class="shot-placeholder">{{ si + 1 }}</div>
            </div>
            <div class="shot-info">
              <div class="shot-header">
                <span class="shot-index">分镜 {{ si + 1 }}</span>
                <span class="shot-duration" v-if="shot.duration">{{ shot.duration }}s</span>
                <button class="shot-translate-btn" :disabled="translating" @click="$emit('translate-shot', shot, si)">
                  {{ translating ? '...' : '翻译' }}
                </button>
              </div>
              <p class="shot-prompt">{{ shot.prompt || shot }}</p>
            </div>
          </div>
        </div>

        <div v-else-if="stage.id === 'video'" class="content-video">
          <video v-if="contentUrl" :key="contentUrl" :src="contentUrl" controls class="final-video" />
          <div v-if="videoClips.length" class="clips-list">
            <div class="clips-label">分镜片段（点击重新生成不满意的片段）</div>
            <div v-for="clip in videoClips" :key="clip.shot_index" class="clip-item">
              <div class="clip-info">
                <span class="clip-index">分镜 {{ clip.shot_index }}</span>
                <span class="clip-duration" v-if="clip.duration">{{ clip.duration }}s</span>
                <span class="clip-reused" v-if="clip.is_reused">♻ 复用</span>
              </div>
              <video :src="clip.clip_url" controls class="clip-video" />
              <p class="clip-prompt">{{ clip.prompt }}</p>
              <button class="clip-regen-btn" :disabled="regeneratingShot" @click="$emit('regen-shot', clip)">
                {{ regeneratingShot === clip.shot_index ? '生成中...' : '重新生成此段' }}
              </button>
            </div>
          </div>
        </div>
      </div>

      <div v-if="(stage.status === 'completed' || stage.status === 'failed')" class="card-actions">
        <el-button v-if="isTextStage" size="small" icon="el-icon-edit" @click="$emit('edit')">编辑</el-button>
        <el-button v-if="isTextStage" size="small" :disabled="translating" @click="$emit('translate')">
          {{ translating ? '翻译中...' : '翻译' }}
        </el-button>
        <el-button v-if="stage.id === 'shots'" size="small" :disabled="translating" @click="$emit('translate-all')">
          {{ translating ? '翻译中...' : '翻译全部' }}
        </el-button>
        <el-button v-if="stage.id === 'video' && !stitching" size="small" icon="el-icon-video-play" @click="$emit('restitch')">重新拼接</el-button>
        <el-button v-if="stage.id === 'video' && stitching" size="small" disabled>拼接中...</el-button>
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
    mode: { type: String, default: 'auto' },
    translating: { type: Boolean, default: false },
    regeneratingShot: { type: Number, default: 0 },
    stitching: { type: Boolean, default: false }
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
    },
    contentData() {
      return this.stage.content
    },
    contentUrl() {
      const c = this.stage.content
      if (!c) return ''
      if (typeof c === 'string') return c
      return c.preview_image_url || c.video_url || c.image_url || ''
    },
    displayText() {
      const c = this.stage.content
      if (!c) return ''
      if (typeof c === 'string') return c
      if (c.script) return c.script
      if (c.analysis) return c.analysis
      return JSON.stringify(c, null, 2)
    },
    videoClips() {
      const c = this.stage.content
      if (!c) return []
      const clips = c.clips || []
      if (Array.isArray(clips) && clips.length) return clips
      // fallback: if clips not in result, try contentUrl only
      return []
    }
  },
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

.shot-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.shot-index {
  font-size: 11px;
  font-weight: 500;
  color: var(--c-accent-light);
}

.shot-duration {
  font-size: 10px;
  color: var(--c-text-muted);
  background: rgba(var(--c-dim-alpha), 0.05);
  padding: 1px 6px;
  border-radius: 4px;
}

.shot-translate-btn {
  margin-left: auto;
  background: none;
  border: 1px solid var(--c-border);
  border-radius: 4px;
  color: var(--c-text-muted);
  font-size: 10px;
  padding: 2px 8px;
  cursor: pointer;
  font-family: inherit;
  transition: all 0.15s;
  &:hover:not(:disabled) { border-color: var(--c-accent); color: var(--c-accent-light); }
  &:disabled { opacity: 0.5; cursor: not-allowed; }
}

.shot-prompt {
  margin: 0;
  font-size: 12px;
  color: var(--c-text-secondary);
  line-height: 1.6;
  word-break: break-word;
  white-space: pre-wrap;
}

.content-video {
  .final-video {
    width: 100%;
    border-radius: 10px;
    background: #000;
    outline: none;
    margin-bottom: 16px;
  }
}

.clips-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.clips-label {
  font-size: 12px;
  color: var(--c-text-muted);
  margin-bottom: 4px;
}

.clip-item {
  background: rgba(var(--c-dim-alpha), 0.03);
  border: 1px solid var(--c-border-light);
  border-radius: 10px;
  overflow: hidden;
}

.clip-info {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: rgba(var(--c-dim-alpha), 0.02);
}

.clip-index {
  font-size: 11px;
  font-weight: 500;
  color: var(--c-accent-light);
}

.clip-duration {
  font-size: 10px;
  color: var(--c-text-muted);
  background: rgba(var(--c-dim-alpha), 0.05);
  padding: 1px 6px;
  border-radius: 4px;
}

.clip-reused {
  font-size: 10px;
  color: var(--c-success);
  margin-left: auto;
}

.clip-video {
  width: 100%;
  max-height: 200px;
  background: #000;
  outline: none;
  display: block;
}

.clip-prompt {
  margin: 0;
  padding: 8px 12px;
  font-size: 11px;
  color: var(--c-text-muted);
  line-height: 1.5;
  word-break: break-word;
}

.clip-regen-btn {
  width: 100%;
  padding: 8px;
  border: none;
  border-top: 1px solid var(--c-border-light);
  background: transparent;
  color: var(--c-text-muted);
  font-size: 12px;
  cursor: pointer;
  font-family: inherit;
  transition: all 0.15s;
  &:hover:not(:disabled) { background: rgba(99,102,241,0.08); color: var(--c-accent-light); }
  &:disabled { opacity: 0.5; cursor: not-allowed; }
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
