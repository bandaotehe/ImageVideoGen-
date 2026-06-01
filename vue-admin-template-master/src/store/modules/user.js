import { login, logout, getInfo } from '@/api/user'
import { getToken, setToken, removeToken } from '@/utils/auth'
import { resetRouter } from '@/router'

const getDefaultState = () => {
  return {
    token: getToken(),
    name: '',
    avatar: '',
    userId: '',
    roles: []
  }
}

const state = getDefaultState()

// 在初始化时打印Token状态，用于调试
console.log('Store初始化 - Token状态:', state.token ? '存在' : '不存在')

const mutations = {
  RESET_STATE: (state) => {
    Object.assign(state, getDefaultState())
  },
  SET_TOKEN: (state, token) => {
    state.token = token
  },
  SET_NAME: (state, name) => {
    state.name = name
  },
  SET_AVATAR: (state, avatar) => {
    state.avatar = avatar
  },
  SET_USER_ID: (state, userId) => {
    state.userId = userId
  },
  SET_ROLES: (state, roles) => {
    state.roles = roles
  }
}

const actions = {
  // user login
  login({ commit }, userInfo) {
    const { username, password } = userInfo
    return new Promise((resolve, reject) => {
      login({ username: username.trim(), password: password }).then(response => {
        const { data } = response
        commit('SET_TOKEN', data.access_token)
        commit('SET_USER_ID', data.user_id)
        commit('SET_NAME', data.nickname || data.username)
        commit('SET_AVATAR', data.avatar || '')
        commit('SET_ROLES', data.roles || ['user'])
        setToken(data.access_token)
        resolve()
      }).catch(error => {
        reject(error)
      })
    })
  },

  // get user info
  getInfo({ commit, state }) {
    return new Promise((resolve, reject) => {
      // 如果token不存在，直接拒绝
      if (!state.token) {
        return reject('Token not found, please login again.')
      }

      getInfo().then(response => {
        const { data } = response

        if (!data) {
          return reject('Verification failed, please Login again.')
        }

        const { nickname, username, avatar, roles, user_id } = data

        // 确保必要的字段有默认值
        commit('SET_NAME', nickname || username || 'User')
        commit('SET_AVATAR', avatar || '')
        commit('SET_USER_ID', user_id || '')
        commit('SET_ROLES', roles || ['user'])
        resolve(data)
      }).catch(error => {
        console.error('获取用户信息失败:', error)
        reject(error)
      })
    })
  },

  // user logout
  logout({ commit, state }) {
    return new Promise((resolve, reject) => {
      logout(state.token).then(() => {
        removeToken() // must remove  token  first
        resetRouter()
        commit('RESET_STATE')
        resolve()
      }).catch(error => {
        reject(error)
      })
    })
  },

  // remove token
  resetToken({ commit }) {
    return new Promise(resolve => {
      removeToken() // must remove  token  first
      commit('RESET_STATE')
      resolve()
    })
  }
}

export default {
  namespaced: true,
  state,
  mutations,
  actions
}
