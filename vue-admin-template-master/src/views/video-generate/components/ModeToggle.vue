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
      steps: ['分析参考视频', '生成脚本', '拆分分镜', '生成首帧', '渲染视频']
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
