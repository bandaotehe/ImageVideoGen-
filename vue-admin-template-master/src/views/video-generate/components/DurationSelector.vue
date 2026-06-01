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
        :marks="durationMarks"
        class="duration-slider"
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
  </div>
</template>

<script>
export default {
  name: 'DurationSelector',
  props: {
    value: { type: Number, default: 30 },
    disabled: { type: Boolean, default: false }
  },
  computed: {
    durationMarks() {
      const marks = {}
      for (let i = 5; i <= 120; i += 15) {
        marks[i] = i + 's'
      }
      return marks
    }
  }
}
</script>

<style lang="scss" scoped>
.duration-selector {
  width: 100%;
}

.duration-row {
  display: flex;
  align-items: center;
  gap: 14px;
}

.duration-slider {
  flex: 1;
  ::v-deep .el-slider__runway { background: var(--c-surface-hover); }
  ::v-deep .el-slider__bar { background: var(--c-accent-grad); }
  ::v-deep .el-slider__button { border-color: var(--c-accent); }
  ::v-deep .el-slider__marks-text { font-size: 11px; color: var(--c-text-muted); }
}

.duration-input {
  width: 110px;
  flex-shrink: 0;
  ::v-deep .el-input__inner {
    background: var(--c-surface);
    border-color: var(--c-border);
    color: var(--c-text);
  }
}
</style>
