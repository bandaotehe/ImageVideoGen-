import {
  createSession as createSessionApi,
  getSessionDetail,
  getSessionList,
  deleteSession as deleteSessionApi,
  sendMessageStream,
  cancelMessage
} from '@/api/chat'

const STORAGE_KEY = 'chat_state'

function loadFromStorage() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw) {
      const data = JSON.parse(raw)
      return {
        currentSessionId: data.currentSessionId || null,
        messages: data.messages || {}
      }
    }
  } catch (e) {
    // ignore
  }
  return { currentSessionId: null, messages: {} }
}

function saveToStorage(state) {
  try {
    const toSave = {
      currentSessionId: state.currentSessionId,
      messages: {}
    }
    for (const [sid, msgs] of Object.entries(state.messages)) {
      toSave.messages[sid] = msgs.slice(-50)
    }
    localStorage.setItem(STORAGE_KEY, JSON.stringify(toSave))
  } catch (e) {
    // ignore
  }
}

const restored = loadFromStorage()

const getDefaultState = () => ({
  sessions: [],
  currentSessionId: restored.currentSessionId || null,
  messages: restored.messages || {},
  isStreaming: false,
  streamingSessionId: null,
  streamingContent: '',
  elapsedTime: 0,
  elapsedTimer: null,
  error: null,
  streamController: null
})

const state = getDefaultState()

const mutations = {
  RESET_STATE(state) {
    Object.assign(state, getDefaultState())
  },

  SET_SESSIONS(state, sessions) {
    state.sessions = sessions
  },

  SET_CURRENT_SESSION(state, sessionId) {
    state.currentSessionId = sessionId
  },

  SET_MESSAGES(state, { sessionId, messages }) {
    state.messages = { ...state.messages, [sessionId]: messages }
  },

  APPEND_MESSAGE(state, { sessionId, message }) {
    const msgs = state.messages[sessionId] || []
    state.messages = { ...state.messages, [sessionId]: [...msgs, message] }
  },

  UPDATE_LAST_ASSISTANT(state, { sessionId, content, image }) {
    const msgs = state.messages[sessionId] || []
    if (msgs.length > 0) {
      const updated = [...msgs]
      const last = { ...updated[updated.length - 1] }
      if (content !== undefined) last.content = content
      if (image !== undefined) {
        last.images = image ? [image] : []
      }
      updated[updated.length - 1] = last
      state.messages = { ...state.messages, [sessionId]: updated }
    }
  },

  SET_STREAMING(state, { isStreaming, sessionId, content }) {
    state.isStreaming = isStreaming
    state.streamingSessionId = sessionId || null
    state.streamingContent = content || ''
  },

  APPEND_STREAM_TOKEN(state, token) {
    state.streamingContent += token
  },

  SET_ERROR(state, error) {
    state.error = error
  },

  SET_STREAM_CONTROLLER(state, controller) {
    state.streamController = controller
  },

  START_ELAPSED(state) {
    state.elapsedTime = 0
    if (state.elapsedTimer) clearInterval(state.elapsedTimer)
    state.elapsedTimer = setInterval(() => {
      state.elapsedTime++
    }, 1000)
  },

  STOP_ELAPSED(state) {
    if (state.elapsedTimer) {
      clearInterval(state.elapsedTimer)
      state.elapsedTimer = null
    }
    state.elapsedTime = 0
  },

  REMOVE_SESSION(state, sessionId) {
    const sessions = state.sessions.filter(s => s.session_id !== sessionId)
    state.sessions = sessions
    const msgs = { ...state.messages }
    delete msgs[sessionId]
    state.messages = msgs
    if (state.currentSessionId === sessionId) {
      state.currentSessionId = null
    }
  },

  SAVE_TO_STORAGE(state) {
    saveToStorage(state)
  }
}

const actions = {
  fetchSessions({ commit, rootState }) {
    const userId = rootState.user.userId
    return new Promise((resolve, reject) => {
      getSessionList(userId).then(res => {
        commit('SET_SESSIONS', res.data || [])
        resolve(res.data)
      }).catch(err => {
        console.error('获取会话列表失败:', err)
        reject(err)
      })
    })
  },

  createSession({ commit, rootState }) {
    const userId = rootState.user.userId
    return new Promise((resolve, reject) => {
      createSessionApi({ user_id: userId }).then(res => {
        resolve(res)
      }).catch(err => {
        console.error('创建会话失败:', err)
        reject(err)
      })
    })
  },

  fetchMessages({ commit }, sessionId) {
    return new Promise((resolve, reject) => {
      getSessionDetail(sessionId).then(res => {
        if (res.data && res.data.messages) {
          commit('SET_MESSAGES', { sessionId, messages: res.data.messages })
        }
        resolve(res.data)
      }).catch(err => {
        console.error('获取消息失败:', err)
        reject(err)
      })
    })
  },

  deleteSession({ commit, state }, sessionId) {
    return new Promise((resolve, reject) => {
      deleteSessionApi(sessionId).then(() => {
        commit('REMOVE_SESSION', sessionId)
        commit('SAVE_TO_STORAGE')
        resolve()
      }).catch(err => {
        console.error('删除会话失败:', err)
        reject(err)
      })
    })
  },

  sendStreamMessage({ commit, state, rootState }, { sessionId, message, images, ratio }) {
    return new Promise((resolve, reject) => {
      commit('SET_STREAMING', { isStreaming: true, sessionId, content: '' })
      commit('SET_ERROR', null)
      commit('START_ELAPSED')

      const controller = sendMessageStream(
        { session_id: sessionId, message, images, ratio: ratio || '1:1' },
        {
          onStart(data) {
            // intent detected
          },
          onToken(token) {
            commit('APPEND_STREAM_TOKEN', token)
            commit('UPDATE_LAST_ASSISTANT', { sessionId, content: state.streamingContent })
          },
          onDone() {
            commit('SET_STREAMING', { isStreaming: false })
            commit('STOP_ELAPSED')
            commit('SAVE_TO_STORAGE')
            resolve()
          },
          onResult(data) {
            commit('UPDATE_LAST_ASSISTANT', { sessionId, content: data.text, image: data.image })
            commit('SET_STREAMING', { isStreaming: false })
            commit('STOP_ELAPSED')
            commit('SAVE_TO_STORAGE')
            resolve()
          },
          onError(err) {
            commit('SET_ERROR', typeof err === 'string' ? err : err.message)
            commit('SET_STREAMING', { isStreaming: false })
            commit('STOP_ELAPSED')
            reject(err)
          },
          onCancelled() {
            commit('SET_STREAMING', { isStreaming: false })
            commit('STOP_ELAPSED')
          }
        }
      )

      commit('SET_STREAM_CONTROLLER', controller)
    })
  },

  cancelStream({ commit, state }) {
    const sessionId = state.streamingSessionId || state.currentSessionId
    if (sessionId) {
      cancelMessage(sessionId).catch(() => {})
    }
    if (state.streamController) {
      state.streamController.abort()
    }
    commit('SET_STREAMING', { isStreaming: false })
    commit('STOP_ELAPSED')
  },

  restoreFromStorage({ commit, dispatch }) {
    const restored = loadFromStorage()
    if (restored.currentSessionId) {
      commit('SET_CURRENT_SESSION', restored.currentSessionId)
      if (restored.messages) {
        for (const [sid, msgs] of Object.entries(restored.messages)) {
          commit('SET_MESSAGES', { sessionId: sid, messages: msgs })
        }
      }
      dispatch('fetchMessages', restored.currentSessionId).catch(() => {})
    }
  }
}

export default {
  namespaced: true,
  state,
  mutations,
  actions
}
