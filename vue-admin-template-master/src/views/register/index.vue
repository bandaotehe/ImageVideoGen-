<template>
  <div class="app-container">
    <el-card class="box-card">
      <div slot="header" class="clearfix">
        <span>添加新用户</span>
      </div>

      <el-form ref="registerForm" :model="registerForm" :rules="registerRules" label-width="120px" style="max-width: 500px;">
        <el-form-item label="用户名" prop="username">
          <el-input
            v-model="registerForm.username"
            placeholder="请输入用户名"
            auto-complete="on"
          />
        </el-form-item>

        <el-form-item label="密码" prop="password">
          <el-input
            v-model="registerForm.password"
            :type="passwordType"
            placeholder="请输入密码"
            auto-complete="on"
          />
        </el-form-item>

        <el-form-item label="确认密码" prop="confirmPassword">
          <el-input
            v-model="registerForm.confirmPassword"
            :type="passwordType"
            placeholder="请再次输入密码"
            auto-complete="on"
          />
        </el-form-item>

        <el-form-item label="角色" prop="roles">
          <el-select v-model="registerForm.roles" placeholder="请选择角色" style="width: 100%;">
            <el-option label="普通用户" value="user" />
            <el-option label="管理员" value="admin" />
          </el-select>
        </el-form-item>

        <el-form-item label="昵称" prop="nickname">
          <el-input
            v-model="registerForm.nickname"
            placeholder="昵称（可选）"
            auto-complete="on"
          />
        </el-form-item>

        <el-form-item label="邮箱" prop="email">
          <el-input
            v-model="registerForm.email"
            placeholder="邮箱（可选）"
            auto-complete="on"
          />
        </el-form-item>

        <el-form-item label="手机号" prop="phone">
          <el-input
            v-model="registerForm.phone"
            placeholder="手机号（可选）"
            auto-complete="on"
          />
        </el-form-item>

        <el-form-item>
          <el-button :loading="loading" type="primary" @click.native.prevent="handleRegister">创建用户</el-button>
          <el-button @click="handleReset">重置</el-button>
          <el-button @click="handleBack">返回列表</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script>
import { register } from '@/api/user'

export default {
  name: 'Register',
  data() {
    const validateUsername = (rule, value, callback) => {
      if (!value || value.length < 3) {
        callback(new Error('用户名长度不能少于3个字符'))
      } else {
        callback()
      }
    }
    const validatePassword = (rule, value, callback) => {
      if (value.length < 6) {
        callback(new Error('密码长度不能少于6位'))
      } else {
        callback()
      }
    }
    const validateConfirmPassword = (rule, value, callback) => {
      if (value !== this.registerForm.password) {
        callback(new Error('两次输入的密码不一致'))
      } else {
        callback()
      }
    }
    const validateEmail = (rule, value, callback) => {
      if (value && !/^[\w-]+(\.[\w-]+)*@[\w-]+(\.[\w-]+)+$/.test(value)) {
        callback(new Error('请输入正确的邮箱地址'))
      } else {
        callback()
      }
    }
    const validatePhone = (rule, value, callback) => {
      if (value && !/^1[3-9]\d{9}$/.test(value)) {
        callback(new Error('请输入正确的手机号'))
      } else {
        callback()
      }
    }
    return {
      registerForm: {
        username: '',
        password: '',
        confirmPassword: '',
        roles: 'user',
        nickname: '',
        email: '',
        phone: ''
      },
      registerRules: {
        username: [{ required: true, trigger: 'blur', validator: validateUsername }],
        password: [{ required: true, trigger: 'blur', validator: validatePassword }],
        confirmPassword: [{ required: true, trigger: 'blur', validator: validateConfirmPassword }],
        email: [{ trigger: 'blur', validator: validateEmail }],
        phone: [{ trigger: 'blur', validator: validatePhone }]
      },
      loading: false,
      passwordType: 'password'
    }
  },
  methods: {
    handleRegister() {
      this.$refs.registerForm.validate(valid => {
        if (valid) {
          this.loading = true
          const { username, password, roles, nickname, email, phone } = this.registerForm
          register({ username, password, roles: [roles], nickname, email, phone })
            .then(() => {
              this.$message({
                message: '用户创建成功',
                type: 'success',
                duration: 2000
              })
              this.loading = false
              // 跳转到用户列表页
              this.$router.push('/user/index')
            })
            .catch(() => {
              this.loading = false
            })
        } else {
          console.log('error submit!!')
          return false
        }
      })
    },
    handleReset() {
      this.$refs.registerForm.resetFields()
    },
    handleBack() {
      this.$router.push('/user/index')
    }
  }
}
</script>

<style scoped>
.box-card {
  margin-bottom: 20px;
}
</style>
