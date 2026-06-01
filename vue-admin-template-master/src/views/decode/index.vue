<template>
  <div class="ai-workflow-page">
    <!-- 左侧：配置控制面板 -->
    <div class="left-panel">
      <el-card shadow="never" class="config-card">
        <div slot="header" class="card-header">
          <i class="el-icon-s-operation" />
          <span>任务配置</span>
        </div>

        <el-form :model="form" label-position="top" size="small">
          <!-- 1. 模式切换 -->
          <el-form-item label="生成模式">
            <el-radio-group v-model="form.type" class="mode-switch">
              <el-radio-button :label="1">
                <i class="el-icon-picture" /> 生成主图
              </el-radio-button>
              <el-radio-button :label="2">
                <i class="el-icon-tickets" /> 生成详情图
              </el-radio-button>
              <el-radio-button :label="3">
                <i class="el-icon-scissor" /> 一键抠图
              </el-radio-button>
            </el-radio-group>
          </el-form-item>

          <el-divider />

          <!-- 2. 基础信息 (抠图模式不显示) -->
          <div v-if="form.type !== 3">
            <el-form-item label="产品名称">
              <el-input
                v-model="form.product_name"
                placeholder="请输入产品名称，例如：夏日限定香水"
              />
            </el-form-item>

            <el-form-item label="目标人群">
              <el-input
                v-model="form.target_audience"
                placeholder="例如：20-30岁职场女性，追求精致生活"
              />
            </el-form-item>

            <el-form-item label="产品卖点/详细信息">
              <el-input
                v-model="form.product_info"
                type="textarea"
                :rows="3"
                placeholder="请输入产品的核心卖点或详细描述..."
              />
            </el-form-item>

            <el-form-item label="风格提示词">
              <el-input
                v-model="form.style"
                placeholder="例如：极简主义，莫兰迪色系，自然光"
              />
            </el-form-item>

            <el-divider />
          </div>

          <!-- 3. 图片上传区域 (抠图模式显示抠图专用上传) -->
          <div v-if="form.type === 3">
            <el-form-item label="抠图图片">
              <el-upload
                action="#"
                list-type="picture-card"
                :auto-upload="false"
                :limit="1"
                class="image-uploader"
                accept="image/*"
                :file-list="productFileList"
                :before-upload="handleProductBeforeUpload"
                :on-change="handleProductChange"
                :on-remove="handleProductRemove"
              >
                <i class="el-icon-plus" />
              </el-upload>
              <span class="upload-tip">上传需要抠图的图片，建议 1:1 比例</span>
            </el-form-item>
          </div>

          <div v-else>
            <el-form-item label="产品图片">
              <el-upload
                action="#"
                list-type="picture-card"
                :auto-upload="false"
                :limit="4"
                class="image-uploader"
                accept="image/*"
                :file-list="productFileList"
                :before-upload="handleProductBeforeUpload"
                :on-change="handleProductChange"
                :on-remove="handleProductRemove"
              >
                <i class="el-icon-plus" />
              </el-upload>
              <span class="upload-tip">上传产品主体图，建议 1:1 比例</span>
            </el-form-item>

            <el-form-item label="参考图片">
              <el-upload
                action="#"
                list-type="picture-card"
                :auto-upload="false"
                :limit="3"
                class="image-uploader"
                accept="image/*"
                :file-list="refFileList"
                :before-upload="handleRefBeforeUpload"
                :on-change="handleRefChange"
                :on-remove="handleRefRemove"
              >
                <i class="el-icon-plus" />
              </el-upload>
            </el-form-item>
          </div>

          <!-- 4. 详情图特有字段 (联动显示) -->
          <div v-if="form.type === 2" class="detail-specific-section">
            <el-divider />
            <el-form-item label="详情图参考">
              <el-upload
                action="#"
                list-type="picture-card"
                :auto-upload="false"
                :limit="10"
                class="image-uploader"
                accept="image/*"
                :file-list="detailFileList"
                :before-upload="handleDetailBeforeUpload"
                :on-change="handleDetailChange"
                :on-remove="handleDetailRemove"
              >
                <i class="el-icon-plus" />
              </el-upload>
              <span class="upload-tip">可选：上传详情页排版参考图</span>
            </el-form-item>

            <el-form-item label="生成数量">
              <el-input-number
                v-model="form.details_number"
                :min="1"
                :max="10"
                size="small"
              />
              <span class="upload-tip">计划生成的详情长图数量</span>
            </el-form-item>
          </div>

          <!-- 5. 主图特有字段 (联动显示) -->
          <div v-if="form.type === 1" class="main-specific-section">
            <el-form-item label="生成数量">
              <el-input-number
                v-model="form.number"
                :min="1"
                :max="20"
                size="small"
              />
            </el-form-item>
          </div>

          <!-- 提交按钮 -->
          <el-form-item class="submit-group">
            <el-button type="primary" class="submit-btn" round :loading="loading" :disabled="loading" @click="submitForm">
              <span v-if="!loading">开始生成</span>
              <span v-else><i class="el-icon-loading" /> 生成中...</span>
            </el-button>
          </el-form-item>
        </el-form>
      </el-card>
    </div>

    <!-- 右侧：图片展示区 -->
    <div class="right-panel">
      <!-- Loading 状态 -->
      <div v-if="loading" class="preview-loading">
        <div class="loading-content">
          <i class="el-icon-loading loading-spinner" />
          <p class="loading-text">{{ resultMessage || '正在处理中...' }}</p>
        </div>
      </div>

      <!-- 图片展示区 -->
      <div v-else-if="form.generated_results && form.generated_results.length" class="preview-content">
        <div class="image-grid">
          <div v-for="(url, index) in form.generated_results" :key="index" class="image-item">
            <img :src="url" :alt="'图片 ' + (index + 1)" @error="onResultImageError">
          </div>
        </div>
      </div>

      <!-- 错误状态 -->
      <div v-else-if="resultType === 'error'" class="preview-error">
        <i class="el-icon-warning-outline error-icon" />
        <p class="error-text">{{ resultMessage || '处理失败' }}</p>
        <el-button type="text" size="small" @click="clearCache">重试</el-button>
      </div>

      <!-- 空状态占位 -->
      <div v-else class="preview-placeholder">
        <div class="placeholder-content">
          <i class="el-icon-picture-outline placeholder-icon" />
          <p>等待图片展示</p>
        </div>
      </div>
      <div class="preview-actions">
        <el-button type="primary" icon="el-icon-download" size="small" @click="handleDownload">下载图片</el-button>
      </div>
    </div>

  </div>
</template>

<script>
const WORKFLOW_CACHE_KEY = 'decodeWorkflowCache'
import { generate_image, get_status, uploadImage } from '@/api/decode'

export default {
  name: 'AIWorkflowConfig',
  data() {
    return {
      // 对应 Python WorkflowInput 结构
      form: {
        product_imgs: [], // 产品图片URL列表
        ref_imgs: [], // 参考图片URL列表
        product_name: '', // 产品名称
        product_info: '', // 产品详细信息/卖点
        style: '', // 风格提示词
        language: '中文', // 输出语言 (默认)
        type: 1, // 模式：1=主图, 2=详情图, 3=抠图
        details_number: 1, // 详情图生成数量
        number: 1, // 主图生成数量
        target_audience: '', // 目标人群
        details_imgs: [], // 详情图参考列表
        uploaded_files: [] // 上传后返回的 file_id 列表
      },
      // UI 显示用 file-list（Element Upload 使用的结构）
      productFileList: [],
      refFileList: [],
      detailFileList: [],
      // 生成任务相关
      taskId: null,
      pollingTimer: null,
      pollingInterval: 10000,
      // Poll 控制：重试和超时时间，防止无限轮询
      pollingRetryCount: 0,
      maxRetries: 5,
      pollingStartAt: null,
      maxPollingDuration: 20 * 60 * 1000, // 最大轮询时长 20 分钟
      // UI 状态（用于结果展示/恢复）
      loading: false,
      resultMessage: '',
      resultType: '',
      result_img_url: null
    }
  },
  mounted() {
    this.restoreFromLocalStorage()
    // 尝试恢复上次未完成的生成任务
    this.restoreTaskStatus()
    this.$watch(
      'form',
      function() {
        this.saveToLocalStorage()
      },
      { deep: true }
    )
  },
  methods: {
    // 上传图片到服务器并获取URL
    async uploadToServer(file) {
      try {
        const response = await uploadImage(file)
        console.log('uploadImage 响应:', response)
        // 假设后端返回格式为 { url: 'http://...' } 或 { data: { url: '...' } }
        const url = response.file_url || (response.data && response.data.url) || response
        if (!url) {
          throw new Error('未能获取图片URL')
        }
        return url
      } catch (error) {
        console.error('上传图片失败:', error)
        throw error
      }
    },

    // === before-upload handlers: 上传到服务器获取URL，加入file-list与表单 ===
    async handleProductBeforeUpload(file) {
      console.log('handleProductBeforeUpload called', file)
      try {
        const url = await this.uploadToServer(file)
        console.log('product url', url)
        // 生成 uid，确保后续 remove 能正确匹配
        const uid = file.uid || `p-${Date.now()}-${Math.floor(Math.random() * 10000)}`
        // 添加到展示用的 fileList（Element Upload 使用 uid/name/url）
        console.log('product uid', uid)
        this.productFileList.push({ uid, name: file.name, url })
        // 添加到表单的产品图片数组（保存URL）
        this.form.product_imgs.push(url)
      } catch (e) {
        console.error('上传 product 图片失败', e)
        this.$message.error('无法上传产品图片')
      }
      // 返回 false 以阻止 Element Upload 的默认上传行为
      return false
    },

    // on-change 回调，确保上传选择事件被触发
    handleProductChange(file, fileList) {
      console.log('handleProductChange called', file, fileList)
      // 当 file.raw 存在时表示是新选择的本地文件，上传到服务器获取URL
      if (file && file.raw) {
        (async() => {
          try {
            const url = await this.uploadToServer(file.raw)
            const uid = file.uid || `p-${Date.now()}-${Math.floor(Math.random() * 10000)}`
            // 给 Element 的 file 对象添加 url，方便预览
            this.$set(file, 'url', url)
            this.$set(file, 'uid', uid)

            // 同步 productFileList 为当前 fileList 的映射（保留 url）
            this.productFileList = fileList.map((f) => ({ uid: f.uid, name: f.name || (f.raw && f.raw.name), url: f.url }))

            // 将 URL 加入 form（避免重复）
            if (!this.form.product_imgs.includes(url)) this.form.product_imgs.push(url)
          } catch (e) {
            console.error('handleProductChange 上传失败', e)
            this.$message.error('上传产品图片失败')
          }
        })()
      }
    },

    // on-change for ref images
    handleRefChange(file, fileList) {
      console.log('handleRefChange called', file, fileList)
      if (file && file.raw) {
        (async() => {
          try {
            const url = await this.uploadToServer(file.raw)
            const uid = file.uid || `r-${Date.now()}-${Math.floor(Math.random() * 10000)}`
            this.$set(file, 'url', url)
            this.$set(file, 'uid', uid)
            this.refFileList = fileList.map((f) => ({ uid: f.uid, name: f.name || (f.raw && f.raw.name), url: f.url }))
            if (!this.form.ref_imgs.includes(url)) this.form.ref_imgs.push(url)
          } catch (e) {
            console.error('handleRefChange 上传失败', e)
            this.$message.error('上传参考图片失败')
          }
        })()
      }
    },

    // on-change for detail images
    handleDetailChange(file, fileList) {
      console.log('handleDetailChange called', file, fileList)
      if (file && file.raw) {
        (async() => {
          try {
            const url = await this.uploadToServer(file.raw)
            const uid = file.uid || `d-${Date.now()}-${Math.floor(Math.random() * 10000)}`
            this.$set(file, 'url', url)
            this.$set(file, 'uid', uid)
            this.detailFileList = fileList.map((f) => ({ uid: f.uid, name: f.name || (f.raw && f.raw.name), url: f.url }))
            if (!this.form.details_imgs.includes(url)) this.form.details_imgs.push(url)
          } catch (e) {
            console.error('handleDetailChange 上传失败', e)
            this.$message.error('上传详情图片失败')
          }
        })()
      }
    },

    async handleRefBeforeUpload(file) {
      try {
        const url = await this.uploadToServer(file)
        const uid = file.uid || `r-${Date.now()}-${Math.floor(Math.random() * 10000)}`
        this.refFileList.push({ uid, name: file.name, url })
        this.form.ref_imgs.push(url)
      } catch (e) {
        console.error('上传参考图片失败', e)
        this.$message.error('无法上传参考图片')
      }
      return false
    },

    async handleDetailBeforeUpload(file) {
      try {
        const url = await this.uploadToServer(file)
        const uid = file.uid || `d-${Date.now()}-${Math.floor(Math.random() * 10000)}`
        this.detailFileList.push({ uid, name: file.name, url })
        this.form.details_imgs.push(url)
      } catch (e) {
        console.error('上传详情图片失败', e)
        this.$message.error('无法上传详情图片')
      }
      return false
    },

    // === remove handlers: 根据 file.url 从表单数组中删除对应项 ===
    handleProductRemove(file) {
      // 优先用 uid 匹配，否则回退到 url 比对
      const uid = file.uid
      let idx = -1
      if (uid) {
        idx = this.productFileList.findIndex((f) => f.uid === uid)
      }
      if (idx === -1) {
        const url = file.url || file.response || ''
        idx = this.form.product_imgs.findIndex((u) => u === url)
      }
      if (idx !== -1) {
        // 同步删除表单中的 base64
        this.form.product_imgs.splice(idx, 1)
      }
    },

    handleRefRemove(file) {
      const uid = file.uid
      let idx = -1
      if (uid) idx = this.refFileList.findIndex((f) => f.uid === uid)
      if (idx === -1) {
        const url = file.url || file.response || ''
        idx = this.form.ref_imgs.findIndex((u) => u === url)
      }
      if (idx !== -1) this.form.ref_imgs.splice(idx, 1)
    },

    handleDetailRemove(file) {
      const uid = file.uid
      let idx = -1
      if (uid) idx = this.detailFileList.findIndex((f) => f.uid === uid)
      if (idx === -1) {
        const url = file.url || file.response || ''
        idx = this.form.details_imgs.findIndex((u) => u === url)
      }
      if (idx !== -1) this.form.details_imgs.splice(idx, 1)
    },

    saveToLocalStorage() {
      try {
        const cacheData = {
          form: this.form
        }
        localStorage.setItem(WORKFLOW_CACHE_KEY, JSON.stringify(cacheData))
      } catch (e) {
        console.warn('无法写入 localStorage:', e)
      }
    },

    restoreFromLocalStorage() {
      try {
        const cached = localStorage.getItem(WORKFLOW_CACHE_KEY)
        if (!cached) return

        const cacheData = JSON.parse(cached)
        if (cacheData && cacheData.form) {
          this.form = { ...this.form, ...cacheData.form }
          this.$message.info('检测到上次未提交的数据，已自动恢复')
          // // 恢复时将已有 base64 数据转换为 upload 组件的 file-list
          if (this.form.product_imgs && this.form.product_imgs.length) {
            this.productFileList = this.form.product_imgs.map((u, i) => ({ uid: `rp-${i}-${Date.now()}`, name: `product-${i}`, url: u }))
          }
          if (this.form.ref_imgs && this.form.ref_imgs.length) {
            this.refFileList = this.form.ref_imgs.map((u, i) => ({ uid: `rr-${i}-${Date.now()}`, name: `ref-${i}`, url: u }))
          }
          if (this.form.details_imgs && this.form.details_imgs.length) {
            this.detailFileList = this.form.details_imgs.map((u, i) => ({ uid: `rd-${i}-${Date.now()}`, name: `detail-${i}`, url: u }))
          }
        }
      } catch (e) {
        console.error('读取缓存失败:', e)
        localStorage.removeItem(WORKFLOW_CACHE_KEY)
      }
    },
    clearCache() {
      localStorage.removeItem(WORKFLOW_CACHE_KEY)
    },
    submitForm() {
      // 提交到生成接口
      console.log('提交的数据结构：', this.form)
      this.$message({ type: 'info', message: '配置已提交，正在启动生成任务...' })
      // 调用后端生成接口
      generate_image(this.form)
        .then((res) => {
          console.log('generate_image 响应:', res)
          const taskId = (res && (res.data && res.data.task_id)) || res.taskId || (res && res.task_id) || null
          if (!taskId) {
            this.$message.error('未能获取到任务 ID，请查看接口返回')
            console.error('generate_image 返回:', res)
            return
          }
          this.taskId = taskId
          // 设置界面状态并持久化任务
          this.loading = true
          this.resultMessage = '任务已创建，正在生成中...'
          this.resultType = 'loading'
          this.saveTaskToStorage(taskId, 'processing')

          // 使用 setInterval 按 temp.txt 的方式轮询
          this.clearPolling()
          this.pollingTimer = setInterval(() => {
            this.checkTaskStatus(taskId)
          }, this.pollingInterval)
        })
        .catch((err) => {
          console.error('生成接口出错', err)
          this.$message.error('启动生成任务失败')
        })
    },

    // 按 temp.txt 逻辑：保存任务到 localStorage
    saveTaskToStorage(taskId, status) {
      try {
        const taskData = { taskId, status, timestamp: Date.now() }
        localStorage.setItem('decodeWorkflowTask', JSON.stringify(taskData))
      } catch (e) {
        console.warn('无法保存任务到 localStorage:', e)
      }
    },

    removeTaskFromStorage() {
      try { localStorage.removeItem('decodeWorkflowTask') } catch (e) { /* ignore */ }
    },

    clearPolling() {
      if (this.pollingTimer) {
        clearInterval(this.pollingTimer)
        this.pollingTimer = null
      }
    },

    // checkTaskStatus 与 temp.txt 行为一致：查询一次后根据状态处理并在必要时停止轮询
    checkTaskStatus(taskId) {
      try {
        get_status(taskId).then((response) => {
          const data = response && (response.data || response) || {}
          console.log('当前任务状态:', data)

          // 严格遵循后端三种状态：processing / completed / failed
          const status = data.status

          if (status === 'processing') {
            // 正在处理：保持轮询，不清理
            this.resultMessage = '正在生成中，请稍候...'
            this.resultType = 'loading'
            return
          }

          if (status === 'completed') {
            // 成功：清理轮询与存储，展示结果（后端返回 result: [图片URL数组]）
            this.clearPolling()
            this.removeTaskFromStorage()
            this.loading = false
            this.resultMessage = '生成完成'
            this.resultType = 'success'
            const results = data.result
            if (Array.isArray(results) && results.length > 0) {
              this.result_img_url = results[0]
              this.form.generated_results = results
            } else {
              this.result_img_url = null
              this.form.generated_results = results || null
            }
            return
          }

          if (status === 'failed') {
            // 失败：清理并显示错误信息
            this.clearPolling()
            this.removeTaskFromStorage()
            this.loading = false
            this.resultMessage = `任务失败：${data.result || '生成出错'}`
            this.$message.error(this.resultMessage)
            this.resultType = 'error'
            this.result_img_url = null
            return
          }

          // 非三种已知状态：视为异常，停止轮询并提示
          console.warn('未知任务状态，停止轮询:', status, data)
          this.clearPolling()
          this.removeTaskFromStorage()
          this.loading = false
          this.resultMessage = `任务异常终止：未知状态 [${status}]`
          this.resultType = 'error'
          this.result_img_url = null
        }).catch((err) => {
          // 网络或服务异常时停止轮询并提示
          this.clearPolling()
          this.removeTaskFromStorage()
          this.loading = false
          this.resultMessage = '网络请求异常，轮询已停止'
          this.resultType = 'error'
          console.error('查询状态出错', err)
        })
      } catch (error) {
        this.clearPolling()
        console.error(error)
      }
    },

    // 选择展示哪张结果图
    selectResult(url) {
      this.result_img_url = url
    },

    onResultImageError() {
      this.$message.warning('预览图片加载失败')
    },

    handleDownload() {
      if (!this.result_img_url) {
        this.$message.warning('暂无图片可下载')
        return
      }
      const link = document.createElement('a')
      link.href = this.result_img_url
      const fileName = (this.result_img_url.split('/').pop() || 'result.jpg').split('?')[0]
      link.download = fileName
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      this.$message.success('下载开始')
    },

    openAllInNewTab() {
      if (!this.form.generated_results || !this.form.generated_results.length) return
      this.form.generated_results.forEach((u) => window.open(u, '_blank'))
    },

    // 恢复上次未完成的任务（刷新后调用）
    restoreTaskStatus() {
      try {
        const raw = localStorage.getItem('decodeWorkflowTask')
        if (!raw) return
        const { taskId, status } = JSON.parse(raw)
        if (!taskId) return
        // 若任务仍在 processing 则恢复轮询
        if (status === 'processing' || status === 'PENDING') {
          this.taskId = taskId
          this.loading = true
          this.resultMessage = '检测到上一次生成任务，正在恢复状态...'
          this.resultType = 'loading'
          this.clearPolling()
          this.pollingTimer = setInterval(() => {
            this.checkTaskStatus(taskId)
          }, this.pollingInterval)
        }
      } catch (e) {
        console.error('恢复任务状态失败:', e)
        this.removeTaskFromStorage()
      }
    },

    // 轮询任务状态
    pollStatus(taskId) {
      // 清理已有定时器并初始化计数/起始时间
      if (this.pollingTimer) {
        clearTimeout(this.pollingTimer)
        this.pollingTimer = null
      }
      this.pollingRetryCount = 0
      this.pollingStartAt = Date.now()

      const stopPolling = (msg) => {
        if (this.pollingTimer) {
          clearTimeout(this.pollingTimer)
          this.pollingTimer = null
        }
        if (msg) this.$message.error(msg)
      }

      const check = () => {
        // 超时检查
        if (this.pollingStartAt && Date.now() - this.pollingStartAt > this.maxPollingDuration) {
          stopPolling('轮询已超时（最长等待已达），请稍后重试')
          return
        }

        get_status(taskId)
          .then((res) => {
            // 成功一次则重置重试计数
            this.pollingRetryCount = 0
            const data = res && (res.data || res)
            const status = data && (data.status || data.state || data.task_status)
            console.log('pollStatus', taskId, data)
            if (!status) return scheduleNext()
            const s = String(status).toLowerCase()
            if (['finished', 'finished_ok', 'completed', 'done', 'success'].includes(s)) {
              // 任务完成，处理结果并停止轮询
              this.$message.success('生成完成')
              this.form.generated_results = data.result || data.results || data.output || null
              if (this.pollingTimer) { clearTimeout(this.pollingTimer); this.pollingTimer = null }
              return
            }
            if (['failed', 'error'].includes(s)) {
              stopPolling('任务执行失败')
              return
            }
            // 继续轮询
            scheduleNext()
          })
          .catch((err) => {
            console.error('查询状态出错', err)
            this.pollingRetryCount += 1
            if (this.pollingRetryCount > this.maxRetries) {
              stopPolling('轮询多次失败，已停止，请检查服务器或稍后重试')
              return
            }
            // 等待并重试
            scheduleNext()
          })
      }

      const scheduleNext = () => {
        this.pollingTimer = setTimeout(check, this.pollingInterval)
      }

      // 立即执行一次
      check()
    }
  }
}
</script>

<style lang="scss" scoped>
// 变量定义
$bg-page: #f8feff; // 页面整体背景
$bg-card: #F7FFFF; // 表单区域背景
$primary-color: #b5f3e0; // 清新的蓝绿色 (Teal)
$primary-hover: #c2f1e3;
$text-primary: #303133;
$text-regular: #606266;
$border-color: #e4e7ed;

.ai-workflow-page {
  display: flex;
  min-height: 100vh;
  background-color: $bg-page; // 整体背景色
  padding: 40px;
  box-sizing: border-box;
  gap: 30px;
  font-family: "Helvetica Neue", Helvetica, "PingFang SC", "Hiragino Sans GB",
    "Microsoft YaHei", "微软雅黑", Arial, sans-serif;

  /* 左侧面板：加宽并改变背景 */
  .left-panel {
    width: 620px; // 默认通常400px左右，这里加宽200px+，保持宽敞
    flex-shrink: 0;

    .config-card {
      background-color: $bg-card; // 表单背景色
      border-radius: 12px;
      border: 1px solid rgba($primary-color, 0.1);
      height: fit-content;
      box-shadow: 0 4px 12px rgba(32, 201, 151, 0.05); // 极淡的阴影

      ::v-deep .el-card__header {
        background-color: rgba($primary-color, 0.05);
        border-bottom: 1px solid rgba($primary-color, 0.1);
        padding: 18px 20px;
        .card-header {
          display: flex;
          align-items: center;
          font-weight: 600;
          color: $text-primary;
          font-size: 16px;
          i {
            color: $primary-color;
            margin-right: 8px;
          }
        }
      }

      ::v-deep .el-card__body {
        padding: 30px;
      }
    }
  }

  /* 右侧面板：图片展示区 */
  .right-panel {
    flex: 1;
    background: #fff;
    border-radius: 12px;
    border: 1px solid $border-color;
    min-height: 600px;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);

    /* Loading 状态 */
    .preview-loading {
      flex: 1;
      display: flex;
      align-items: center;
      justify-content: center;
      background: linear-gradient(180deg, #fafafa 0%, #ffffff 100%);

      .loading-content {
        text-align: center;

        .loading-spinner {
          font-size: 36px;
          color: $primary-color;
          animation: rotate 1s linear infinite;
        }

        .loading-text {
          margin-top: 12px;
          color: $text-regular;
          font-size: 14px;
        }
      }
    }

    @keyframes rotate {
      from { transform: rotate(0deg); }
      to { transform: rotate(360deg); }
    }

    /* 图片展示区 */
    .preview-content {
      flex: 1;
      display: flex;
      flex-direction: column;
      padding: 20px;
      background: #fafafa;
      overflow: auto;

      .image-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(256px, 1fr));
        gap: 28px;
        padding-bottom: 16px;
        justify-content: center;

        .image-item {
          width: 256px;
          height: 256px;
          border-radius: 8px;
          overflow: hidden;
          background: #fff;
          box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
          cursor: pointer;
          transition: transform 0.2s, box-shadow 0.2s;
          flex-shrink: 0;

          &:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
          }

          img {
            width: 100%;
            height: 100%;
            object-fit: contain;
            display: block;
          }
        }
      }
    }

    /* 错误状态 */
    .preview-error {
      flex: 1;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      background: #fff5f5;

      .error-icon {
        font-size: 48px;
        color: #f56c6c;
        margin-bottom: 12px;
      }

      .error-text {
        color: #f56c6c;
        font-size: 14px;
        margin-bottom: 12px;
      }
    }

    /* 空状态占位 */
    .preview-placeholder {
      flex: 1;
      display: flex;
      align-items: center;
      justify-content: center;
      background: #fafafa;

      .placeholder-content {
        text-align: center;
        color: #909399;

        .placeholder-icon {
          font-size: 64px;
          margin-bottom: 16px;
          color: #dcdfe6;
        }

        p {
          font-size: 14px;
        }
      }
    }
  }

  .preview-actions {
       margin: auto;
  }

  /* 表单元素样式优化 */
  .el-form-item {
    margin-bottom: 22px;

    ::v-deep .el-form-item__label {
      font-weight: 600;
      color: $text-primary;
      padding-bottom: 8px;
      font-size: 14px;
    }
  }

  /* 模式切换样式 */
  .mode-switch {
  width: 100%;
  display: flex;
  gap: 20px;

  ::v-deep .el-radio-button {
    width: 30%;

    .el-radio-button__inner {
      width: 100%;
      border-radius: 6px !important;
      border: 1px solid rgba($primary-color, 0.8);
      background: #fff;
      color: $text-regular;
      transition: all 0.8s;
      box-shadow: none;

      &:hover {
        color: $primary-color;
      }
    }

    &.is-active {
      .el-radio-button__inner {
        background-color: $primary-color;
        color: #fff;
        border-color: $primary-color;
        box-shadow: 0 2px 8px rgba($primary-color, 0.3);
      }
    }
  }
}

  /* 上传组件美化 */
  .image-uploader {
    ::v-deep .el-upload--picture-card {
      background-color: rgba($primary-color, 0.05);
      border: 1px dashed $primary-color;
      color: $primary-color;
      width: 80px;
      height: 80px;
      line-height: 80px;
      &:hover {
        background-color: rgba($primary-color, 0.1);
        border-color: $primary-hover;
        color: $primary-hover;
      }
    }
    ::v-deep .el-upload-list__item {
      border: 1px solid $border-color;
    }
  }

  .upload-tip {
    font-size: 12px;
    color: #909399;
    margin-top: 8px;
    display: block;
  }

  /* 提交按钮 */
  .submit-group {
    margin-top: 30px;
    text-align: center;
    ::v-deep .el-form-item__content {
      justify-content: center;
    }
    .submit-btn {
      width: 100%;
      height: 44px;
      font-size: 16px;
      font-weight: 600;
      letter-spacing: 2px;
      background: linear-gradient(135deg, $primary-color 0%, #17a589 100%);
      border: none;
      box-shadow: 0 4px 10px rgba($primary-color, 0.3);
      transition: transform 0.2s;

      &:hover {
        transform: translateY(-1px);
        opacity: 0.95;
      }
    }
  }

  /* 分割线优化 */
  ::v-deep .el-divider--horizontal {
    margin: 10px 0 25px 0;
    border-top: 1px dashed rgba($primary-color, 0.15);
  }
}
</style>
