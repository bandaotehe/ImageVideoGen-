<template>
  <div class="video-settings">
    <div class="setting-row">
      <span class="setting-label">有声视频</span>
      <el-switch :value="audioEnabled" @input="$emit('update:audio-enabled', $event)" />
    </div>
    <div class="setting-row">
      <span class="setting-label">视频比例</span>
      <el-select :value="aspectRatio" @input="$emit('update:aspect-ratio', $event)" size="small" class="setting-select">
        <el-option v-for="opt in ratios" :key="opt.value" :label="opt.label" :value="opt.value" />
      </el-select>
    </div>
    <div class="setting-row">
      <span class="setting-label">每段最大秒数</span>
      <div class="segment-row">
        <el-slider
          :value="maxSegmentDuration"
          @input="$emit('update:max-segment-duration', $event)"
          :min="3"
          :max="15"
          :step="1"
          :marks="segmentMarks"
          class="segment-slider"
        />
        <el-input-number
          :value="maxSegmentDuration"
          @input="$emit('update:max-segment-duration', $event)"
          :min="3"
          :max="15"
          :step="1"
          size="small"
          class="segment-input"
        />
      </div>
    </div>
    <div class="setting-row">
      <span class="setting-label">拼接方式</span>
      <el-select :value="stitchMode" @input="$emit('update:stitch-mode', $event)" size="small" class="setting-select">
        <el-option label="直接拼接" value="concat" />
        <el-option label="交叉淡入淡出" value="crossfade" />
      </el-select>
    </div>
    <div class="setting-row" v-if="stitchMode === 'crossfade'">
      <span class="setting-label">过渡秒数</span>
      <el-input-number
        :value="fadeDuration"
        @input="$emit('update:fade-duration', $event)"
        :min="0.1"
        :max="2"
        :step="0.1"
        :precision="1"
        size="small"
        class="setting-select"
      />
    </div>
  </div>
</template>

<script>
export default {
  name: 'VideoSettings',
  props: {
    aspectRatio: { type: String, default: '16:9' },
    maxSegmentDuration: { type: Number, default: 5 },
    audioEnabled: { type: Boolean, default: false },
    stitchMode: { type: String, default: 'crossfade' },
    fadeDuration: { type: Number, default: 0.5 }
  },
  data() {
    return {
      ratios: [
        { label: '16:9 横屏', value: '16:9' },
        { label: '9:16 竖屏', value: '9:16' },
        { label: '1:1 方形', value: '1:1' },
        { label: '4:3 传统', value: '4:3' }
      ]
    }
  },
  computed: {
    segmentMarks() {
      const marks = {}
      for (let i = 3; i <= 15; i += 2) {
        marks[i] = i + 's'
      }
      return marks
    }
  }
}
</script>

<style lang="scss" scoped>
.video-settings { width: 100%; }

.setting-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
}

.setting-label {
  font-size: 13px;
  color: var(--c-text-secondary);
  flex-shrink: 0;
  margin-right: 12px;
}

.setting-select {
  width: 140px;
  ::v-deep .el-input__inner {
    background: var(--c-surface);
    border-color: var(--c-border);
    color: var(--c-text);
  }
}

.segment-row {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 10px;
}

.segment-slider {
  flex: 1;
  ::v-deep .el-slider__runway { background: var(--c-surface-hover); }
  ::v-deep .el-slider__bar { background: var(--c-accent-grad); }
  ::v-deep .el-slider__button { border-color: var(--c-accent); }
  ::v-deep .el-slider__marks-text { font-size: 10px; color: var(--c-text-muted); }
}

.segment-input {
  width: 100px;
  flex-shrink: 0;
  ::v-deep .el-input__inner {
    background: var(--c-surface);
    border-color: var(--c-border);
    color: var(--c-text);
  }
}
</style>
