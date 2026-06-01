<template>
  <div class="douyin-search-container">
    <!-- 左侧搜索表单 -->
    <aside class="search-sidebar">
      <div class="sidebar-title">
        <i class="el-icon-search" />
        <span>搜索条件</span>
      </div>

      <el-form
        ref="searchForm"
        :model="searchParams"
        :rules="formRules"
        label-width="100px"
        label-position="top"
        class="search-form"
      >
        <el-form-item label="关键词" prop="keyword">
          <el-input
            v-model="searchParams.keyword"
            placeholder="请输入搜索关键词"
            clearable
            @keyup.enter.native="handleSearch"
          />
        </el-form-item>

        <el-form-item label="最低播放量" prop="min_play_count">
          <el-input-number
            v-model="searchParams.min_play_count"
            :min="0"
            :step="1000"
            controls-position="right"
            placeholder="0 表示不限"
            class="full-width-input"
          />
        </el-form-item>

        <el-form-item label="最低点赞数" prop="min_digg_count">
          <el-input-number
            v-model="searchParams.min_digg_count"
            :min="0"
            :step="100"
            controls-position="right"
            placeholder="0 表示不限"
            class="full-width-input"
          />
        </el-form-item>

        <el-form-item label="返回数量" prop="result_count">
          <el-slider
            v-model="searchParams.result_count"
            :min="1"
            :max="100"
            :marks="resultCountMarks"
            show-input
          />
        </el-form-item>

        <el-form-item label="发布时间" prop="publish_time">
          <el-select
            v-model="searchParams.publish_time"
            placeholder="请选择发布时间"
            class="full-width-input"
          >
            <el-option label="不限时间" value="0" />
            <el-option label="最近一天" value="1" />
            <el-option label="最近一周" value="7" />
            <el-option label="最近半年" value="180" />
          </el-select>
        </el-form-item>

        <el-form-item label="视频时长" prop="filter_duration">
          <el-select
            v-model="searchParams.filter_duration"
            placeholder="请选择时长范围"
            class="full-width-input"
          >
            <el-option label="不限时长" value="0" />
            <el-option label="1 分钟以内" value="0-1" />
            <el-option label="1 ~ 5 分钟" value="1-5" />
            <el-option label="5 分钟以上" value="5-10000" />
          </el-select>
        </el-form-item>

        <el-form-item label="最大翻页数" prop="max_pages">
          <el-input-number
            v-model="searchParams.max_pages"
            :min="1"
            :max="30"
            controls-position="right"
            placeholder="范围 1~30"
            class="full-width-input"
          />
        </el-form-item>

        <el-form-item label="AI分析" prop="ai_analysis_type">
          <el-select
            v-model="searchParams.ai_analysis_type"
            placeholder="请选择AI分析类型"
            class="full-width-input"
          >
            <el-option label="不分析" value="none" />
            <el-option label="简单分析（仅标题）" value="simple" />
            <el-option label="复杂分析（理解视频内容）" value="complex" />
          </el-select>
        </el-form-item>

        <el-form-item>
          <el-button
            type="primary"
            icon="el-icon-search"
            :loading="searchLoading"
            class="search-btn"
            @click="handleSearch"
          >
            搜索
          </el-button>
          <el-button
            icon="el-icon-refresh"
            :disabled="searchLoading"
            @click="handleReset"
          >
            重置
          </el-button>
        </el-form-item>
      </el-form>
    </aside>

    <!-- 右侧结果展示区 -->
    <main class="result-area">
      <!-- 搜索结果概览 -->
      <div v-if="searchResult" class="result-header">
        <div class="result-summary">
          <span class="summary-keyword">
            <i class="el-icon-aim" />
            "{{ searchResult.keyword }}"
          </span>
          <el-tag type="success" effect="plain">
            共 {{ searchResult.total }} 条结果
          </el-tag>
          <el-tag v-if="searchResult.min_play_count > 0" type="info" effect="plain">
            播放 ≥ {{ formatNumber(searchResult.min_play_count) }}
          </el-tag>
          <el-tag v-if="searchResult.min_digg_count > 0" type="info" effect="plain">
            点赞 ≥ {{ formatNumber(searchResult.min_digg_count) }}
          </el-tag>
        </div>
        <span class="result-hint">按点赞量降序排列</span>
      </div>

      <!-- 加载中 / 任务处理进度 -->
      <div v-if="searchLoading" class="loading-state">
        <i class="el-icon-loading" />
        <span>{{ loadingText }}</span>
        <div v-if="taskProgress" class="progress-bar-wrap">
          <el-progress
            :percentage="taskProgress.percent"
            :text-inside="true"
            :stroke-width="18"
            status="success"
          />
          <p class="progress-detail">
            已搜索 {{ taskProgress.pages_searched }} 页，
            目标 {{ taskProgress.target }} 条
          </p>
        </div>
        <p v-else class="loading-hint">搜索时间取决于过滤条件严格程度，最长可能需等待数十秒</p>
      </div>

      <!-- 空状态提示 -->
      <div v-else-if="!searchResult && !searchLoading" class="empty-state">
        <i class="el-icon-video-camera" />
        <h3>抖音视频搜索</h3>
        <p>输入关键词并设置筛选条件，开始搜索热门视频</p>
      </div>

      <!-- 无结果 -->
      <div v-else-if="searchResult && searchResult.items.length === 0" class="empty-state">
        <i class="el-icon-warning-outline" />
        <h3>未找到匹配的视频</h3>
        <p>请尝试调整筛选条件或更换关键词</p>
      </div>

      <!-- 视频结果表格 -->
      <div v-else-if="searchResult && searchResult.items.length > 0" class="table-wrap">
        <el-table
          :data="searchResult.items"
          stripe
          border
          :header-cell-style="{ background: '#f5f7fa', color: '#303133', fontWeight: 600 }"
          style="width: 100%"
          size="small"
        >
          <!-- 封面 -->
          <el-table-column label="封面" width="100" align="center">
            <template slot-scope="{ row }">
              <el-image
                v-if="row.video && row.video.cover_url"
                :src="row.video.cover_url"
                :preview-src-list="[row.video.cover_url]"
                fit="cover"
                style="width: 80px; height: 45px; border-radius: 4px"
              >
                <div slot="error" class="image-error">
                  <i class="el-icon-picture-outline" />
                </div>
              </el-image>
              <span v-else class="text-placeholder">—</span>
            </template>
          </el-table-column>

          <!-- 视频描述 -->
          <el-table-column label="视频描述" min-width="180" show-overflow-tooltip>
            <template slot-scope="{ row }">
              <span>{{ row.desc || '—' }}</span>
            </template>
          </el-table-column>

          <!-- 作者 -->
          <el-table-column label="作者" width="140">
            <template slot-scope="{ row }">
              <div v-if="row.author" class="cell-author">
                <span class="author-name">{{ row.author.nickname || '—' }}</span>
                <i v-if="row.author.is_verified" class="el-icon-circle-check verified-icon" />
              </div>
              <span v-else>—</span>
            </template>
          </el-table-column>

          <!-- 粉丝数 -->
          <el-table-column label="粉丝数" width="90" align="right">
            <template slot-scope="{ row }">
              <span>{{ row.author ? formatNumber(row.author.follower_count) : '—' }}</span>
            </template>
          </el-table-column>

          <!-- 地区 -->
          <el-table-column label="地区" width="60" align="center">
            <template slot-scope="{ row }">
              <span>{{ (row.author && row.author.region) || '—' }}</span>
            </template>
          </el-table-column>

          <!-- 播放量 -->
          <el-table-column label="播放量" width="95" align="right" sortable prop="statistics.play_count">
            <template slot-scope="{ row }">
              <span>{{ row.statistics ? formatNumber(row.statistics.play_count) : '—' }}</span>
            </template>
          </el-table-column>

          <!-- 点赞数 -->
          <el-table-column label="点赞数" width="85" align="right" sortable prop="statistics.digg_count">
            <template slot-scope="{ row }">
              <span class="digg-highlight">
                {{ row.statistics ? formatNumber(row.statistics.digg_count) : '—' }}
              </span>
            </template>
          </el-table-column>

          <!-- 评论数 -->
          <el-table-column label="评论数" width="80" align="right" sortable prop="statistics.comment_count">
            <template slot-scope="{ row }">
              <span>{{ row.statistics ? formatNumber(row.statistics.comment_count) : '—' }}</span>
            </template>
          </el-table-column>

          <!-- 分享数 -->
          <el-table-column label="分享数" width="80" align="right" sortable prop="statistics.share_count">
            <template slot-scope="{ row }">
              <span>{{ row.statistics ? formatNumber(row.statistics.share_count) : '—' }}</span>
            </template>
          </el-table-column>

          <!-- 时长 -->
          <el-table-column label="时长" width="65" align="center">
            <template slot-scope="{ row }">
              <span>{{ row.video ? formatDuration(row.video.duration_ms) : '—' }}</span>
            </template>
          </el-table-column>

          <!-- 分辨率 -->
          <el-table-column label="分辨率" width="70" align="center">
            <template slot-scope="{ row }">
              <span>{{ (row.video && row.video.ratio) || '—' }}</span>
            </template>
          </el-table-column>

          <!-- 音乐 -->
          <el-table-column label="音乐" min-width="110" show-overflow-tooltip>
            <template slot-scope="{ row }">
              <span v-if="row.music && row.music.title">
                {{ row.music.title }}
                <template v-if="row.music.author"> — {{ row.music.author }}</template>
              </span>
              <span v-else>—</span>
            </template>
          </el-table-column>

          <!-- 发布时间 -->
          <el-table-column label="发布时间" width="120" align="center">
            <template slot-scope="{ row }">
              <span>{{ row.create_time ? formatTimestamp(row.create_time) : '—' }}</span>
            </template>
          </el-table-column>

          <!-- 分享链接 -->
          <el-table-column label="分享链接" width="100" align="center">
            <template slot-scope="{ row }">
              <a
                v-if="row.share_url"
                class="link-text"
                @click.prevent="openVideoUrl(row.share_url)"
              >点击此链接</a>
              <span v-else>—</span>
            </template>
          </el-table-column>

          <!-- 播放链接 -->
          <el-table-column label="播放链接" width="100" align="center">
            <template slot-scope="{ row }">
              <a
                v-if="row.video && row.video.play_url"
                class="link-text"
                @click.prevent="openVideoUrl(row.video.play_url)"
              >点击此链接</a>
              <span v-else>—</span>
            </template>
          </el-table-column>

          <!-- AI 评分 -->
          <el-table-column label="AI评分" width="100" align="center">
            <template slot-scope="{ row }">
              <template v-if="row.ai_score != null">
                <el-tag :type="getAiTagType(row.ai_score)" effect="plain">
                  {{ formatAiScore(row.ai_score) }}
                </el-tag>
              </template>
              <span v-else>—</span>
            </template>
          </el-table-column>

          <!-- AI 分类 -->
          <el-table-column label="AI分类" width="120" align="center">
            <template slot-scope="{ row }">
              <span v-if="row.ai_category">{{ row.ai_category }}</span>
              <span v-else>—</span>
            </template>
          </el-table-column>

          <!-- AI 原因 & 画面描述 -->
          <el-table-column label="AI分析说明" min-width="220" show-overflow-tooltip>
            <template slot-scope="{ row }">
              <div>
                <div v-if="row.ai_reason">
                  <el-tooltip :content="row.ai_reason" placement="top">
                    <span class="text-ellipsis">{{ row.ai_reason }}</span>
                  </el-tooltip>
                </div>
                <div v-if="row.ai_cover_description" style="margin-top:6px;">
                  <el-tooltip :content="row.ai_cover_description" placement="top">
                    <span class="text-ellipsis" style="color:#909399;font-size:12px;">画面：{{ row.ai_cover_description }}</span>
                  </el-tooltip>
                </div>
                <span v-if="!row.ai_reason && !row.ai_cover_description">—</span>
              </div>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <!-- 错误提示 -->
      <div v-if="searchError" class="error-state">
        <i class="el-icon-circle-close" />
        <h3>搜索出错</h3>
        <p>{{ searchError }}</p>
        <el-button type="primary" @click="handleSearch">重试</el-button>
      </div>
    </main>
  </div>
</template>

<script>
import { submitSearchTask, getTaskStatus } from '@/api/douyinVideo'

export default {
  name: 'DouyinVideoSearch',

  data() {
    return {
      // 搜索参数
      searchParams: {
        keyword: '',
        min_play_count: 0,
        min_digg_count: 0,
        result_count: 10,
        publish_time: '0',
        filter_duration: '0',
        max_pages: 10,
        ai_analysis_type: 'none'
      },

      formRules: {
        keyword: [
          { required: true, message: '请输入搜索关键词', trigger: 'blur' }
        ]
      },

      resultCountMarks: {
        1: '1',
        25: '25',
        50: '50',
        75: '75',
        100: '100'
      },

      // 搜索状态
      searchResult: null,
      searchLoading: false,
      searchError: '',
      loadingText: '正在提交搜索任务...',

      // 异步任务
      taskId: null,
      taskProgress: null,
      pollingTimer: null,
      pollCount: 0,
      maxPollCount: 500 // 150次 × 2秒 = 5分钟超时
    }
  },

  watch: {
    // 自动保存搜索参数到 localStorage
    searchParams: {
      handler() {
        this.persistParams()
      },
      deep: true
    }
  },

  beforeDestroy() {
    this.stopPolling()
  },

  mounted() {
    this.loadPersisted()
  },

  methods: {
    /**
     * 执行搜索（异步模式）
     */
    async handleSearch() {
      try {
        await this.$refs.searchForm.validate()
      } catch {
        return
      }

      this.searchLoading = true
      this.searchError = ''
      this.searchResult = null
      this.taskProgress = null
      this.loadingText = '正在提交搜索任务...'

      try {
        const params = { ...this.searchParams }
        // 保存当前搜索参数到本地，便于刷新恢复
        this.persistParams()

        // 1. 提交异步任务
        const res = await submitSearchTask(params)

        if (res.code === 20000 && res.task_id) {
          this.taskId = res.task_id
          this.loadingText = '任务已提交，正在后台处理...'
          // 2. 开始轮询
          this.startPolling(res.task_id)
        } else {
          this.searchError = res.message || '任务提交失败'
          this.searchLoading = false
        }
      } catch (error) {
        console.error('提交任务失败:', error)
        this.searchError = error.message || '网络错误，请稍后重试'
        this.searchLoading = false
      }
    },

    /**
     * 开始轮询任务状态
     */
    startPolling(taskId) {
      this.pollCount = 0
      this.stopPolling()

      this.pollingTimer = setInterval(async() => {
        this.pollCount++

        try {
          const res = await getTaskStatus(taskId)

          if (res.code === 20000) {
            if (res.status === 'completed') {
              // 任务完成
              this.stopPolling()
              this.searchLoading = false
              this.searchResult = res.result || null
              // 将结果持久化到 localStorage
              this.persistResult()

              if (this.searchResult && this.searchResult.items) {
                this.$message.success(`搜索完成，共找到 ${this.searchResult.total} 条视频`)
              } else {
                this.searchError = '搜索结果为空'
              }
            } else if (res.status === 'failed') {
              // 任务失败
              this.stopPolling()
              this.searchLoading = false
              this.searchError = res.error || res.message || '任务处理失败'
            } else if (res.status === 'processing') {
              // 更新进度
              if (res.progress) {
                this.taskProgress = {
                  ...res.progress,
                  percent: res.progress.target > 0
                    ? Math.round((res.progress.progress / res.progress.target) * 100)
                    : 0
                }
                this.loadingText = `处理中... ${res.progress.progress}/${res.progress.target}`
              } else {
                this.loadingText = '正在搜索中，请稍候...'
              }
            }
          } else {
            // 非 20000 响应
            this.stopPolling()
            this.searchLoading = false
            this.searchError = res.message || '查询任务状态失败'
          }
        } catch (error) {
          console.error('轮询任务状态失败:', error)
          // 网络错误不一定停止，继续轮询
        }

        // 超时检查
        if (this.pollCount >= this.maxPollCount) {
          this.stopPolling()
          this.searchLoading = false
          this.searchError = '任务处理超时，请稍后重试'
          this.$message.warning('搜索超时')
        }
      }, 10000)
    },

    /**
     * 停止轮询
     */
    stopPolling() {
      if (this.pollingTimer) {
        clearInterval(this.pollingTimer)
        this.pollingTimer = null
      }
    },

    /**
     * 重置搜索条件
     */
    handleReset() {
      this.stopPolling()
      this.$refs.searchForm.resetFields()
      this.searchParams = {
        keyword: '',
        min_play_count: 0,
        min_digg_count: 0,
        result_count: 10,
        publish_time: '0',
        filter_duration: '0',
        max_pages: 10,
        ai_analysis_type: 'none'
      }
      this.searchResult = null
      this.searchError = ''
      this.taskId = null
      this.taskProgress = null
      // 清除持久化数据
      this.clearPersistence()
    },

    /**
     * 打开视频链接
     */
    openVideoUrl(url) {
      if (url) {
        window.open(url, '_blank')
      }
    },

    /**
     * 格式化数字
     */
    formatNumber(num) {
      if (num == null || num === 0) return '0'
      if (num >= 100000000) return (num / 100000000).toFixed(1) + '亿'
      if (num >= 10000) return (num / 10000).toFixed(1) + '万'
      return num.toLocaleString()
    },

    /**
     * 格式化时长（毫秒 → mm:ss）
     */
    formatDuration(ms) {
      if (!ms) return '00:00'
      const totalSeconds = Math.floor(ms / 1000)
      const minutes = Math.floor(totalSeconds / 60)
      const seconds = totalSeconds % 60
      return `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`
    },

    /**
     * 格式化 Unix 时间戳
     */
    formatTimestamp(ts) {
      if (!ts) return '—'
      const date = new Date(ts * 1000)
      const y = date.getFullYear()
      const m = String(date.getMonth() + 1).padStart(2, '0')
      const d = String(date.getDate()).padStart(2, '0')
      const h = String(date.getHours()).padStart(2, '0')
      const min = String(date.getMinutes()).padStart(2, '0')
      return `${y}-${m}-${d} ${h}:${min}`
    },
    /**
     * 根据 ai_score 返回标签类型
     */
    getAiTagType(score) {
      if (score == null) return 'info'
      if (score >= 0.8) return 'success'
      if (score >= 0.5) return 'warning'
      return 'info'
    },

    /**
     * 格式化 AI 分数到两位小数
     */
    formatAiScore(score) {
      if (score == null) return '—'
      try {
        return Number(score).toFixed(2)
      } catch {
        return String(score)
      }
    },

    /** 持久化：localStorage 键名 */
    persistKeys() {
      return {
        params: 'douyin_search_params_v1',
        result: 'douyin_search_result_v1'
      }
    },

    /** 将当前搜索参数保存到 localStorage */
    persistParams() {
      try {
        const key = this.persistKeys().params
        const copy = { ...this.searchParams }
        localStorage.setItem(key, JSON.stringify(copy))
      } catch (e) {
        // ignore storage errors
      }
    },

    /** 将当前搜索结果保存到 localStorage */
    persistResult() {
      try {
        const key = this.persistKeys().result
        // 仅保存需要显示的字段，避免过度占用 storage
        const payload = {
          total: this.searchResult ? this.searchResult.total : 0,
          keyword: this.searchResult ? this.searchResult.keyword : this.searchParams.keyword,
          min_play_count: this.searchResult ? this.searchResult.min_play_count : this.searchParams.min_play_count,
          min_digg_count: this.searchResult ? this.searchResult.min_digg_count : this.searchParams.min_digg_count,
          items: this.searchResult && this.searchResult.items ? this.searchResult.items : []
        }
        localStorage.setItem(key, JSON.stringify(payload))
      } catch (e) {
        // ignore
      }
    },

    /** 从 localStorage 加载持久化的数据 */
    loadPersisted() {
      try {
        const pkey = this.persistKeys().params
        const rkey = this.persistKeys().result

        const rawParams = localStorage.getItem(pkey)
        if (rawParams) {
          const parsed = JSON.parse(rawParams)
          this.searchParams = Object.assign({}, this.searchParams, parsed)
        }

        const rawResult = localStorage.getItem(rkey)
        if (rawResult) {
          const parsed = JSON.parse(rawResult)
          // 合并并赋值为 searchResult，保持界面显示
          this.searchResult = Object.assign({ items: [] }, parsed)
        }
      } catch (e) {
        // ignore
      }
    },

    /** 清除本地持久化 */
    clearPersistence() {
      try {
        const { params, result } = this.persistKeys()
        localStorage.removeItem(params)
        localStorage.removeItem(result)
      } catch (e) {
        // ignore
      }
    }
  }
}
</script>

<style lang="scss" scoped>
$bg-page: #F9FAFB;
$bg-white: #FFFFFF;
$border-color: #E5E7EB;
$text-primary: #1F2937;
$text-secondary: #6B7280;
$text-placeholder: #9CA3AF;
$accent-color: #3B82F6;

.douyin-search-container {
  display: flex;
  height: calc(100vh - 84px);
  background-color: $bg-page;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
}

// ========== 左侧搜索表单区 ==========
.search-sidebar {
  width: 360px;
  min-width: 360px;
  background-color: $bg-white;
  border-right: 1px solid $border-color;
  padding: 20px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;

  .sidebar-title {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 16px;
    font-weight: 600;
    color: $text-primary;
    margin-bottom: 20px;
    padding-bottom: 16px;
    border-bottom: 1px solid $border-color;

    i {
      color: $accent-color;
      font-size: 18px;
    }
  }

  .search-form {
    flex: 1;

    ::v-deep .el-form-item__label {
      font-weight: 500;
      color: $text-secondary;
      padding-bottom: 4px;
    }

    .full-width-input {
      width: 100%;
    }

    .search-btn {
      width: 100%;
      margin-bottom: 8px;
    }
  }
}

// ========== 右侧结果展示区 ==========
.result-area {
  flex: 1;
  overflow: auto;
  padding: 20px 24px;
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid $border-color;
  flex-wrap: wrap;
  gap: 8px;

  .result-summary {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;

    .summary-keyword {
      font-size: 16px;
      font-weight: 600;
      color: $text-primary;

      i {
        color: $accent-color;
      }
    }
  }

  .result-hint {
    font-size: 12px;
    color: $text-placeholder;
  }
}

// 加载状态
.loading-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  color: $text-secondary;

  i {
    font-size: 40px;
    color: $accent-color;
    margin-bottom: 16px;
    animation: rotate 1s linear infinite;
  }

  span {
    font-size: 15px;
  }

  .progress-bar-wrap {
    width: 320px;
    margin-top: 20px;

    .progress-detail {
      font-size: 12px;
      color: $text-placeholder;
      text-align: center;
      margin-top: 8px;
    }
  }

  .loading-hint {
    font-size: 12px;
    color: $text-placeholder;
    margin-top: 8px;
  }
}

// 空状态 / 错误状态
.empty-state,
.error-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 80px 20px;

  i {
    font-size: 56px;
    color: $text-placeholder;
    margin-bottom: 16px;
  }

  h3 {
    font-size: 18px;
    color: $text-secondary;
    margin: 0 0 8px;
    font-weight: 500;
  }

  p {
    font-size: 14px;
    color: $text-placeholder;
    margin: 0;
    text-align: center;
  }
}

.error-state {
  i {
    color: #F56C6C;
  }

  p {
    margin-bottom: 16px;
  }
}

// 表格容器
.table-wrap {
  background: $bg-white;
  border-radius: 4px;

  .text-ellipsis {
    display: inline-block;
    max-width: 360px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    vertical-align: middle;
  }

  .cell-author {
    display: flex;
    align-items: center;
    gap: 4px;

    .author-name {
      font-weight: 500;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .verified-icon {
      color: #409EFF;
      font-size: 14px;
      flex-shrink: 0;
    }
  }

  .digg-highlight {
    color: #E6A23C;
    font-weight: 600;
  }

  .link-text {
    color: $accent-color;
    cursor: pointer;
    font-size: 13px;
    text-decoration: none;

    &:hover {
      color: #1D4ED8;
      text-decoration: underline;
    }
  }

  .image-error {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 100%;
    height: 100%;
    background: #f0f0f0;
    color: $text-placeholder;
    font-size: 20px;
  }

  .text-placeholder {
    color: $text-placeholder;
  }
}

@keyframes rotate {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

// 滚动条
::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}

::-webkit-scrollbar-track {
  background: transparent;
}

::-webkit-scrollbar-thumb {
  background: $border-color;
  border-radius: 3px;

  &:hover {
    background: darken($border-color, 15%);
  }
}

</style>
