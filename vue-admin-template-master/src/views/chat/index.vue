<template>
  <div class="chat-app" :data-theme="theme">
    <ChatSidebar
      :sessions="sessions"
      :current-id="currentSessionId"
      @select="handleSelectSession"
      @new-chat="handleNewChat"
      @delete="handleDeleteSession"
    />

    <main class="main-area">
      <button class="theme-float-btn" :title="isDark ? '切换到白天模式' : '切换到夜晚模式'" @click="toggleTheme">
        <svg v-if="isDark" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="17" height="17">
          <circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/>
        </svg>
        <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="17" height="17">
          <path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z"/>
        </svg>
      </button>
      <template v-if="currentMessages.length > 0">
        <div ref="messageArea" class="message-area">
          <div class="messages-inner">
            <ChatMessage
              v-for="(msg, i) in currentMessages"
              :key="i"
              :message="msg"
              @preview-image="previewImage"
              @regenerate="handleRegenerate"
            />
            <div v-if="isStreaming && streamingSessionId === currentSessionId" class="streaming-status">
              <span class="status-dot"></span>
              <span class="elapsed">{{ elapsedTime }}s</span>
              <button class="cancel-btn" @click="handleCancel">停止</button>
            </div>
            <div v-if="isLoading && !isStreaming" class="loading-hint">
              <div class="spinner"></div>
              <span>思考中...</span>
            </div>
          </div>
        </div>
        <ChatInput
          ref="bottomInput"
          v-model="inputText"
          :disabled="isStreaming"
          :is-streaming="isStreaming"
          :centered="false"
          @send="handleSend"
          @optimize-prompt="handleOptimizePrompt"
          @preview-image="previewImage"
          @cancel="handleCancel"
        />
      </template>

      <template v-else>
        <div class="welcome-page">
          <div class="welcome-inner">
            <div class="hero">
              <div class="logo-mark">
                <svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <defs>
                    <linearGradient id="lg1" x1="0" y1="0" x2="48" y2="48">
                      <stop offset="0%" stop-color="#6366f1"/>
                      <stop offset="50%" stop-color="#8b5cf6"/>
                      <stop offset="100%" stop-color="#a78bfa"/>
                    </linearGradient>
                  </defs>
                  <rect x="4" y="4" width="40" height="40" rx="12" fill="url(#lg1)" opacity="0.15"/>
                  <path d="M24 14l6 18H18l6-18z" fill="url(#lg1)" opacity="0.9"/>
                  <circle cx="24" cy="24" r="18" stroke="url(#lg1)" stroke-width="1.5" fill="none" opacity="0.3"/>
                </svg>
              </div>
              <h1 class="hero-title">有什么可以帮你？</h1>
              <p class="hero-desc">我是你的智能 AI 助手，支持文字对话、图片分析和图片生成</p>
            </div>

            <div class="quick-cards">
              <button class="quick-card" @click="setQuickPrompt('帮我写一份电商产品描述的框架')">
                <div class="qc-icon-wrap qc-write">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="20" height="20">
                    <path d="M11 4H4a2 2 0 00-2 2v14a2 2 0 002 2h14a2 2 0 002-2v-7"/>
                    <path d="M18.5 2.5a2.121 2.121 0 013 3L12 15l-4 1 1-4 9.5-9.5z"/>
                  </svg>
                </div>
                <div class="qc-text">
                  <div class="qc-title">文案撰写</div>
                  <div class="qc-desc">产品描述、广告文案、营销内容</div>
                </div>
              </button>
              <button class="quick-card" @click="setQuickPrompt('帮我分析这张图片中的产品特点')">
                <div class="qc-icon-wrap qc-analyze">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="20" height="20">
                    <circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
                    <line x1="11" y1="8" x2="11" y2="14"/><line x1="8" y1="11" x2="14" y2="11"/>
                  </svg>
                </div>
                <div class="qc-text">
                  <div class="qc-title">图片分析</div>
                  <div class="qc-desc">识别产品特征，提取视觉卖点</div>
                </div>
              </button>
              <button class="quick-card" @click="setQuickPrompt('帮我生成一张电商产品图，产品是白色运动鞋')">
                <div class="qc-icon-wrap qc-create">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="20" height="20">
                    <polygon points="12 2 22 8.5 22 15.5 12 22 2 15.5 2 8.5 12 2"/>
                    <line x1="12" y1="22" x2="12" y2="15.5"/><polyline points="22 8.5 12 15.5 2 8.5"/>
                  </svg>
                </div>
                <div class="qc-text">
                  <div class="qc-title">图片生成</div>
                  <div class="qc-desc">AI 生成电商产品图和广告素材</div>
                </div>
              </button>
              <button class="quick-card" @click="setQuickPrompt('帮我优化这段电商提示词：运动鞋 白色背景 质感高级')">
                <div class="qc-icon-wrap qc-optimize">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="20" height="20">
                    <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>
                  </svg>
                </div>
                <div class="qc-text">
                  <div class="qc-title">提示词优化</div>
                  <div class="qc-desc">优化你的图片生成提示词，提升出图质量</div>
                </div>
              </button>
            </div>

            <ChatInput
              v-model="inputText"
              :disabled="isStreaming"
              :is-streaming="isStreaming"
              :centered="true"
              @send="handleSend"
              @optimize-prompt="handleOptimizePrompt"
              @preview-image="previewImage"
              @cancel="handleCancel"
            />
          </div>
        </div>
      </template>
    </main>

    <el-image-viewer
      v-if="showImageViewer"
      :url-list="[previewImageUrl]"
      :on-close="closeImagePreview"
    />
  </div>
</template>

<script>
import { mapState, mapMutations, mapActions } from 'vuex'
import { optimizePrompt as optimizePromptApi } from '@/api/chat'
import ChatSidebar from './components/ChatSidebar.vue'
import ChatMessage from './components/ChatMessage.vue'
import ChatInput from './components/ChatInput.vue'
import ElImageViewer from 'element-ui/packages/image/src/image-viewer'

const THEME_KEY = 'chat-theme'

export default {
  name: 'ChatInfer',
  components: { ChatSidebar, ChatMessage, ChatInput, ElImageViewer },
  data() {
    return {
      inputText: '',
      showImageViewer: false,
      previewImageUrl: '',
      isLoading: false,
      theme: localStorage.getItem(THEME_KEY) || 'light'
    }
  },
  computed: {
    ...mapState('chat', [
      'sessions', 'currentSessionId', 'messages',
      'isStreaming', 'streamingSessionId', 'streamingContent', 'elapsedTime', 'error'
    ]),
    isDark() { return this.theme === 'dark' },
    currentMessages() {
      if (!this.currentSessionId) return []
      return this.messages[this.currentSessionId] || []
    },
  },
  watch: {
    streamingContent() { this.scrollToBottom() }
  },
  mounted() {
    this.fetchSessions().catch(() => {})
    this.restoreFromStorage()
    document.addEventListener('keydown', this.handleKeydown)
  },
  beforeDestroy() {
    document.removeEventListener('keydown', this.handleKeydown)
    this.STOP_ELAPSED()
  },
  methods: {
    ...mapMutations('chat', [
      'SET_CURRENT_SESSION', 'SET_MESSAGES', 'SET_STREAMING',
      'SET_ERROR', 'START_ELAPSED', 'STOP_ELAPSED', 'APPEND_MESSAGE', 'SAVE_TO_STORAGE'
    ]),
    ...mapActions('chat', [
      'fetchSessions', 'createSession', 'fetchMessages',
      'deleteSession', 'sendStreamMessage', 'cancelStream', 'restoreFromStorage'
    ]),

    toggleTheme() {
      this.theme = this.isDark ? 'light' : 'dark'
      localStorage.setItem(THEME_KEY, this.theme)
    },
    setQuickPrompt(text) {
      this.inputText = text
      this.$nextTick(() => {
        const input = this.$el.querySelector('textarea')
        if (input) input.focus()
      })
    },
    async loadSessionList() { try { await this.fetchSessions() } catch (e) { /* ignore */ } },
    handleNewChat() { this.SET_CURRENT_SESSION(null) },
    async handleSelectSession(sessionId) {
      this.SET_CURRENT_SESSION(sessionId)
      // 如果该会话正在streaming，直接使用本地store中的消息，不从服务端拉取
      // 因为服务端尚未保存streaming中的消息，会覆盖本地状态导致历史丢失
      if (this.streamingSessionId === sessionId && this.isStreaming) {
        this.scrollToBottom()
        return
      }
      this.isLoading = true
      try { await this.fetchMessages(sessionId) } catch (e) { this.$message.error('加载失败') }
      finally { this.isLoading = false; this.scrollToBottom() }
    },
    async handleDeleteSession(sessionId, _index) {
      try { await this.deleteSession(sessionId); this.$message.success('已删除'); await this.loadSessionList() }
      catch (e) { this.$message.error('删除失败') }
    },
    async handleSend({ message, images, ratio }) {
      if (!message || this.isStreaming) return
      this.inputText = ''; this.isLoading = true
      try {
        let sid = this.currentSessionId
        if (!sid) { const res = await this.createSession(); sid = res.session_id; this.SET_CURRENT_SESSION(sid); await this.loadSessionList() }
        this.APPEND_MESSAGE({ sessionId: sid, message: { role: 'user', content: message, images: images || [], ratio: ratio || '1:1', created_at: new Date().toISOString() } })
        this.APPEND_MESSAGE({ sessionId: sid, message: { role: 'assistant', content: '', images: [], created_at: new Date().toISOString() } })
        this.SAVE_TO_STORAGE(); this.scrollToBottom()
        await this.sendStreamMessage({ sessionId: sid, message, images: images || [], ratio: ratio || '1:1' })
        await this.loadSessionList(); await this.fetchMessages(sid)
      } catch (e) { if (e?.message) this.$message.error('发送失败: ' + e.message) }
      finally { this.isLoading = false; if (this.$refs.bottomInput) this.$refs.bottomInput.clearImages() }
    },
    handleCancel() { this.cancelStream() },
    async handleOptimizePrompt() {
      if (!this.inputText.trim()) { this.$message.warning('请先输入提示词'); return }
      if (this.isStreaming) return
      this.isLoading = true
      try {
        const res = await optimizePromptApi({ prompt: this.inputText.trim() })
        if (res.code === 20000) this.inputText = res.data?.optimized_prompt || res.optimized_prompt || ''
        this.$message.success('优化成功')
      } catch (e) { this.$message.error('优化失败') }
      finally { this.isLoading = false }
    },
    handleRegenerate() {
      const msgs = this.currentMessages
      if (msgs.length < 2) return
      const lastUser = [...msgs].reverse().find(m => m.role === 'user')
      if (lastUser) this.handleSend({ message: lastUser.content, images: lastUser.images || [], ratio: lastUser.ratio || '1:1' })
    },
    scrollToBottom() { this.$nextTick(() => { const el = this.$refs.messageArea; if (el) el.scrollTop = el.scrollHeight }) },
    previewImage(url) { if (!url) return; this.previewImageUrl = url; this.showImageViewer = true },
    closeImagePreview() { this.showImageViewer = false; this.previewImageUrl = '' },
    handleKeydown(e) { if ((e.key === 'Escape' || e.keyCode === 27) && this.showImageViewer) this.closeImagePreview() }
  }
}
</script>

<style lang="scss" scoped>
// ==========================================
// Design Token 体系 —— CSS Custom Properties
// ==========================================
.chat-app {
  // ---- 布局 ----
  display: flex;
  width: 100%;
  height: 100vh;
  overflow: hidden;
  font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;

  // ---- 默认值（暗色模式） ----
  --c-bg:            #0f0f1a;
  --c-sidebar-bg:    #1a1a2e;
  --c-text:          #e0e0ee;
  --c-text-secondary:rgba(255,255,255,0.55);
  --c-text-muted:    rgba(255,255,255,0.30);
  --c-border:        rgba(255,255,255,0.08);
  --c-border-light:  rgba(255,255,255,0.05);
  --c-surface:       rgba(255,255,255,0.04);
  --c-surface-hover: rgba(255,255,255,0.08);
  --c-elevated:      rgba(255,255,255,0.06);
  --c-user-msg-bg:   #2d2d3f;
  --c-input-bg:      rgba(255,255,255,0.04);
  --c-input-border:  rgba(255,255,255,0.08);
  --c-input-focus:   rgba(99,102,241,0.4);
  --c-input-shadow:  0 0 0 3px rgba(99,102,241,0.1), 0 4px 24px rgba(0,0,0,0.2);
  --c-card-bg:       rgba(255,255,255,0.03);
  --c-card-border:   rgba(255,255,255,0.06);
  --c-card-hover:    rgba(255,255,255,0.06);
  --c-accent:        #6366f1;
  --c-accent-light:  #a5b4fc;
  --c-accent-grad:   linear-gradient(135deg, #6366f1, #8b5cf6);
  --c-icon:          rgba(255,255,255,0.35);
  --c-icon-hover:    #a5b4fc;
  --c-scrollbar:     rgba(255,255,255,0.06);
  --c-scrollbar-hov: rgba(255,255,255,0.15);
  --c-danger:        #f87171;
  --c-danger-bg:     rgba(239,68,68,0.15);
  --c-warning:       #fbbf24;
  --c-success:       #6ee7b7;
  --c-pink:          #f9a8d4;
  --c-hero-title:    #e8e8f0;
  --c-status-text:   rgba(255,255,255,0.3);
  --c-spinner-track: rgba(255,255,255,0.08);
  --c-dim-alpha:     255, 255, 255;   // 基底色通道: 暗色=白, 浅色=黑

  // ---- 浅色模式覆写 ----
  &[data-theme="light"] {
    --c-bg:            #f5f5f7;
    --c-sidebar-bg:    #fafbfc;
    --c-text:          #303133;
    --c-text-secondary:#606266;
    --c-text-muted:    #909399;
    --c-border:        #e4e7ed;
    --c-border-light:  #ebeef5;
    --c-surface:       #ffffff;
    --c-surface-hover: #f0f2f5;
    --c-elevated:      #f5f7fa;
    --c-user-msg-bg:   #ede9fe;
    --c-input-bg:      #ffffff;
    --c-input-border:  #e4e7ed;
    --c-input-focus:   #6366f1;
    --c-input-shadow:  0 0 0 3px rgba(99,102,241,0.1), 0 2px 12px rgba(0,0,0,0.06);
    --c-card-bg:       #ffffff;
    --c-card-border:   #e4e7ed;
    --c-card-hover:    #f0f2ff;
    --c-accent:        #6366f1;
    --c-accent-light:  #8b5cf6;
    --c-accent-grad:   linear-gradient(135deg, #6366f1, #8b5cf6);
    --c-icon:          #909399;
    --c-icon-hover:    #6366f1;
    --c-scrollbar:     #dcdfe6;
    --c-scrollbar-hov: #c0c4cc;
    --c-danger:        #f56c6c;
    --c-danger-bg:     rgba(245,108,108,0.08);
    --c-warning:       #e6a23c;
    --c-success:       #67c23a;
    --c-pink:          #f472b6;
    --c-hero-title:    #1a1a2e;
    --c-status-text:   #909399;
    --c-spinner-track: #e4e7ed;
    --c-dim-alpha:     0, 0, 0;       // 基底色通道: 暗色=白, 浅色=黑
  }

  // ---- 应用 Token ----
  background: var(--c-bg);
  color: var(--c-text);
}

// ============ 主区域 ============
.main-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  position: relative;
}

// ============ 右上角主题切换按钮 ============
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

  &:active {
    transform: scale(0.95);
  }
}

// ============ 消息列表 ============
.message-area {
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

.messages-inner {
  max-width: 820px;
  margin: 0 auto;
  padding: 32px 32px 16px;
}

.streaming-status {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 52px;
  font-size: 12.5px;
  color: var(--c-status-text);
  margin-top: 8px;
}

.status-dot {
  width: 7px; height: 7px;
  border-radius: 50%;
  background: var(--c-accent-light);
  animation: statusPulse 1.6s infinite ease-in-out;
}

@keyframes statusPulse {
  0%, 60%, 100% { opacity: 0.2; box-shadow: 0 0 0 0 rgba(165,180,252,0.4); }
  30% { opacity: 1; box-shadow: 0 0 0 6px rgba(165,180,252,0); }
}

.cancel-btn {
  background: none;
  border: 1px solid var(--c-border);
  border-radius: 6px;
  color: var(--c-text-muted);
  font-size: 11.5px;
  padding: 3px 10px;
  cursor: pointer;
  transition: all 0.15s;
  font-family: inherit;

  &:hover { border-color: var(--c-danger); color: var(--c-danger); }
}

.loading-hint {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 4px;
  color: var(--c-status-text);
  font-size: 13px;

  .spinner {
    width: 16px; height: 16px;
    border: 2px solid var(--c-spinner-track);
    border-top-color: var(--c-accent);
    border-radius: 50%;
    animation: spin 0.7s linear infinite;
  }
}

@keyframes spin { to { transform: rotate(360deg); } }

// ============ 欢迎页 ============
.welcome-page {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow-y: auto;
  padding: 60px 32px 40px;
}

.welcome-inner {
  width: 100%;
  max-width: 820px;
  display: flex;
  flex-direction: column;
  align-items: center;
  animation: welcomeFadeIn 0.6s cubic-bezier(0.16, 1, 0.3, 1);
}

@keyframes welcomeFadeIn {
  from { opacity: 0; transform: translateY(20px); }
  to   { opacity: 1; transform: translateY(0); }
}

.hero       { text-align: center; margin-bottom: 40px; }
.logo-mark  { margin-bottom: 20px; svg { width: 56px; height: 56px; } }

.hero-title {
  font-size: 30px;
  font-weight: 600;
  color: var(--c-hero-title);
  margin: 0 0 10px;
  letter-spacing: -0.3px;
  line-height: 1.3;
}

.hero-desc {
  font-size: 14.5px;
  color: var(--c-text-muted);
  margin: 0;
  font-weight: 400;
  line-height: 1.5;
}

// ============ 快捷卡片 ============
.quick-cards {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
  width: 100%;
  margin-bottom: 36px;
}

.quick-card {
  display: flex;
  align-items: flex-start;
  gap: 14px;
  padding: 16px 18px;
  background: var(--c-card-bg);
  border: 1px solid var(--c-card-border);
  border-radius: 16px;
  cursor: pointer;
  text-align: left;
  font-family: inherit;
  color: inherit;
  transition: all 0.2s ease;

  &:hover {
    background: var(--c-card-hover);
    border-color: rgba(99,102,241,0.25);
    transform: translateY(-1px);
  }
}

.qc-icon-wrap {
  width: 40px; height: 40px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;

  &.qc-write    { background: rgba(99,102,241,0.18);   color: var(--c-accent-light); }
  &.qc-analyze  { background: rgba(16,185,129,0.18);  color: var(--c-success); }
  &.qc-create   { background: rgba(245,158,11,0.18);  color: var(--c-warning); }
  &.qc-optimize { background: rgba(236,72,153,0.18);  color: var(--c-pink); }
}

.qc-title {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--c-text);
  margin-bottom: 2px;
}

.qc-desc {
  font-size: 12px;
  color: var(--c-text-muted);
  line-height: 1.4;
}
</style>
