import request from '@/utils/request'

/**
 * 抖音视频搜索 API（异步任务模式）
 *
 * 流程：
 *   1. submitSearchTask() → 获取 task_id
 *   2. getTaskStatus(taskId) → 轮询直到 completed/failed
 *
 * 请求参数说明：
 * @param {string} keyword - 搜索关键词（必填）
 * @param {number} [min_play_count=0] - 最低播放量，0 表示不限
 * @param {number} [min_digg_count=0] - 最低点赞数，0 表示不限
 * @param {number} [result_count=10] - 期望返回的视频数量，范围 1~100
 * @param {string} [publish_time='0'] - 发布时间: '0'不限 '1'最近一天 '7'最近一周 '180'最近半年
 * @param {string} [filter_duration='0'] - 时长筛选: '0'不限 '0-1'1分钟以内 '1-5'1-5分钟 '5-10000'5分钟以上
 * @param {number} [max_pages=10] - 最大翻页数，范围 1~30
 */

/**
 * 1. 提交异步搜索任务
 * POST /tikhub/search/videos/async
 * @returns {Promise} { code: 20000, task_id: string, message: string }
 */
export function submitSearchTask(params) {
  return request({
    url: '/tikhub/search/videos/async',
    method: 'post',
    data: params
  })
}

/**
 * 2. 查询任务状态
 * GET /tikhub/search/videos/status/{task_id}
 * @param {string} taskId - 任务 ID
 * @returns {Promise}
 */
export function getTaskStatus(taskId) {
  return request({
    url: `/tikhub/search/videos/status/${taskId}`,
    method: 'get'
  })
}

/**
 * 3. 同步搜索（兼容旧版，快速查询场景）
 * POST /tikhub/search/videos/sync
 * @returns {Promise}
 */
export function searchSync(params) {
  return request({
    url: '/tikhub/search/videos/sync',
    method: 'post',
    data: params
  })
}
