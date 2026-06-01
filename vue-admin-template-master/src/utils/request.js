import axios from 'axios'
import { MessageBox, Message } from 'element-ui'
import store from '@/store'
import { getToken } from '@/utils/auth'
import { API_BASE_URL } from '@/config'

// create an axios instance
const service = axios.create({
  baseURL: API_BASE_URL,
  timeout: 50000 // request timeout
})

// request interceptor
service.interceptors.request.use(
  config => {
    // do something before request is sent

    // 直接从Cookie获取token，而不是从store（因为刷新页面后store会重置）
    const token = getToken()
    if (token) {
      // 使用 JWT Bearer Token 认证方式
      config.headers['Authorization'] = 'Bearer ' + token
    }
    return config
  },
  error => {
    // do something with request error
    console.log(error) // for debug
    return Promise.reject(error)
  }
)

// response interceptor
service.interceptors.response.use(
  /**
   * If you want to get http information such as headers or status
   * Please return  response => response
  */

  /**
   * Determine the request status by custom code
   * Here is just an example
   * You can also judge the status by HTTP Status Code
   */
  response => {
    const res = response.data

    // if the custom code is not 20000, it is judged as an error.
    if (res.code !== 20000 && res.code !== 200) {
      Message({
        message: res.message || res.detail || 'Error',
        type: 'error',
        duration: 5 * 1000
      })

      // 401: Token无效或过期
      if (response.status === 401) {
        // to re-login
        MessageBox.confirm('登录已过期，请重新登录', '确认登出', {
          confirmButtonText: '重新登录',
          cancelButtonText: '取消',
          type: 'warning'
        }).then(() => {
          store.dispatch('user/resetToken').then(() => {
            location.reload()
          })
        })
      }
      return Promise.reject(new Error(res.message || res.detail || 'Error'))
    } else {
      return res
    }
  },
  error => {
    console.log('err' + error) // for debug

    // 处理HTTP错误状态码
    if (error.response) {
      const status = error.response.status
      const data = error.response.data

      if (status === 401) {
        Message({
          message: data.detail || '未授权，请重新登录',
          type: 'error',
          duration: 5 * 1000
        })

        MessageBox.confirm('登录已过期，请重新登录', '确认登出', {
          confirmButtonText: '重新登录',
          cancelButtonText: '取消',
          type: 'warning'
        }).then(() => {
          store.dispatch('user/resetToken').then(() => {
            location.reload()
          })
        })
      } else if (status === 400) {
        Message({
          message: data.detail || '请求参数错误',
          type: 'error',
          duration: 5 * 1000
        })
      } else {
        Message({
          message: error.message || '网络错误',
          type: 'error',
          duration: 5 * 1000
        })
      }
    } else {
      Message({
        message: error.message || '网络错误',
        type: 'error',
        duration: 5 * 1000
      })
    }

    return Promise.reject(error)
  }
)

export default service
