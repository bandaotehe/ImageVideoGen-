import request from '@/utils/request'

export function uploadVideo(formData) {
  return request({
    url: '/uploadVideo',
    method: 'post',
    data: formData,
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

export function analyzeVideo(data) {
  return request({ url: '/video/analyze', method: 'post', data })
}

export function generateScript(data) {
  return request({ url: '/video/script', method: 'post', data })
}

export function previewFrame(data) {
  return request({ url: '/video/preview-frame', method: 'post', data })
}

export function splitShots(data) {
  return request({ url: '/video/split-shots', method: 'post', data })
}

export function renderVideo(data) {
  return request({ url: '/video/render', method: 'post', data })
}

export function getTaskStatus(taskId) {
  return request({ url: `/video/status/${taskId}`, method: 'get' })
}

export function generateScriptFromText(data) {
  return request({ url: '/video/generate-script-from-text', method: 'post', data })
}

export function translateText(data) {
  return request({ url: '/video/translate', method: 'post', data })
}

export function regenerateShot(data) {
  return request({ url: '/video/render/shot', method: 'post', data })
}

export function restitchVideo(data) {
  return request({ url: '/video/render/stitch', method: 'post', data })
}
