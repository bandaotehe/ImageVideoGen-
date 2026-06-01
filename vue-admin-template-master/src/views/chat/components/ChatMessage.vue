<template>
  <div class="message-item" :class="message.role">
    <div class="message-avatar">
      <div v-if="message.role === 'user'" class="avatar-circle user-avatar">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="18" height="18">
          <path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2"/><circle cx="12" cy="7" r="4"/>
        </svg>
      </div>
      <div v-else class="avatar-circle ai-avatar">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="18" height="18">
          <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>
        </svg>
      </div>
    </div>
    <div class="message-body">
      <div class="message-content" :class="{ 'no-bg': message.role === 'assistant' }">
        <div v-if="message.role === 'assistant' && message.content" class="markdown-body" v-html="renderedContent" />
        <div v-else-if="message.content" class="text-content">{{ message.content }}</div>
        <!-- 空内容时不渲染气泡 -->
        <div v-if="message.role === 'assistant' && !message.content && (!message.images || message.images.length === 0)" class="thinking-text">
          <span class="dot-pulse"></span>
        </div>
        <div v-if="message.images && message.images.length > 0" class="image-content">
          <img
            v-for="(img, imgIndex) in message.images"
            :key="imgIndex"
            :src="img"
            alt="图片"
            @error="handleImageError"
            @click="$emit('preview-image', img)"
            class="clickable-image"
          >
        </div>
      </div>
      <div class="message-footer">
        <span class="message-time">{{ formatTime(message.created_at) }}</span>
        <span v-if="message.role === 'assistant' && message.content" class="message-actions">
          <button class="action-btn" title="复制" @click="copyContent">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="15" height="15">
              <rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 01-2-2V4a2 2 0 012-2h9a2 2 0 012 2v1"/>
            </svg>
          </button>
          <button class="action-btn" title="重新生成" @click="$emit('regenerate')">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="15" height="15">
              <polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 11-2.12-9.36L23 10"/>
            </svg>
          </button>
        </span>
      </div>
    </div>
  </div>
</template>

<script>
import { marked } from 'marked'

export default {
  name: 'ChatMessage',
  props: {
    message: {
      type: Object,
      required: true,
      default: () => ({ role: 'user', content: '', images: [], created_at: '' })
    }
  },
  computed: {
    renderedContent() {
      if (!this.message.content) return ''
      try {
        return marked.parse(this.message.content, { breaks: true, gfm: true })
      } catch (e) {
        return this.message.content.replace(/</g, '&lt;').replace(/>/g, '&gt;')
      }
    }
  },
  methods: {
    formatTime(timeStr) {
      if (!timeStr) return ''
      const date = new Date(timeStr)
      const now = new Date()
      const isToday = date.toDateString() === now.toDateString()
      const fmt = isToday
        ? { hour: '2-digit', minute: '2-digit' }
        : { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }
      return date.toLocaleString('zh-CN', fmt)
    },
    async copyContent() {
      try {
        await navigator.clipboard.writeText(this.message.content)
        this.$message.success('已复制')
      } catch (e) {
        this.$message.error('复制失败')
      }
    },
    handleImageError(e) {
      e.target.src = ''
      e.target.alt = '加载失败'
    }
  }
}
</script>

<style lang="scss" scoped>
.message-item {
  display: flex;
  margin-bottom: 28px;
  animation: fadeSlideIn 0.35s cubic-bezier(0.16, 1, 0.3, 1);

  &.user {
    flex-direction: row-reverse;

    .message-avatar { margin-left: 14px; }
    .message-body { align-items: flex-end; }

    .message-content {
      background: var(--c-user-msg-bg);
      color: var(--c-text);
      border-radius: 20px 20px 6px 20px;
      padding: 14px 20px;
    }

    .text-content { color: var(--c-text); }

    .message-footer { flex-direction: row-reverse; }
  }

  &.assistant {
    .message-avatar { margin-right: 14px; }

    .message-content {
      &.no-bg {
        background: transparent;
        padding: 0 4px;
      }
    }
  }
}

.avatar-circle {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;

  &.user-avatar {
    background: linear-gradient(135deg, #6366f1, #8b5cf6);
    color: #fff;
  }

  &.ai-avatar {
    background: linear-gradient(135deg, #10b981, #059669);
    color: #fff;
  }
}

.message-body {
  display: flex;
  flex-direction: column;
  max-width: 78%;
  min-width: 60px;
}

.message-content {
  line-height: 1.75;
  word-break: break-word;
}

.text-content {
  white-space: pre-wrap;
  font-size: 14.5px;
  color: var(--c-text);
  line-height: 1.75;
}

.thinking-text {
  display: flex;
  align-items: center;
  padding: 4px 0;
}

.dot-pulse {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--c-accent-light);
  animation: dotPulse 1.2s infinite ease-in-out;

  &::before, &::after {
    content: '';
    position: absolute;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--c-accent-light);
    animation: dotPulse 1.2s infinite ease-in-out;
  }

  &::before { left: -16px; animation-delay: -0.4s; }
  &::after { left: 16px; animation-delay: 0.4s; }
}

@keyframes dotPulse {
  0%, 80%, 100% { opacity: 0.2; transform: scale(0.6); }
  40% { opacity: 1; transform: scale(1); }
}

.markdown-body {
  font-size: 14.5px;
  color: var(--c-text);
  line-height: 1.8;

  :deep(p) { margin: 0 0 10px; }
  :deep(p:last-child) { margin-bottom: 0; }
  :deep(strong) { color: var(--c-text); font-weight: 600; }
  :deep(code) {
    background: rgba(var(--c-dim-alpha), 0.08);
    padding: 2px 7px;
    border-radius: 5px;
    font-size: 13px;
    font-family: 'SF Mono', 'Fira Code', 'Consolas', monospace;
    color: var(--c-accent-light);
  }
  :deep(pre) {
    background: #1a1a2e;
    border: 1px solid rgba(255,255,255,0.08);
    padding: 18px;
    border-radius: 12px;
    overflow-x: auto;
    margin: 12px 0;
    line-height: 1.65;

    code { background: transparent; padding: 0; color: #d4d4e0; font-size: 13px; }
  }
  :deep(ul), :deep(ol) { padding-left: 22px; margin: 8px 0; }
  :deep(li) { margin-bottom: 4px; }
  :deep(blockquote) {
    border-left: 3px solid var(--c-accent);
    padding-left: 14px;
    color: var(--c-text-secondary);
    margin: 10px 0;
  }
  :deep(table) {
    border-collapse: collapse;
    width: 100%;
    margin: 10px 0;
    font-size: 13.5px;

    th, td {
      border: 1px solid var(--c-border);
      padding: 8px 14px;
      text-align: left;
    }
    th { background: var(--c-surface); font-weight: 600; }
  }
  :deep(a) {
    color: var(--c-accent-light);
    text-decoration: none;
    &:hover { text-decoration: underline; }
  }
  :deep(h1), :deep(h2), :deep(h3), :deep(h4) {
    margin: 16px 0 10px;
    font-weight: 600;
    color: var(--c-text);
    line-height: 1.3;
  }
  :deep(h1) { font-size: 1.4em; }
  :deep(h2) { font-size: 1.2em; }
  :deep(hr) {
    border: none;
    border-top: 1px solid var(--c-border);
    margin: 16px 0;
  }
}

.image-content {
  margin-top: 10px;
  display: flex;
  flex-wrap: wrap;
  gap: 10px;

  .clickable-image {
    max-width: 220px;
    max-height: 220px;
    border-radius: 12px;
    cursor: pointer;
    object-fit: cover;
    border: 1px solid var(--c-border);
    transition: transform 0.2s, box-shadow 0.2s;

    &:hover {
      transform: scale(1.04);
      box-shadow: 0 4px 20px rgba(0,0,0,0.3);
    }
  }
}

.message-footer {
  display: flex;
  align-items: center;
  margin-top: 6px;
  padding: 0 4px;
  gap: 8px;
}

.message-time {
  font-size: 11.5px;
  color: rgba(255,255,255,0.25);
}

.message-actions {
  display: flex;
  gap: 3px;
  opacity: 0;
  transition: opacity 0.2s;
}

.action-btn {
  background: none;
  border: none;
  color: rgba(255,255,255,0.3);
  cursor: pointer;
  padding: 4px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  transition: all 0.15s;

  &:hover {
    color: #a5b4fc;
    background: rgba(255,255,255,0.06);
  }
}

.message-item:hover .message-actions {
  opacity: 1;
}

@keyframes fadeSlideIn {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
