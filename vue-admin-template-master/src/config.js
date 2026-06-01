/**
 * 前端统一配置
 * 所有 API 地址、后端 IP/端口 集中在此文件
 * -------------------------------------------------
 * 修改后端地址只需改下面两个值，无需逐个文件去改。
 *
 * 使用方式：
 *   import { API_BASE_URL } from '@/config'
 *
 * 环境变量优先级：
 *   VUE_APP_API_HOST=你的IP        → 覆盖 API_HOST
 *   VUE_APP_API_PORT=你的端口      → 覆盖 API_PORT
 */

// ---- 后端服务器 IP / 域名 ----
const API_HOST = process.env.VUE_APP_API_HOST || 'localhost'

// ---- 后端服务器端口 ----
const API_PORT = '8000'

// ---- 完整 Base URL（自动拼接，禁止手动改） ----
export const API_BASE_URL = `http://${API_HOST}:${API_PORT}`

// ---- 部署说明 ----
// 开发环境：在 .env.development 中设置 VUE_APP_API_HOST / VUE_APP_API_PORT
// 生产环境：在 .env.production 中设置（或打包时通过环境变量注入）
// 不设置则使用上面的默认值
