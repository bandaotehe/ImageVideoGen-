import request from '@/utils/request'
import { getToken } from '@/utils/auth'
import { API_BASE_URL } from '@/config'

/**
 * Chat 对话式AI聊天平台 API
 */

/**
 * 1. 创建会话
 * @param {Object} data - 会话数据
 * @param {string} data.user_id - 用户ID
 * @returns {Promise}
 */
export function createSession(data) {
  return request({
    url: '/chat/session',
    method: 'post',
    data
  })
}

/**
 * 2. 获取会话详情
 * @param {string} sessionId - 会话ID
 * @returns {Promise}
 */
export function getSessionDetail(sessionId) {
  return request({
    url: `/chat/session/${sessionId}`,
    method: 'get'
  })
}

/**
 * 3. 发送对话消息（异步任务）
 * @param {Object} data - 消息数据
 * @param {string} data.session_id - 会话ID
 * @param {string} data.message - 用户消息内容
 * @param {Array} data.images - 图片URL列表（可选）
 * @returns {Promise}
 */
export function sendMessage(data) {
  return request({
    url: '/chat/message',
    method: 'post',
    data
  })
}

/**
 * 4. 发送消息（支持文件上传，异步任务）
 * @param {FormData} formData - 表单数据
 * @returns {Promise}
 */
export function sendMessageWithFile(formData) {
  return request({
    url: '/chat/message_with_file',
    method: 'post',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}

/**
 * 5. 查询任务状态
 * @param {string} taskId - 任务ID
 * @returns {Promise}
 */
export function getTaskStatus(taskId) {
  return request({
    url: `/chat/status/${taskId}`,
    method: 'get'
  })
}

/**
 * 6. 获取对话历史
 * @param {string} sessionId - 会话ID
 * @returns {Promise}
 */
export function getChatHistory(sessionId) {
  return request({
    url: `/chat/history/${sessionId}`,
    method: 'get'
  })
}

/**
 * 7. 专门生成图片
 * @param {Object} params - 查询参数
 * @param {string} params.session_id - 会话ID
 * @param {string} params.prompt - 图片生成提示词
 * @returns {Promise}
 */
export function generateImage(params) {
  return request({
    url: '/chat/generate_image',
    method: 'post',
    params
  })
}

/**
 * 8. 删除会话
 * @param {string} sessionId - 会话ID
 * @returns {Promise}
 */
export function deleteSession(sessionId) {
  return request({
    url: `/chat/session/${sessionId}`,
    method: 'delete'
  })
}

/**
 * 9. 获取会话列表
 * @param {string} userId - 用户ID（可选）
 * @returns {Promise}
 */
export function getSessionList(userId) {
  return request({
    url: '/chat/sessions',
    method: 'get',
    params: userId ? { user_id: userId } : {}
  })
}

/**
 * 10. 优化提示词
 * @param {Object} data - 优化数据
 * @param {string} data.prompt - 原始提示词
 * @returns {Promise}
 */
export function optimizePrompt(data) {
  return request({
    url: '/chat/optimize_prompt',
    method: 'post',
    data
  })
}

// ==========================================
// 流式 SSE API（使用 fetch 原生支持）
// ==========================================

/**
 * 解析 SSE 文本流为事件数组
 * SSE 格式: "event: <type>\ndata: <content>\n\n"
 * @param {string} text - SSE 原始文本
 * @returns {{ parsed: Array<{event: string, data: string}>, remainder: string }}
 */
function parseSSEChunk(text) {
  const events = []
  const parts = text.split('\n\n')
  const remainder = parts.pop() || ''

  for (const part of parts) {
    if (!part.trim()) continue
    let event = 'message'
    let data = ''
    const lines = part.split('\n')
    for (const line of lines) {
      if (line.startsWith('event: ')) {
        event = line.slice(7).trim()
      } else if (line.startsWith('data: ')) {
        data += (data ? '\n' : '') + line.slice(6)
      }
    }
    // Include event if it has data or is a non-default event type (e.g. "done", "cancelled")
    if (data || event !== 'message') {
      events.push({ event, data })
    }
  }

  return { parsed: events, remainder }
}

/**
 * 11. 发送流式消息（SSE，带自动重试）
 * @param {Object} data - { session_id, message, images, ratio }
 * @param {Object} callbacks - { onStart, onToken, onDone, onResult, onError, onCancelled }
 * @returns {AbortController} 用于取消
 */
export function sendMessageStream(data, callbacks) {
  const controller = new AbortController()
  const token = getToken()
  const MAX_RETRIES = 3
  const BASE_DELAY = 1000

  let retryCount = 0
  let accumulatedTokens = []

  function _doFetch() {
    fetch(`${API_BASE_URL}/chat/message/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + token
      },
      body: JSON.stringify(data),
      signal: controller.signal
    }).then(async response => {
      if (!response.ok) {
        const errText = await response.text().catch(() => '未知错误')
        let errMsg = errText
        try {
          const errJson = JSON.parse(errText)
          errMsg = errJson.detail || errText
        } catch (e) { /* use raw text */ }
        if (callbacks.onError) callbacks.onError(errMsg)
        return
      }

      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      retryCount = 0 // 成功连接后重置重试计数

      while (true) {
        let readResult
        try {
          readResult = await reader.read()
        } catch (err) {
          // 读取中断 - 可能是网络问题
          if (retryCount < MAX_RETRIES && accumulatedTokens.length === 0) {
            // 还没有收到内容，可以安全重试
            retryCount++
            const delay = BASE_DELAY * Math.pow(2, retryCount - 1)
            console.warn(`SSE读取中断，${delay}ms后重试 (${retryCount}/${MAX_RETRIES})`)
            await new Promise(r => setTimeout(r, delay))
            return _doFetch()
          }
          // 已经有部分内容或重试耗尽，报错
          if (callbacks.onError) callbacks.onError('连接中断: ' + (err.message || ''))
          return
        }

        const { done, value } = readResult
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const { parsed, remainder } = parseSSEChunk(buffer)
        buffer = remainder

        for (const evt of parsed) {
          switch (evt.event) {
            case 'start':
              try {
                const startData = JSON.parse(evt.data)
                if (callbacks.onStart) callbacks.onStart(startData)
              } catch (e) { /* ignore parse errors */ }
              break
            case 'token':
              accumulatedTokens.push(evt.data)
              if (callbacks.onToken) callbacks.onToken(evt.data)
              break
            case 'result':
              try {
                const resultData = JSON.parse(evt.data)
                if (callbacks.onResult) callbacks.onResult(resultData)
              } catch (e) { /* ignore */ }
              break
            case 'done':
              if (callbacks.onDone) callbacks.onDone()
              break
            case 'error':
              if (callbacks.onError) callbacks.onError(evt.data)
              break
            case 'cancelled':
              if (callbacks.onCancelled) callbacks.onCancelled()
              break
          }
        }
      }

      // 处理缓冲区中剩余的事件
      if (buffer.trim()) {
        const { parsed: remaining } = parseSSEChunk(buffer + '\n\n')
        for (const evt of remaining) {
          if (evt.event === 'token' && callbacks.onToken) callbacks.onToken(evt.data)
          if (evt.event === 'done' && callbacks.onDone) callbacks.onDone()
        }
      }
    }).catch(err => {
      if (err.name === 'AbortError') {
        if (callbacks.onCancelled) callbacks.onCancelled()
        return
      }

      // 网络错误重试（仅在还没有接收到内容时）
      if (retryCount < MAX_RETRIES && accumulatedTokens.length === 0) {
        retryCount++
        const delay = BASE_DELAY * Math.pow(2, retryCount - 1)
        console.warn(`SSE请求失败，${delay}ms后重试 (${retryCount}/${MAX_RETRIES})`)
        setTimeout(() => _doFetch(), delay)
        return
      }

      if (callbacks.onError) callbacks.onError(err.message || '网络错误')
    })
  }

  _doFetch()
  return controller
}

/**
 * 12. 取消流式生成
 * @param {string} sessionId - 会话ID
 * @returns {Promise}
 */
export function cancelMessage(sessionId) {
  return request({
    url: `/chat/cancel/${sessionId}`,
    method: 'post'
  })
}
