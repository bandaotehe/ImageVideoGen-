import request from '@/utils/request'

export function generate_image(data) {
  return request({
    url: '/generate/image',
    method: 'post',
    data
  })
}

export function get_status(taskId) {
  return request({
    url: `/status/${taskId}`,
    method: 'get'
  })
}

export function uploadImage(file) {
  const formData = new FormData()
  formData.append('file', file)
  return request({
    url: '/uploadImg',
    method: 'post',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}


