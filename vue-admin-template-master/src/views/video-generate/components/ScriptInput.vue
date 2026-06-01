<template>
  <div class="script-input">
    <el-input
      type="textarea"
      :value="value"
      @input="$emit('input', $event)"
      :rows="5"
      placeholder="输入一句话描述，点击下方按钮 AI 自动生成视频脚本..."
      class="script-textarea"
    />
    <div class="script-footer">
      <button class="generate-script-btn" :disabled="generating" @click="$emit('generate')">
        <svg v-if="!generating" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="14" height="14">
          <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>
        </svg>
        <span v-if="generating" class="btn-spinner"></span>
        {{ generating ? '生成中...' : 'AI 生成脚本' }}
      </button>
      <span class="char-count">{{ (value || '').length }} 字</span>
    </div>
  </div>
</template>

<script>
export default {
  name: 'ScriptInput',
  props: {
    value: { type: String, default: '' },
    generating: { type: Boolean, default: false }
  }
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
  justify-content: space-between;
  align-items: center;
  margin-top: 8px;
}

.generate-script-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px;
  background: rgba(99,102,241,0.12);
  border: 1px solid rgba(99,102,241,0.25);
  border-radius: 8px;
  color: var(--c-accent-light);
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s;
  font-family: inherit;
  &:hover:not(:disabled) { background: rgba(99,102,241,0.2); border-color: rgba(99,102,241,0.4); }
  &:disabled { opacity: 0.6; cursor: not-allowed; }
}

.btn-spinner {
  width: 14px; height: 14px;
  border: 2px solid rgba(165,180,252,0.3);
  border-top-color: var(--c-accent-light);
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}

@keyframes spin { to { transform: rotate(360deg); } }

.char-count {
  font-size: 11px;
  color: var(--c-text-muted);
}
</style>
