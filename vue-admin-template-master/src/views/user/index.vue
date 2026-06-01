<template>
  <div class="app-container">
    <el-card class="box-card">
      <div slot="header" class="clearfix">
        <span>用户管理</span>
      </div>

      <!-- 用户列表 -->
      <el-table
        v-loading="listLoading"
        :data="userList"
        border
        fit
        highlight-current-row
        style="width: 100%; margin-bottom: 20px;"
      >
        <el-table-column label="用户ID" prop="user_id" width="180" />
        <el-table-column label="用户名" prop="username" width="150" />
        <el-table-column label="昵称" prop="nickname" width="150" />
        <el-table-column label="邮箱" prop="email" min-width="200" />
        <el-table-column label="手机号" prop="phone" width="150" />
        <el-table-column label="角色" prop="roles" width="120">
          <template slot-scope="{row}">
            <el-tag v-for="role in row.roles" :key="role" size="small">
              {{ role }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="创建时间" prop="created_at" width="180" />
        <el-table-column label="更新时间" prop="updated_at" width="180" />
        <el-table-column label="操作" width="350" fixed="right">
          <template slot-scope="{row}">
            <el-button
              v-permission="['admin']"
              type="primary"
              size="mini"
              @click="handleChangePasswordDialog(row)"
            >
              修改密码
            </el-button>
            <el-button
              v-permission="['admin']"
              type="success"
              size="mini"
              @click="handleUpdateProfileDialog(row)"
            >
              更新资料
            </el-button>
            <el-button
              v-permission="['admin']"
              type="danger"
              size="mini"
              @click="handleDeleteUser(row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-button type="primary" @click="handleGetUserList">刷新列表</el-button>
      <el-button v-permission="['admin']" type="success" @click="handleAddUser">添加用户</el-button>
    </el-card>

    <!-- 修改密码对话框 -->
    <el-dialog title="修改密码" :visible.sync="passwordDialogVisible" width="400px">
      <el-form ref="passwordForm" :model="passwordForm" :rules="passwordRules" label-width="100px">
        <el-form-item label="原密码" prop="old_password">
          <el-input
            v-model="passwordForm.old_password"
            type="password"
            placeholder="请输入原密码"
            show-password
          />
        </el-form-item>
        <el-form-item label="新密码" prop="new_password">
          <el-input
            v-model="passwordForm.new_password"
            type="password"
            placeholder="请输入新密码"
            show-password
          />
        </el-form-item>
        <el-form-item label="确认密码" prop="confirm_password">
          <el-input
            v-model="passwordForm.confirm_password"
            type="password"
            placeholder="请确认新密码"
            show-password
          />
        </el-form-item>
      </el-form>
      <span slot="footer" class="dialog-footer">
        <el-button @click="passwordDialogVisible = false">取 消</el-button>
        <el-button type="primary" @click="handleChangePassword">确 定</el-button>
      </span>
    </el-dialog>

    <!-- 更新资料对话框 -->
    <el-dialog title="更新个人资料" :visible.sync="profileDialogVisible" width="500px">
      <el-form ref="profileForm" :model="profileForm" label-width="100px">
        <el-form-item label="昵称">
          <el-input v-model="profileForm.nickname" placeholder="请输入昵称" />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input v-model="profileForm.email" placeholder="请输入邮箱" />
        </el-form-item>
        <el-form-item label="手机号">
          <el-input v-model="profileForm.phone" placeholder="请输入手机号" />
        </el-form-item>
        <el-form-item label="头像URL">
          <el-input v-model="profileForm.avatar" placeholder="请输入头像URL" />
        </el-form-item>
      </el-form>
      <span slot="footer" class="dialog-footer">
        <el-button @click="profileDialogVisible = false">取 消</el-button>
        <el-button type="primary" @click="handleUpdateProfile">确 定</el-button>
      </span>
    </el-dialog>
  </div>
</template>

<script>
import { getUserList, changePassword, updateProfile, deleteAccount } from '@/api/user'

export default {
  name: 'UserManagement',
  data() {
    const validateConfirmPassword = (rule, value, callback) => {
      if (value !== this.passwordForm.new_password) {
        callback(new Error('两次输入的密码不一致'))
      } else {
        callback()
      }
    }
    return {
      userList: [],
      listLoading: false,
      currentUserId: null,
      passwordDialogVisible: false,
      profileDialogVisible: false,
      passwordForm: {
        old_password: '',
        new_password: '',
        confirm_password: ''
      },
      passwordRules: {
        old_password: [{ required: true, message: '请输入原密码', trigger: 'blur' }],
        new_password: [
          { required: true, message: '请输入新密码', trigger: 'blur' },
          { min: 6, message: '密码长度不能少于6位', trigger: 'blur' }
        ],
        confirm_password: [
          { required: true, message: '请确认新密码', trigger: 'blur' },
          { validator: validateConfirmPassword, trigger: 'blur' }
        ]
      },
      profileForm: {
        nickname: '',
        email: '',
        phone: '',
        avatar: ''
      }
    }
  },
  created() {
    this.handleGetUserList()
  },
  methods: {
    // 跳转到添加用户页面
    handleAddUser() {
      this.$router.push('/user/register')
    },

    // 获取用户列表
    handleGetUserList() {
      this.listLoading = true
      getUserList()
        .then(response => {
          this.userList = response.data || []
          this.listLoading = false
        })
        .catch(() => {
          this.listLoading = false
        })
    },

    // 打开修改密码对话框
    handleChangePasswordDialog(row) {
      this.currentUserId = row.user_id
      this.passwordForm = {
        old_password: '',
        new_password: '',
        confirm_password: ''
      }
      this.passwordDialogVisible = true
    },

    // 修改密码
    handleChangePassword() {
      this.$refs.passwordForm.validate(valid => {
        if (valid) {
          const { old_password, new_password } = this.passwordForm
          changePassword({ old_password, new_password })
            .then(() => {
              this.$message({
                message: '密码修改成功',
                type: 'success'
              })
              this.passwordDialogVisible = false
              // 如果是修改自己的密码，可能需要重新登录
              if (!this.currentUserId || this.currentUserId === this.$store.getters.userId) {
                this.$confirm('密码已修改，是否重新登录？', '提示', {
                  confirmButtonText: '重新登录',
                  cancelButtonText: '稍后',
                  type: 'warning'
                }).then(() => {
                  this.$store.dispatch('user/logout')
                  this.$router.push(`/login?redirect=${this.$route.fullPath}`)
                }).catch(() => {})
              }
            })
            .catch(error => {
              this.$message.error(error.message || '密码修改失败')
            })
        }
      })
    },

    // 打开更新资料对话框
    handleUpdateProfileDialog(row) {
      this.currentUserId = row.user_id
      this.profileForm = {
        nickname: row.nickname || '',
        email: row.email || '',
        phone: row.phone || '',
        avatar: row.avatar || ''
      }
      this.profileDialogVisible = true
    },

    // 更新个人资料
    handleUpdateProfile() {
      updateProfile(this.profileForm)
        .then(() => {
          this.$message({
            message: '资料更新成功',
            type: 'success'
          })
          this.profileDialogVisible = false
          // 刷新用户列表
          this.handleGetUserList()
          // 如果更新的是自己的资料，更新store中的用户信息
          if (!this.currentUserId || this.currentUserId === this.$store.getters.userId) {
            this.$store.dispatch('user/getInfo')
          }
        })
        .catch(error => {
          this.$message.error(error.message || '资料更新失败')
        })
    },

    // 删除用户
    handleDeleteUser(row) {
      this.$confirm(`确定要删除用户 "${row.username}" 吗？此操作不可恢复！`, '警告', {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning'
      }).then(() => {
        deleteAccount(row.user_id)
          .then(() => {
            this.$message({
              message: '用户删除成功',
              type: 'success'
            })
            // 刷新用户列表
            this.handleGetUserList()
          })
          .catch(error => {
            this.$message.error(error.message || '删除失败')
          })
      }).catch(() => {
        this.$message.info('已取消删除')
      })
    }
  }
}
</script>

<style scoped>
.box-card {
  margin-bottom: 20px;
}
</style>
