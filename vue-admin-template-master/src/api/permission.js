import request from '@/utils/request'

// 获取用户列表
export function getUserList() {
  return request({
    url: '/user/list',
    method: 'get'
  })
}

// 修改用户角色
export function updateUserRoles(userId, roles) {
  return request({
    url: `/user/${userId}/roles`,
    method: 'put',
    data: roles
  })
}

// 获取可用角色列表
export function getAvailableRoles() {
  return request({
    url: '/user/roles',
    method: 'get'
  })
}
