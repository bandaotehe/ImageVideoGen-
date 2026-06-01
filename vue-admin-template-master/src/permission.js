import router from './router'
import store from './store'
import { Message } from 'element-ui'
import NProgress from 'nprogress' // progress bar
import 'nprogress/nprogress.css' // progress bar style
import { getToken } from '@/utils/auth' // get token from cookie
import getPageTitle from '@/utils/get-page-title'
import { hasPermission } from '@/utils'

NProgress.configure({ showSpinner: false }) // NProgress Configuration

const whiteList = ['/login'] // no redirect whitelist

router.beforeEach(async(to, from, next) => {
  // start progress bar
  NProgress.start()

  // set page title
  document.title = getPageTitle(to.meta.title)

  // determine whether the user has logged in
  const hasToken = getToken()

  if (hasToken) {
    if (to.path === '/login') {
      // if is logged in, redirect to the home page
      next({ path: '/' })
      NProgress.done()
    } else {
      const hasGetUserInfo = store.getters.name
      if (hasGetUserInfo) {
        // Check route permission
        const userRoles = store.getters.roles
        const routeRoles = to.meta && to.meta.roles

        if (routeRoles && !hasPermission(userRoles, routeRoles)) {
          // User doesn't have permission, redirect to 403 or home page
          Message.error('您没有权限访问该页面')
          next({ path: '/' })
          NProgress.done()
        } else {
          next()
        }
      } else {
        try {
          // get user info
          console.log('页面刷新，尝试获取用户信息...')
          await store.dispatch('user/getInfo')
          console.log('用户信息获取成功:', store.getters.name)

          // Check route permission after getting user info
          const userRoles = store.getters.roles
          const routeRoles = to.meta && to.meta.roles

          if (routeRoles && !hasPermission(userRoles, routeRoles)) {
            Message.error('您没有权限访问该页面')
            next({ path: '/' })
            NProgress.done()
          } else {
            next()
          }
        } catch (error) {
          // remove token and go to login page to re-login
          console.error('获取用户信息失败，清除Token并跳转登录页:', error)
          await store.dispatch('user/resetToken')
          Message.error(error.message || 'Has Error')
          next(`/login?redirect=${to.path}`)
          NProgress.done()
        }
      }
    }
  } else {
    /* has no token*/

    if (whiteList.indexOf(to.path) !== -1) {
      // in the free login whitelist, go directly
      next()
    } else {
      // other pages that do not have permission to access are redirected to the login page.
      next(`/login?redirect=${to.path}`)
      NProgress.done()
    }
  }
})

router.afterEach(() => {
  // finish progress bar
  NProgress.done()
})
