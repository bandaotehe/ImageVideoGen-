<template>
  <aside class="sidebar">
    <div class="sidebar-header">
      <button class="new-chat-btn" @click="$emit('new-chat')">
        <svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>
        </svg>
        <span>新对话</span>
      </button>
    </div>

    <div v-if="sessions.length > 0" class="search-box">
      <div class="search-input-wrap">
        <svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14">
          <circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
        </svg>
        <input v-model="searchText" class="search-input" placeholder="搜索对话..." />
        <svg v-if="searchText" class="clear-icon" @click="searchText = ''" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14">
          <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
        </svg>
      </div>
    </div>

    <div class="session-list">
      <div class="list-label" v-if="filteredSessions.length > 0">聊天记录</div>
      <div
        v-for="(session, index) in filteredSessions"
        :key="session.session_id"
        class="session-item"
        :class="{ active: currentId === session.session_id }"
        @click="$emit('select', session.session_id)"
      >
        <svg class="session-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="16" height="16">
          <path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z"/>
        </svg>
        <span class="session-title">{{ session.session_title || '新对话' }}</span>
        <div class="session-actions">
          <svg class="delete-icon" @click.stop="handleDelete(session.session_id, index)" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="14" height="14">
            <polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6m3 0V4a2 2 0 012-2h4a2 2 0 012 2v2"/>
          </svg>
        </div>
      </div>

      <div v-if="filteredSessions.length === 0 && sessions.length > 0" class="empty-tip">未找到匹配的对话</div>
      <div v-if="sessions.length === 0" class="empty-tip">
        <svg class="empty-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1" width="32" height="32">
          <path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z"/>
        </svg>
        <span>暂无对话记录</span>
        <span class="empty-hint">点击上方按钮开始新对话</span>
      </div>
    </div>

    <div class="sidebar-footer">
      <span class="footer-brand">AI Chat</span>
    </div>
  </aside>
</template>

<script>
export default {
  name: 'ChatSidebar',
  props: {
    sessions: { type: Array, default: () => [] },
    currentId: { type: String, default: null }
  },
  data() {
    return { searchText: '' }
  },
  computed: {
    filteredSessions() {
      if (!this.searchText.trim()) return this.sessions
      const kw = this.searchText.trim().toLowerCase()
      return this.sessions.filter(s => (s.session_title || '新对话').toLowerCase().includes(kw))
    }
  },
  methods: {
    handleDelete(sessionId, index) {
      this.$confirm('确定要删除这条对话吗?', '提示', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }).then(() => {
        this.$emit('delete', sessionId, index)
      }).catch(() => {})
    }
  }
}
</script>

<style lang="scss" scoped>
/* ==========================================
   ChatSidebar —— 所有颜色通过 CSS 变量继承
   父级 .chat-app[data-theme] 定义了完整的 Token
   ========================================== */

.sidebar {
  width: 280px;
  height: 100%;
  background: var(--c-sidebar-bg);
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  color: var(--c-text);
}

.sidebar-header { padding: 16px 14px 12px; }

.new-chat-btn {
  width: 100%;
  padding: 11px 16px;
  border: 1px solid var(--c-border);
  border-radius: 14px;
  background: var(--c-elevated);
  color: var(--c-text);
  font-size: 13.5px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  transition: all 0.2s ease;
  font-family: inherit;

  &:hover { background: var(--c-surface-hover); border-color: rgba(var(--c-dim-alpha), 0.2); }
  .btn-icon { width: 15px; height: 15px; opacity: 0.8; }
}

.search-box { padding: 8px 14px 4px; }

.search-input-wrap {
  position: relative;
  display: flex;
  align-items: center;
  background: var(--c-surface);
  border: 1px solid var(--c-border);
  border-radius: 10px;
  padding: 0 10px;
  transition: all 0.2s;

  &:focus-within { background: var(--c-surface-hover); border-color: rgba(var(--c-dim-alpha), 0.2); }
}

.search-icon, .clear-icon { flex-shrink: 0; stroke: var(--c-icon); }
.clear-icon { cursor: pointer; }
.search-input {
  flex: 1;
  background: transparent;
  border: none; outline: none;
  color: var(--c-text);
  font-size: 12.5px;
  padding: 8px 6px;
  font-family: inherit;

  &::placeholder { color: var(--c-text-muted); }
}

.list-label {
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: var(--c-text-muted);
  padding: 12px 16px 4px;
  font-weight: 500;
}

.session-list {
  flex: 1;
  overflow-y: auto;
  padding: 0 8px 8px;

  &::-webkit-scrollbar { width: 3px; }
  &::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.1); border-radius: 2px; }
}

.session-item {
  display: flex;
  align-items: center;
  padding: 10px 12px;
  border-radius: 10px;
  cursor: pointer;
  margin-bottom: 1px;
  transition: all 0.15s ease;
  position: relative;
  font-size: 13px;

  &:hover {
    background: var(--c-surface-hover);
    .delete-icon { opacity: 0.6; }
  }

  &.active {
    background: rgba(99,102,241,0.2);
    .session-icon  { stroke: var(--c-accent-light); }
    .session-title { color: var(--c-text); font-weight: 500; }
  }
}

.session-icon    { stroke: var(--c-icon); margin-right: 10px; flex-shrink: 0; }
.session-title   { flex: 1; color: rgba(var(--c-dim-alpha), 0.75); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.session-actions { flex-shrink: 0; margin-left: 4px; }

.delete-icon {
  stroke: rgba(var(--c-dim-alpha), 0.3);
  opacity: 0;
  transition: all 0.15s;
  cursor: pointer;
  &:hover { stroke: var(--c-danger); opacity: 1; }
}

.empty-tip {
  text-align: center;
  color: var(--c-text-muted);
  font-size: 13px;
  padding: 48px 20px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}

.empty-icon { stroke: rgba(var(--c-dim-alpha), 0.15); }
.empty-hint  { font-size: 11.5px; color: rgba(var(--c-dim-alpha), 0.2); }

.sidebar-footer {
  padding: 12px 16px;
  border-top: 1px solid var(--c-border-light);
}

.footer-brand {
  font-size: 12px;
  color: var(--c-text-muted);
  font-weight: 500;
  letter-spacing: 0.3px;
}
</style>
