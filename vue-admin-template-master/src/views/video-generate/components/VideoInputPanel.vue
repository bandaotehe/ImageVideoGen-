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
      <ScriptInput :value="scriptText" :generating="scriptGenerating" @input="$emit('update:script-text', $event)" @generate="$emit('generate-script')" />
    </div>

    <div class="panel-section">
      <label class="section-label">视频时长</label>
      <DurationSelector :value="duration" @input="$emit('update:duration', $event)" />
    </div>

    <div class="panel-section">
      <label class="section-label">视频设置</label>
      <VideoSettings
        :aspect-ratio="aspectRatio"
        :max-segment-duration="maxSegmentDuration"
        :audio-enabled="audioEnabled"
        :stitch-mode="stitchMode"
        :fade-duration="fadeDuration"
        @update:aspect-ratio="$emit('update:aspect-ratio', $event)"
        @update:max-segment-duration="$emit('update:max-segment-duration', $event)"
        @update:audio-enabled="$emit('update:audio-enabled', $event)"
        @update:stitch-mode="$emit('update:stitch-mode', $event)"
        @update:fade-duration="$emit('update:fade-duration', $event)"
      />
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
      <button class="reset-btn" @click="$emit('reset')">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="14" height="14">
          <polyline points="1 4 1 10 7 10"/><path d="M3.51 15a9 9 0 102.13-9.36L1 10"/>
        </svg>
        清空全部
      </button>
    </div>
  </aside>
</template>

<script>
import ReferenceVideo from './ReferenceVideo.vue'
import ScriptInput from './ScriptInput.vue'
import DurationSelector from './DurationSelector.vue'
import VideoSettings from './VideoSettings.vue'
import ModeToggle from './ModeToggle.vue'

export default {
  name: 'VideoInputPanel',
  components: { ReferenceVideo, ScriptInput, DurationSelector, VideoSettings, ModeToggle },
  props: {
    referenceVideo: { type: Object, default: null },
    scriptText: { type: String, default: '' },
    duration: { type: Number, default: 30 },
    aspectRatio: { type: String, default: '16:9' },
    maxSegmentDuration: { type: Number, default: 5 },
    audioEnabled: { type: Boolean, default: false },
    stitchMode: { type: String, default: 'crossfade' },
    fadeDuration: { type: Number, default: 0.5 },
    mode: { type: String, default: 'auto' },
    currentStep: { type: Number, default: 0 },
    isGenerating: { type: Boolean, default: false },
    scriptGenerating: { type: Boolean, default: false }
  }
}
</script>

<style lang="scss" scoped>
.input-panel {
  width: 420px;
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

.reset-btn {
  width: 100%;
  padding: 10px 16px;
  border: 1px solid var(--c-border);
  border-radius: 10px;
  background: var(--c-surface);
  color: var(--c-text-muted);
  font-size: 13px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  transition: all 0.2s;
  font-family: inherit;

  &:hover {
    background: rgba(248,113,113,0.08);
    border-color: rgba(248,113,113,0.3);
    color: var(--c-danger);
  }
}
</style>
