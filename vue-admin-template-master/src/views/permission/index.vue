<template>
  <div class="app-container">
    <el-card class="box-card">
      <div slot="header" class="clearfix">
        <span>权限管理</span>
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
        <el-table-column label="用户名" prop="username" width="150" />
        <el-table-column label="昵称" prop="nickname" width="150" />
        <el-table-column label="邮箱" prop="email" min-width="200" />
        <el-table-column label="手机号" prop="phone" width="150" />
        <el-table-column label="角色" prop="roles" width="250">
          <template slot-scope="{row}">
            <el-tag v-for="role in row.roles" :key="role" size="small" style="margin-right: 4px;">
              {{ role }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template slot-scope="{row}">
            <el-button
              type="primary"
              size="mini"
              @click="handleEditRoles(row)"
            >
              编辑角色
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-button type="primary" @click="fetchData">刷新列表</el-button>
    </el-card>

    <!-- 角色编辑对话框 -->
    <el-dialog title="编辑角色" :visible.sync="dialogVisible" width="500px">
      <el-checkbox-group v-model="selectedRoles">
        <el-checkbox v-for="role in availableRoles" :key="role" :label="role">
          {{ role }}
        </el-checkbox>
      </el-checkbox-group>
      <span slot="footer" class="dialog-footer">
        <el-button @click="dialogVisible = false">取 消</el-button>
        <el-button type="primary" @click="saveRoles">确 定</el-button>
      </span>
    </el-dialog>
  </div>
</template>

<script>
import { getUserList, updateUserRoles, getAvailableRoles } from '@/api/permission'

export default {
  name: 'PermissionManagement',
  data() {
    return {
      userList: [],
      availableRoles: [],
      listLoading: false,
      dialogVisible: false,
      currentUserId: null,
      selectedRoles: []
    }
  },
  created() {
    this.fetchData()
  },
  methods: {
    // 获取用户列表和可用角色列表
    fetchData() {
      this.listLoading = true
      Promise.all([getUserList(), getAvailableRoles()])
        .then(([userRes, rolesRes]) => {
          this.userList = userRes.data || []
          this.availableRoles = rolesRes.data || []
          this.listLoading = false
        })
        .catch(() => {
          this.listLoading = false
        })
    },

    // 打开角色编辑对话框
    handleEditRoles(row) {
      this.currentUserId = row.user_id
      this.selectedRoles = row.roles ? [...row.roles] : []
      this.dialogVisible = true
    },

    // 保存角色
    saveRoles() {
      updateUserRoles(this.currentUserId, this.selectedRoles)
        .then(() => {
          this.$message({
            message: '角色修改成功',
            type: 'success'
          })
          this.dialogVisible = false
          this.fetchData()
        })
        .catch(error => {
          this.$message.error(error.message || '角色修改失败')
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
