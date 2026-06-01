<template>
  <main class="output-area" ref="scrollArea">
    <div class="output-inner">
      <div v-if="stages.length === 0" class="output-empty">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1" width="48" height="48">
          <polygon points="23 7 16 12 23 17 23 7"/>
          <rect x="1" y="5" width="15" height="14" rx="2" ry="2"/>
        </svg>
        <h3 class="empty-title">输入脚本或描述，开始创作</h3>
        <p class="empty-desc">在左侧面板输入脚本文本，AI 将为你生成分镜视频。上传参考视频可匹配特定风格（可选）</p>
      </div>

      <template v-else>
        <OutputCard
          v-for="(stage, i) in stages"
          :key="i"
          :stage="stage"
          :index="i"
          :mode="mode"
          :translating="translating"
          :regenerating-shot="regeneratingShot"
          :stitching="stitching"
          @edit="$emit('edit-stage', i)"
          @translate="$emit('translate-stage', i)"
          @translate-all="$emit('translate-all-shots', i)"
          @regen-shot="(clip) => $emit('regen-shot', i, clip)"
          @restitch="$emit('restitch', i)"
          @translate-shot="(shot, si) => $emit('translate-shot', i, si, shot)"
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
    mode: { type: String, default: 'auto' },
    translating: { type: Boolean, default: false },
    regeneratingShot: { type: Number, default: 0 },
    stitching: { type: Boolean, default: false }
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
