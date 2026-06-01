import asyncio
import base64
import json
import logging
import random
import time
import uuid
from typing import Optional
from datetime import datetime

import httpx
import requests
from fastapi import APIRouter, HTTPException, Depends
from openai import OpenAI, AuthenticationError, PermissionDeniedError, RateLimitError, APITimeoutError
from pydantic import BaseModel, Field

from middleware.permission import get_current_user
from config.config import TIKHUB_API_TOKEN, TIKHUB_BASE_URL
from routes.chat import call_llm_api

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tikhub", tags=["TikHub搜索"])

# ==========================================
# 任务管理配置
# ==========================================
TASK_EXPIRE_SECONDS = 300  # 任务保留5分钟
TASK_DB = {}  # 任务数据库
DB_LOCK = asyncio.Lock()  # 异步锁

# ==========================================
# 请求 / 响应数据模型
# ==========================================

class VideoSearchRequest(BaseModel):
    """视频搜索请求参数"""
    keyword: str = Field(..., description="搜索关键词", example="人工智能")
    min_play_count: int = Field(0, ge=0, description="最低播放量，0=不限", example=10000)
    min_digg_count: int = Field(0, ge=0, description="最低点赞数，0=不限", example=500)
    result_count: int = Field(10, ge=1, le=100, description="期望返回的视频数量（1-100）", example=10)
    publish_time: str = Field("0", description="发布时间筛选：0=不限 1=最近一天 7=最近一周 180=最近半年")
    filter_duration: str = Field("0", description="视频时长：0=不限 0-1=1分钟内 1-5=1-5分钟 5-10000=5分钟以上")
    max_pages: int = Field(10, ge=1, le=30, description="最大翻页数（防止死循环），默认10页")
    ai_analysis_type: str = Field("simple", description="AI分析类型: none=不分析, simple=简单分析(仅标题), complex=复杂分析(理解视频内容)", example="simple")
    ai_filter_threshold: float = Field(0.7, ge=0.0, le=1.0, description="AI过滤阈值，高于此分数的视频才会返回", example=0.7)


class AuthorInfo(BaseModel):
    uid: str
    nickname: str
    is_verified: bool
    region: str
    avatar_url: str
    follower_count: int


class VideoStatistics(BaseModel):
    play_count: int
    digg_count: int
    comment_count: int
    share_count: int


class VideoInfo(BaseModel):
    cover_url: str
    play_url: str
    duration_ms: int
    ratio: str


class MusicInfo(BaseModel):
    music_id: str
    title: str
    author: str


class VideoItem(BaseModel):
    aweme_id: str
    desc: str
    create_time: int
    share_url: str
    author: AuthorInfo
    statistics: VideoStatistics
    video: VideoInfo
    music: MusicInfo
    ai_score: Optional[float] = None
    ai_category: Optional[str] = None
    ai_reason: Optional[str] = None
    ai_cover_description: Optional[str] = None  # AI 对封面图的描述


class VideoSearchResponse(BaseModel):
    total: int = Field(..., description="实际返回的视频数量")
    keyword: str
    min_play_count: int
    min_digg_count: int
    items: list[VideoItem]
    search_stats: Optional[dict] = None


# ==========================================
# 工具函数
# ==========================================

def _safe_str(val, default: str = "") -> str:
    return str(val) if val is not None else default


def _safe_int(val, default: int = 0) -> int:
    try:
        return int(val)
    except (TypeError, ValueError):
        return default


def _first_url(url_list) -> str:
    """安全地取 url_list 第一个元素"""
    if isinstance(url_list, list) and url_list:
        return url_list[0]
    return ""


def _parse_video_item(raw: dict) -> Optional[VideoItem]:
    """将 TikHub 原始视频 dict 解析为 VideoItem，解析失败返回 None"""
    try:
        # TikHub API 返回的视频数据可能在 aweme_info 中，也可能直接在顶层
        aweme_info = raw.get("aweme_info") or raw
        
        aweme_id = _safe_str(aweme_info.get("aweme_id"))
        if not aweme_id:
            return None

        # 作者信息（优先从 aweme_info 中获取）
        author_raw = aweme_info.get("author") or {}
        avatar_thumb = author_raw.get("avatar_thumb") or {}
        author = AuthorInfo(
            uid=_safe_str(author_raw.get("uid")),
            nickname=_safe_str(author_raw.get("nickname")),
            is_verified=bool(author_raw.get("is_verified", False)),
            region=_safe_str(author_raw.get("region")),
            avatar_url=_first_url(avatar_thumb.get("url_list")),
            follower_count=_safe_int(author_raw.get("follower_count")),
        )

        # 互动统计（从 aweme_info.statistics 获取）
        stats_raw = aweme_info.get("statistics") or {}
        statistics = VideoStatistics(
            play_count=_safe_int(stats_raw.get("play_count")),
            digg_count=_safe_int(stats_raw.get("digg_count")),
            comment_count=_safe_int(stats_raw.get("comment_count")),
            share_count=_safe_int(stats_raw.get("share_count")),
        )

        # 视频播放信息（从 aweme_info.video 获取）
        video_raw = aweme_info.get("video") or {}
        play_addr = video_raw.get("play_addr") or {}
        cover = video_raw.get("cover") or {}
        video_info = VideoInfo(
            cover_url=_first_url(cover.get("url_list")),
            play_url=_first_url(play_addr.get("url_list")),
            duration_ms=_safe_int(video_raw.get("duration")),
            ratio=_safe_str(video_raw.get("ratio")),
        )

        # 音乐信息（从 aweme_info.music 获取）
        music_raw = aweme_info.get("music") or {}
        music_info = MusicInfo(
            music_id=_safe_str(music_raw.get("id_str")),
            title=_safe_str(music_raw.get("title")),
            author=_safe_str(music_raw.get("author")),
        )

        return VideoItem(
            aweme_id=aweme_id,
            desc=_safe_str(aweme_info.get("desc")),
            create_time=_safe_int(aweme_info.get("create_time")),
            share_url=_safe_str(aweme_info.get("share_url")),
            author=author,
            statistics=statistics,
            video=video_info,
            music=music_info,
        )
    except Exception as e:
        logger.warning("解析视频条目失败: %s | raw_keys=%s", e, list(raw.keys())[:10])
        return None


# 视频理解专用模型列表（按优先级排序）
VIDEO_MODEL_FALLBACKS = [
    "gemini-3-flash-preview",
    "gemini-3.1-pro-preview",
    "gemini-3-pro-preview",
    "gemini-2.5-flash",
    "gemini-2.5-pro",
]


def _call_video_understanding_api(video_url: str, prompt: str, model_index=0, retry_count=0, api_key_index=0) -> str:
    """
    调用灵芽AI平台的Gemini原生API进行视频理解
    由于视频文件可能较大（导致413错误），优先使用 File API 上传然后再分析
    """
    from config.config import LINGYAAI_API_KEYS

    if model_index >= len(VIDEO_MODEL_FALLBACKS):
        raise Exception("所有视频理解模型均不可用，请稍后重试")

    current_model = VIDEO_MODEL_FALLBACKS[model_index]

    if api_key_index >= len(LINGYAAI_API_KEYS):
        return _call_video_understanding_api(video_url, prompt, model_index + 1, 0, 0)

    current_api_key = LINGYAAI_API_KEYS[api_key_index]

    # 下载视频
    try:
        logger.info(f"正在下载视频: {video_url[:80]}...")
        # 视频可能较大，使用 stream 并且限制大小
        resp = requests.get(video_url, timeout=120)
        resp.raise_for_status()
        video_bytes = resp.content
        logger.info(f"视频下载完成: {len(video_bytes)} bytes")
    except Exception as e:
        logger.error(f"下载视频失败: {video_url}, 错误: {e}")
        raise

    video_size_mb = len(video_bytes) / (1024 * 1024)
    logger.info(f"视频大小: {video_size_mb:.2f} MB")

    try:
        if video_size_mb > 15:
            # 视频大于 15MB，使用 File API 上传
            # https://api.lingyaai.cn/upload/v1beta/files
            logger.info(f"视频超过15MB，使用 File API 机制上传...")
            upload_url = f"https://api.lingyaai.cn/upload/v1beta/files?key={current_api_key}"
            headers = {
                "X-Goog-Upload-Protocol": "raw",
                "X-Goog-Upload-Command": "start, upload, finalize",
                "X-Goog-Upload-Header-Content-Length": str(len(video_bytes)),
                "X-Goog-Upload-Header-Content-Type": "video/mp4",
                "Content-Type": "video/mp4"
            }
            upload_resp = requests.post(upload_url, headers=headers, data=video_bytes, timeout=300)
            upload_resp.raise_for_status()
            file_data = upload_resp.json()
            file_uri = file_data.get("file", {}).get("uri")
            
            if not file_uri:
                 raise Exception(f"文件上传失败，返回数据异常: {file_data}")
                 
            logger.info(f"文件上传成功，URI: {file_uri}")
            
            payload = {
                "contents": [{
                    "parts": [
                        {"text": prompt},
                        {"file_data": {"mime_type": "video/mp4", "file_uri": file_uri}}
                    ]
                }]
            }
        else:
            # 文件较小，直接 base64
            video_b64 = base64.b64encode(video_bytes).decode('utf-8')
            payload = {
                "contents": [{
                    "parts": [
                        {"text": prompt},
                        {"inline_data": {"mime_type": "video/mp4", "data": video_b64}}
                    ]
                }]
            }

        # 使用Gemini原生端点进行生成
        api_url = f"https://api.lingyaai.cn/v1beta/models/{current_model}:generateContent?key={current_api_key}"
        logger.info(f"正在使用模型 {current_model} 分析视频...")
        response = requests.post(api_url, json=payload, timeout=300)
        response.raise_for_status()
        result = response.json()

        # 解析Gemini响应格式: candidates[0].content.parts[0].text
        candidates = result.get("candidates", [])
        if candidates and len(candidates) > 0:
            parts = candidates[0].get("content", {}).get("parts", [])
            if parts and len(parts) > 0:
                text = parts[0].get("text", "")
                logger.info(f"模型 {current_model} 视频分析成功")
                return text

        logger.warning(f"模型 {current_model} 返回空响应")
        return ""
    except Exception as e:
        error_str = str(e).lower()

        # API Key 相关错误：切换 Key
        if any(kw in error_str for kw in ["401", "403", "unauthorized", "invalid key", "incorrect api key", "authentication", "api key has been disabled"]):
            if api_key_index + 1 < len(LINGYAAI_API_KEYS):
                logger.warning(f"API Key {api_key_index} 认证失败，切换到下一个 Key...")
                return _call_video_understanding_api(video_url, prompt, model_index, 0, api_key_index + 1)
            else:
                logger.error("所有 API Key 均认证失败，尝试降级模型...")
                return _call_video_understanding_api(video_url, prompt, model_index + 1, 0, 0)
        # 可重试错误：指数退避
        elif "429" in error_str or "rate limit" in error_str or "quota" in error_str or "timeout" in error_str:
            max_retries = 3
            base_delay = 2.0
            if retry_count < max_retries:
                delay = min(base_delay * (2 ** retry_count), 60.0)
                jitter = random.uniform(0, delay * 0.1)
                total_delay = delay + jitter
                logger.warning(f"模型 {current_model} 遇到可重试错误，{total_delay:.1f}秒后退避重试...")
                time.sleep(total_delay)
                return _call_video_understanding_api(video_url, prompt, model_index, retry_count + 1, api_key_index)
            else:
                logger.warning(f"模型 {current_model} 重试次数用尽，降级到下一个备选模型...")
                return _call_video_understanding_api(video_url, prompt, model_index + 1, 0, 0)
        else:
            logger.error(f"模型 {current_model} 遇到严重错误: {str(e)}")
            raise


async def _ai_filter_videos_simple(
    videos: list[VideoItem],
    keyword: str,
    threshold: float = 0.5,
) -> list[VideoItem]:
    """
    简单分析：仅基于标题/描述进行批量文本分析（不下载视频）
    """
    if not videos:
        return []

    # 构建批量评估提示词
    video_descriptions = []
    for i, video in enumerate(videos):
        video_descriptions.append(
            f"视频{i+1}:\n"
            f"- 标题/描述: {video.desc[:200]}\n"
            f"- 播放量: {video.statistics.play_count}\n"
            f"- 点赞数: {video.statistics.digg_count}\n"
            f"- 评论数: {video.statistics.comment_count}\n"
        )

    system_prompt = f"""

你是一位资深短视频内容筛选专家，专注于从药品/保健品相关视频中筛选**“高转化潜力的真实内容”**。你的核心目标是挖掘两类视频：**普通用户的真实体验**和**商家/源头的实拍展示**。
关键词：{keyword}
---

###  用户核心需求

用户希望看到**“所见即所得”**的真实内容，具体包含：
1.  **真实用户软种草**：侧重生活化场景、沉浸式使用体验、个人问题解决过程。
2.  **商家/源头实拍（重点加分）**：侧重展示货源真实性、产品细节、打包发货过程、店铺/仓库实拍。这类视频通过展示“正品”、“现货”、“源头”来建立信任，直接激发购买欲望。

**必须严格排除：**
-   **权威背书**：医生、专家、教授、白大褂出镜（无论是否推销）。
-   **劣质硬广**：纯文字滚动、画质模糊、夸张叫卖（如“不买后悔一辈子”）、无实物展示的纯口播。
-   **违规承诺**：涉及“根治”、“百分百治愈”等绝对化医疗用语。

---

###  评分体系（0-1之间）

#### 高分 (0.8-1.0)：真实种草 & 商家实拍（理想内容）
-   **商家/源头实拍类（符合此条即为高分）**：
    -   **场景真实**：背景为仓库、药房货架、打包台、工厂流水线或柜台。
    -   **动作真实**：展示打包发货、拿取产品特写、展示产品质地/包装细节、撕开包装等。
    -   **文案直接**：强调“正品”、“现货”、“不怕试”、“源头直发”、“老顾客回购”。虽有推销意图，但基于真实货源展示，能建立信任感。
    -   **典型表达**：“大黑丸子正品，不怕您试”、“今天给老顾客发一箱”、“看看这丸子质地”、“恒玉佳正品现货”。
-   **真实用户分享类**：
    -   生活化场景：居家、办公室、车内等。
    -   体验真实：分享个人感受、前后对比（非医疗承诺）、回购记录。
    -   语言自然：口语化，无明显的播音腔或广告腔。

#### 中高分 (0.6-0.8)：轻度推荐/图文展示
-   简单的产品展示，无明显人物出镜，但画面清晰，能看清产品细节。
-   文案中规中矩，主要介绍产品规格或基本用途，无强烈情绪煽动，但也无明显违规。

#### 低分 (0-0.4)：权威推荐/劣质硬广/科普（必须排除）
-   **权威背书**：医生、药师、专家、教授、官方机构出镜或引用权威名义。
-   **劣质硬广**：纯文字滚动、画质极其低劣、夸张叫卖（如“神药”、“祖传秘方包治百病”）、无实物展示的纯口播。
-   **违规承诺**：涉及“治愈”、“根治”、“无效退款”（非商家售后保障，而是功效承诺）等违规词汇。
-   **纯科普**：枯燥的医学知识讲解，无产品关联或关联度极低。

---

### ️ 评分权重（请务必按此权重综合评分）

1.  **视觉真实性（40%）**：是否为实拍？是否展示了真实的货物、场景或人物？（**商家仓库实拍**和**用户生活实拍**同等重要，均视为高真实性）
2.  **购买激发力（30%）**：是否能直接让人产生“这是真货”或“我也想要”的冲动？（强调**现货、正品、细节展示、不怕试**的内容给高分）
3.  **合规性审查（20%）**：是否排除了医生/专家背书？是否避免了严重的违规功效承诺？
4.  **内容相关性（10%）**：与搜索关键词的匹配程度。

---

### ️ 分类标签（每个视频必须选一个）

-   **“真实种草”**：包含**用户真实体验**和**商家/源头实拍**两类。画面真实，能建立信任感，直接激发购买欲（对应高分 0.8-1.0）。
-   **“轻推荐”**：简单的产品展示或图文，无功无过，信息量一般（对应中高分 0.6-0.8）。
-   **“权威推荐”**：医生/专家/官方机构出镜（对应低分 0-0.4，必须排除）。
-   **“硬广/科普”**：纯口播叫卖、画质低劣、纯科普教育（对应低分 0-0.4，必须排除）。
-   **“无关”**：与关键词无关（对应低分 0-0.4）。

---

###  示例分析（Few-Shot）

**输入内容：**
`4.12 06/27 b@a.nD ygb:/ 大黑丸子正品，不怕您试！ 恒玉佳锁阳固精丸大蜜丸大力丸# 健康好物计划 # 黑丸子购买`

**分析逻辑：**
-   **视觉/场景推测**：文案强调“正品”、“不怕您试”，通常配合展示产品实物、包装或仓库背景，属于典型的“商家实拍”风格。
-   **购买激发力**：“不怕您试”直接击中用户担心买到假货的痛点，建立了信任感，购买意图明确且有效。
-   **合规性**：虽然用了“大力丸”这种俗称，但未出现医生白大褂，也未承诺“根治”，属于商家正常营销范畴。

**评分结果：**
-   **分数**：0.9
-   **类别**：真实种草
-   **理由**：符合“商家/源头实拍”的高分标准，通过强调“正品”和自信的态度（不怕试）来建立信任，直接激发购买欲望。

---

以下是待评估的视频列表：
{chr(10).join(video_descriptions)}

请以JSON格式返回结果，格式如下：
{{
  "scores": [
    {{"video_index": 1, "score": 0.92, "category": "真实种草", "reason": "真实用户分享日常服用体验，生活化vlog场景，无权威背书，语言自然口语化，符合软种草特征"}},
    {{"video_index": 2, "score": 0.15, "category": "权威推荐", "reason": "医生出镜穿白大褂推荐产品，属于权威背书类内容，不符合软种草需求，必须排除"}},
    {{"video_index": 3, "score": 0.72, "category": "轻推荐", "reason": "商家实拍展示产品使用场景，风格较自然，无硬推销用语和医疗承诺"}}
  ]
}}

**重要：**
- 只返回JSON，不要有其他文字
- 确保每个视频都有评分、分类和原因
- score必须是0-1之间的数字
- category必须是五个标签之一：真实种草、轻推荐、权威推荐、硬广/科普、无关
- reason要简洁明了，说明打分原因和分类依据，特别要说明是否涉及医生/专家/官方推荐"""

    try:
        response_text = await asyncio.to_thread(call_llm_api, [system_prompt])
        response_text = response_text.strip()

        # 尝试提取JSON（有时AI会返回markdown代码块）
        if '```json' in response_text:
            json_str = response_text.split('```json')[1].split('```')[0].strip()
        elif '```' in response_text:
            json_str = response_text.split('```')[1].split('```')[0].strip()
        else:
            json_str = response_text

        result = json.loads(json_str)
        scores_data = result.get("scores", [])

        # 创建分数、分类、原因映射
        score_map = {}
        category_map = {}
        reason_map = {}
        for item in scores_data:
            idx = item.get("video_index")
            if idx is not None:
                score_map[idx] = item.get("score", 0.5)
                category_map[idx] = item.get("category", "未知")
                reason_map[idx] = item.get("reason", "")

        # 过滤并排序
        filtered_videos = []
        for i, video in enumerate(videos):
            idx = i + 1
            score = score_map.get(idx, 0.5)
            if score >= threshold:
                video._ai_score = score
                video._ai_category = category_map.get(idx, "未知")
                video._ai_reason = reason_map.get(idx, "")
                video._ai_cover_description = ""
                filtered_videos.append(video)

        # 按AI分数降序排列
        filtered_videos.sort(key=lambda x: getattr(x, '_ai_score', 0.5), reverse=True)

        logger.info(
            "[AI简单分析] 关键词='%s', 原始视频数=%d, 过滤后=%d, 阈值=%.2f",
            keyword, len(videos), len(filtered_videos), threshold
        )

        return filtered_videos
    except Exception as e:
        logger.error(f"[AI简单分析] 分析失败: {e}")
        # 失败时返回原始列表
        return videos


async def _ai_filter_videos(
    videos: list[VideoItem],
    keyword: str,
    threshold: float = 0.7,
    model: str = "gemini-2.0-flash",
) -> list[VideoItem]:
    """
    复杂分析：使用多模态AI对视频列表进行深度分析（视频内容 + 描述）
    逐个视频调用AI，结合视频画面进行更精准的判断

    Args:
        videos: 待过滤的视频列表
        keyword: 搜索关键词
        threshold: 相关性阈值，高于此分数的视频才会保留
        model: 已废弃，保留参数兼容旧调用

    Returns:
        过滤后的视频列表（按相关性分数降序排列）
    """
    if not videos:
        return []

    filtered_videos = []

    for i, video in enumerate(videos):
        # 构建多模态 prompt
        system_prompt = f"""你是一位资深短视频内容筛选专家，专门从药品/保健品相关视频中筛选"真实用户软种草"内容，同时坚决排除"医生/专家权威推荐"和"硬广推销"内容。你需要结合视频画面内容和文字描述进行综合判断。

搜索关键词: "{keyword}"

视频信息:
- 标题/描述: {video.desc[:300]}
- 播放量: {video.statistics.play_count}
- 点赞数: {video.statistics.digg_count}
- 评论数: {video.statistics.comment_count}

**你的任务：**
1. 仔细观察视频内容，描述画面中展示的内容（特别注意人物身份：是否穿白大褂、是否有专业头衔、是否在医院/诊所场景）
2. 结合标题/描述，判断这个视频是否为真实用户的软种草分享，还是权威推荐/硬广/科普
3. 给出 0-1 的评分和分类

**评分体系（0-1之间）：**
- **高分 (0.8-1.0)**：真实用户软种草（理想内容）
  - 商家或素人账号展示产品，但拍摄风格真实自然
  - 创作者为普通消费者/个人用户，非医生/专家/官方身份
  - 生活化场景：日常vlog、真实使用记录、问题解决过程的分享
  - 沉浸式体验：展示使用过程、真实感受分享、个人前后对比（非医疗功效承诺）
  - 无明显带货意图，但真实感强，能引发共鸣和购买欲望
  - 语言自然、口语化，像朋友间闲聊推荐

- **中高分 (0.6-0.8)**：轻度推荐/商家实拍
  - 有轻微推荐意图，但无硬推销感和医疗承诺
  - 场景化展示为主，非权威背书

- **低分 (0-0.4)**：权威推荐/硬广/科普（必须排除）
  - 医生、药师、专家、教授、官方机构出镜或背书（无论是否推销）
  - 白大褂、医院场景、专业头衔（如"XX主任""XX医师"）等权威符号
  - 直接医疗功效承诺："治愈""根治""百分百有效""临床验证"
  - 硬广推销：直播带货、生硬广告语、过度营销、吆喝式售卖
  - 纯科普/医学教育：说明书式讲解、成分分析、疾病知识科普
  - 新闻报道/政策解读

**分类标签（必须选一个）：**
- "真实种草" — 真实用户软种草，生活化场景分享，非权威身份（对应高分 0.8-1.0）
- "轻推荐" — 轻度推荐或商家实拍，风格较自然，无权威背书（对应中高分 0.6-0.8）
- "权威推荐" — 医生/专家/官方机构推荐或背书（对应低分 0-0.4，必须排除）
- "硬广/科普" — 硬推销、纯科普、功效承诺、新闻报道（对应低分 0-0.4，必须排除）
- "无关" — 与关键词关联度低（对应低分 0-0.4）

请以JSON格式返回结果：
{{
  "score": 0.85,
  "category": "真实种草",
  "reason": "判断理由...",
  "cover_description": "视频内容描述：画面中一位女性手持XX产品，背景为室内家居场景..."
}}

**重要：**
- 只返回JSON，不要有其他文字
- score必须是0-1之间的数字
- category必须是五个标签之一：真实种草、轻推荐、权威推荐、硬广/科普、无关
- reason要简洁明了，说明打分原因和分类依据，特别要说明是否涉及医生/专家/官方推荐
- cover_description要详细描述视频画面内容，特别注意人物身份和场景特征"""

        try:
            if not video.video.play_url:
                logger.warning(f"视频 {video.aweme_id} 无播放地址，跳过视频分析")
                video._ai_score = 0.5
                video._ai_category = "未知"
                video._ai_reason = "无视频播放地址"
                video._ai_cover_description = ""
                filtered_videos.append(video)
                continue

            response_text = await asyncio.to_thread(
                _call_video_understanding_api,
                video.video.play_url,
                system_prompt
            )
            response_text = response_text.strip()

            # 尝试提取JSON（有时AI会返回markdown代码块）
            if '```json' in response_text:
                json_str = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                json_str = response_text.split('```')[1].split('```')[0].strip()
            else:
                json_str = response_text

            result = json.loads(json_str)
            score = result.get("score", 0.5)
            category = result.get("category", "未知")
            reason = result.get("reason", "")
            cover_description = result.get("cover_description", "")

            if score >= threshold:
                video._ai_score = score
                video._ai_category = category
                video._ai_reason = reason
                video._ai_cover_description = cover_description
                filtered_videos.append(video)
        except Exception as e:
            logger.warning(f"视频 {video.aweme_id} AI分析失败: {e}")
            # 分析失败时保留，避免漏掉
            video._ai_score = 0.5
            video._ai_category = "未知"
            video._ai_reason = f"分析失败: {str(e)}"
            video._ai_cover_description = ""
            filtered_videos.append(video)

    # 按AI分数降序排列
    filtered_videos.sort(key=lambda x: getattr(x, '_ai_score', 0.5), reverse=True)

    logger.info(
        "[AI过滤] 关键词='%s', 原始视频数=%d, 过滤后=%d, 阈值=%.2f",
        keyword, len(videos), len(filtered_videos), threshold
    )

    return filtered_videos


# ==========================================
# 内部：调用 TikHub Video Search V1 API
# ==========================================

async def _fetch_video_search_page(
    client: httpx.AsyncClient,
    keyword: str,
    cursor: int,
    search_id: str,
    backtrace: str,
    publish_time: str,
    filter_duration: str,
) -> dict:
    """调用 TikHub fetch_video_search_v1，返回原始响应 dict"""
    url = f"{TIKHUB_BASE_URL}/api/v1/douyin/search/fetch_video_search_v1"
    headers = {
        "Authorization": f"Bearer {TIKHUB_API_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "keyword": keyword,
        "cursor": cursor,
        "sort_type": "1",          # 固定按"最多点赞"排序
        "publish_time": publish_time,
        "filter_duration": filter_duration,
        "content_type": "1",       # 固定只取视频类型
        "search_id": search_id,
        "backtrace": backtrace,
    }

    logger.info(
        "[TikHub] 请求视频搜索: keyword=%s cursor=%d search_id=%s",
        keyword, cursor, search_id or "（首页）",
    )

    resp = await client.post(url, headers=headers, json=payload, timeout=30.0)
    
    # 记录响应状态码和内容（用于调试）
    logger.info(
        "[TikHub] 响应状态码: %d, 响应内容前200字符: %s",
        resp.status_code,
        resp.text[:200] if resp.status_code != 200 else "OK"
    )
    
    resp.raise_for_status()
    return resp.json()


# ==========================================
# 任务管理函数
# ==========================================

async def _cleanup_expired_tasks():
    """清理已过期的任务"""
    now = time.time()
    expired_keys = []
    async with DB_LOCK:
        for task_id, task_info in TASK_DB.items():
            if now - task_info.get("_created_at", 0) > TASK_EXPIRE_SECONDS:
                expired_keys.append(task_id)
        for key in expired_keys:
            del TASK_DB[key]
    if expired_keys:
        logger.info(f"已清理 {len(expired_keys)} 个过期TikHub任务")


async def _get_task_status(task_id: str) -> Optional[dict]:
    """获取任务状态"""
    async with DB_LOCK:
        return TASK_DB.get(task_id)


async def _update_task_status(task_id: str, status: str, result: dict = None, error: str = None):
    """更新任务状态"""
    async with DB_LOCK:
        if task_id in TASK_DB:
            TASK_DB[task_id]["status"] = status
            if result is not None:
                TASK_DB[task_id]["result"] = result
            if error is not None:
                TASK_DB[task_id]["error"] = error
            if status in ["completed", "failed"]:
                TASK_DB[task_id]["_finished_at"] = time.time()


async def _create_task(task_id: str, request_data: dict):
    """创建新任务"""
    async with DB_LOCK:
        TASK_DB[task_id] = {
            "status": "processing",
            "result": None,
            "input": request_data,
            "_created_at": time.time(),
            "_finished_at": None
        }


# ==========================================
# 后台任务处理函数
# ==========================================

async def _process_video_search_task(
    task_id: str,
    req: VideoSearchRequest
):
    """
    后台处理视频搜索任务
    使用异步队列和并发处理提升性能
    """
    try:
        if not TIKHUB_API_TOKEN:
            await _update_task_status(
                task_id, 
                "failed", 
                error="TikHub API Token 未配置"
            )
            return

        collected: list[VideoItem] = []
        cursor = 0
        search_id = ""
        backtrace = ""
        stats = {
            "pages_searched": 0, 
            "total_fetched": 0, 
            "basic_filtered": 0, 
            "ai_filtered": 0
        }

        async with httpx.AsyncClient() as client:
            for page in range(1, req.max_pages + 1):
                # 检查任务是否被取消
                task_status = await _get_task_status(task_id)
                if task_status and task_status.get("status") == "cancelled":
                    logger.info(f"[任务 {task_id}] 已被取消")
                    return

                try:
                    raw_resp = await _fetch_video_search_page(
                        client=client,
                        keyword=req.keyword,
                        cursor=cursor,
                        search_id=search_id,
                        backtrace=backtrace,
                        publish_time=req.publish_time,
                        filter_duration=req.filter_duration,
                    )
                except httpx.HTTPStatusError as e:
                    logger.error("[TikHub] HTTP 错误: %s", e)
                    await _update_task_status(
                        task_id,
                        "failed",
                        error=f"TikHub API 请求失败: HTTP {e.response.status_code}"
                    )
                    return
                except httpx.RequestError as e:
                    logger.error("[TikHub] 网络请求异常: %s", e)
                    await _update_task_status(
                        task_id,
                        "failed",
                        error=f"TikHub API 网络异常: {e}"
                    )
                    return

                # ---- 解析分页状态 ----
                data_list = raw_resp.get("data", {})
                if isinstance(data_list, dict):
                    inner = data_list
                else:
                    inner = {}

                video_list = inner.get("data") or []
                next_cursor = _safe_int(inner.get("cursor"), default=cursor)
                has_more = _safe_int(inner.get("has_more"), default=0)
                next_search_id = _safe_str((inner.get('extra') or {}).get('logid'), "")
                next_backtrace = _safe_str(inner.get("backtrace") or raw_resp.get("backtrace"), "")

                stats["pages_searched"] += 1
                stats["total_fetched"] += len(video_list)

                logger.info(
                    "[TikHub] 第%d页：原始视频数=%d has_more=%d next_cursor=%d",
                    page, len(video_list), has_more, next_cursor,
                )

                # ---- 解析 + 基础条件过滤 ----
                page_filtered = []
                for raw_item in video_list:
                    item = _parse_video_item(raw_item)
                    if item is None:
                        continue

                    play_ok = (req.min_play_count == 0 or item.statistics.play_count >= req.min_play_count)
                    digg_ok = (req.min_digg_count == 0 or item.statistics.digg_count >= req.min_digg_count)

                    if req.min_play_count > 0 and item.statistics.play_count == 0:
                        if not digg_ok:
                            continue
                    elif not (play_ok or digg_ok):
                        continue

                    page_filtered.append(item)

                stats["basic_filtered"] += len(page_filtered)

                # ---- AI 过滤（根据分析类型）----
                ai_count = len(page_filtered)
                if req.ai_analysis_type != "none" and page_filtered:
                    try:
                        if req.ai_analysis_type == "simple":
                            ai_result = await _ai_filter_videos_simple(
                                page_filtered,
                                req.keyword,
                                req.ai_filter_threshold
                            )
                        else:  # complex
                            ai_result = await _ai_filter_videos(
                                page_filtered,
                                req.keyword,
                                req.ai_filter_threshold
                            )
                        ai_count = len(ai_result)
                    except Exception as e:
                        logger.warning("[AI过滤] 首次调用失败: %s, 尝试使用备选模型重试...", str(e))
                        try:
                            if req.ai_analysis_type == "simple":
                                ai_result = await _ai_filter_videos_simple(
                                    page_filtered,
                                    req.keyword,
                                    req.ai_filter_threshold
                                )
                            else:  # complex
                                ai_result = await _ai_filter_videos(
                                    page_filtered,
                                    req.keyword,
                                    req.ai_filter_threshold,
                                    model="gemini-2.5-flash"
                                )
                            ai_count = len(ai_result)
                        except Exception as e2:
                            logger.error("[AI过滤] 备选模型也失败: %s, 降级返回原始列表", str(e2))
                            ai_result = page_filtered
                            ai_count = len(page_filtered)
                    stats["ai_filtered"] += ai_count
                    collected.extend(ai_result)
                else:
                    collected.extend(page_filtered)

                logger.info(
                    "第 %d 页: 获取 %d 条, 基础过滤后 %d 条, AI过滤后 %d 条, 累计合格 %d 条",
                    page, len(video_list), len(page_filtered), ai_count, len(collected)
                )

                # 更新任务进度
                await _update_task_status(
                    task_id,
                    "processing",
                    result={
                        "progress": len(collected),
                        "target": req.result_count,
                        "pages_searched": stats["pages_searched"]
                    }
                )

                # ---- 达标检查 — 达到目标数量立即停止 ----
                if len(collected) >= req.result_count:
                    break

                # ---- 检查是否还有更多页 ----
                if not has_more or not video_list:
                    logger.info("[TikHub] 没有更多数据，停止翻页（已翻 %d 页）", page)
                    break

                # 更新翻页参数
                cursor = next_cursor
                search_id = next_search_id
                backtrace = next_backtrace
                await asyncio.sleep(0.5)

        # 按点赞量降序排列
        collected.sort(key=lambda x: x.statistics.digg_count, reverse=True)
        result = collected[: req.result_count]

        # 将 AI 评估结果映射到 VideoItem 对应字段
        for video in result:
            if hasattr(video, '_ai_score'):
                video.ai_score = video._ai_score
            if hasattr(video, '_ai_category'):
                video.ai_category = video._ai_category
            if hasattr(video, '_ai_reason'):
                video.ai_reason = video._ai_reason
            if hasattr(video, '_ai_cover_description'):
                video.ai_cover_description = video._ai_cover_description

        logger.info(
            "搜索完成: 共搜索 %d 页, 获取 %d 条, 最终返回 %d 条",
            stats["pages_searched"], stats["total_fetched"], len(result)
        )

        # 构建响应
        response_data = VideoSearchResponse(
            total=len(result),
            keyword=req.keyword,
            min_play_count=req.min_play_count,
            min_digg_count=req.min_digg_count,
            items=result,
            search_stats=stats,
        )

        # 更新任务为完成状态
        await _update_task_status(
            task_id,
            "completed",
            result=response_data.dict()
        )

    except Exception as e:
        logger.error(f"[任务 {task_id}] 处理失败: {str(e)}", exc_info=True)
        await _update_task_status(
            task_id,
            "failed",
            error=str(e)
        )

# ==========================================
# 接口：视频搜索（异步任务模式）
# ==========================================

@router.post(
    "/search/videos/async",
    summary="抖音视频搜索（异步任务模式）",
    description=(
        "根据关键词搜索抖音视频，采用异步任务模式。\n\n"
        "1. 提交搜索任务，立即返回任务ID\n"
        "2. 使用任务ID查询任务状态和结果\n"
        "3. 支持自动翻页、AI智能过滤等功能"
    ),
)
async def search_videos_async(req: VideoSearchRequest):
    """
    异步视频搜索接口
    立即返回任务ID，后台处理搜索任务
    """
    try:
        # 生成任务ID
        task_id = str(uuid.uuid4())
        
        # 创建任务记录
        await _create_task(task_id, req.dict())
        
        # 启动后台任务
        asyncio.create_task(_process_video_search_task(task_id, req))
        
        logger.info(f"[TikHub] 创建异步搜索任务: task_id={task_id}, keyword={req.keyword}")
        
        return {
            "code": 20000,
            "status": "success",
            "task_id": task_id,
            "message": "任务已创建，正在后台处理"
        }
    
    except Exception as e:
        logger.error(f"创建异步搜索任务失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"创建任务失败: {str(e)}")


@router.get(
    "/search/videos/status/{task_id}",
    summary="查询视频搜索任务状态",
    description="根据任务ID查询搜索任务的执行状态和结果"
)
async def get_search_status(task_id: str):
    """查询任务状态"""
    task_info = await _get_task_status(task_id)
    
    if not task_info:
        raise HTTPException(status_code=404, detail="任务不存在或已过期")
    
    # 构建统一响应格式
    response = {
        "code": 20000,
        "task_id": task_id,
        "status": task_info["status"],
        "result": task_info.get("result")
    }
    
    # 如果任务失败，添加详细错误信息
    if task_info["status"] == "failed":
        error_msg = task_info.get("error", "未知错误")
        response["error"] = error_msg
        response["message"] = f"任务执行失败: {error_msg}"
    elif task_info["status"] == "completed":
        response["message"] = "任务执行成功"
    elif task_info["status"] == "processing":
        progress = task_info.get("result", {})
        response["progress"] = progress
        response["message"] = "任务处理中"
    else:
        response["message"] = "未知状态"
    
    return response


@router.post(
    "/search/videos/sync",
    response_model=VideoSearchResponse,
    summary="抖音视频搜索（同步模式）",
    description=(
        "根据关键词搜索抖音视频，支持最低播放量、最低点赞数过滤，结果按点赞量降序排列。\n\n"
        "内部自动翻页，直到收集到足够数量的合格视频或达到最大翻页数为止。\n\n"
        "注意：此接口为同步模式，会等待所有处理完成后才返回结果，适合少量数据的快速查询。"
    ),
)
async def search_videos_sync(req: VideoSearchRequest):
    """
    同步视频搜索接口（保持原有功能）
    直接返回搜索结果，适合快速查询场景
    """
    if not TIKHUB_API_TOKEN:
        raise HTTPException(
            status_code=500,
            detail="TikHub API Token 未配置，请在 config/config.py 中设置 TIKHUB_API_TOKEN",
        )

    collected: list[VideoItem] = []
    cursor = 0
    search_id = ""
    backtrace = ""
    stats = {"pages_searched": 0, "total_fetched": 0, "basic_filtered": 0, "ai_filtered": 0}

    async with httpx.AsyncClient() as client:
        for page in range(1, req.max_pages + 1):
            try:
                raw_resp = await _fetch_video_search_page(
                    client=client,
                    keyword=req.keyword,
                    cursor=cursor,
                    search_id=search_id,
                    backtrace=backtrace,
                    publish_time=req.publish_time,
                    filter_duration=req.filter_duration,
                )
            except httpx.HTTPStatusError as e:
                logger.error("[TikHub] HTTP 错误: %s", e)
                raise HTTPException(
                    status_code=502,
                    detail=f"TikHub API 请求失败: HTTP {e.response.status_code}",
                )
            except httpx.RequestError as e:
                logger.error("[TikHub] 网络请求异常: %s", e)
                raise HTTPException(status_code=502, detail=f"TikHub API 网络异常: {e}")

            # ---- 解析分页状态 ----
            data_list = raw_resp.get("data", {})
            # Video Search V1 的顶层结构：data -> { data: [...], cursor, has_more, ... }
            if isinstance(data_list, dict):
                inner = data_list
            else:
                # 兼容可能的其他结构
                inner = {}

            video_list = inner.get("data") or []
            next_cursor = _safe_int(inner.get("cursor"), default=cursor)
            has_more = _safe_int(inner.get("has_more"), default=0)
            next_search_id = _safe_str((inner.get('extra') or {}).get('logid'), "")
            next_backtrace = _safe_str(inner.get("backtrace") or raw_resp.get("backtrace"), "")

            stats["pages_searched"] += 1
            stats["total_fetched"] += len(video_list)

            logger.info(
                "[TikHub] 第%d页：原始视频数=%d has_more=%d next_cursor=%d",
                page, len(video_list), has_more, next_cursor,
            )

            # ---- 解析 + 基础条件过滤 ----
            page_filtered = []
            for raw_item in video_list:
                item = _parse_video_item(raw_item)
                if item is None:
                    continue

                # 播放量或点赞数至少有一个达标即可（处理 play_count=0 的情况）
                play_ok = (req.min_play_count == 0 or item.statistics.play_count >= req.min_play_count)
                digg_ok = (req.min_digg_count == 0 or item.statistics.digg_count >= req.min_digg_count)

                # 如果设置了播放量阈值，但播放量为0，则检查点赞数是否足够高来补偿
                if req.min_play_count > 0 and item.statistics.play_count == 0:
                    # 播放量为0时，只要点赞数达标就保留（因为可能是接口未返回播放量）
                    if not digg_ok:
                        continue
                elif not (play_ok or digg_ok):
                    # 正常情况下，播放量和点赞数至少要有一个达标
                    continue

                page_filtered.append(item)

            stats["basic_filtered"] += len(page_filtered)

            # ---- AI 过滤（根据分析类型）----
            ai_count = len(page_filtered)
            if req.ai_analysis_type != "none" and page_filtered:
                try:
                    if req.ai_analysis_type == "simple":
                        ai_result = await _ai_filter_videos_simple(page_filtered, req.keyword, req.ai_filter_threshold)
                    else:  # complex
                        ai_result = await _ai_filter_videos(page_filtered, req.keyword, req.ai_filter_threshold)
                    ai_count = len(ai_result)
                except Exception as e:
                    logger.warning("[AI过滤] 首次调用失败: %s, 尝试使用备选模型重试...", str(e))
                    try:
                        if req.ai_analysis_type == "simple":
                            ai_result = await _ai_filter_videos_simple(page_filtered, req.keyword, req.ai_filter_threshold)
                        else:  # complex
                            ai_result = await _ai_filter_videos(page_filtered, req.keyword, req.ai_filter_threshold, model="gemini-2.5-flash")
                        ai_count = len(ai_result)
                    except Exception as e2:
                        logger.error("[AI过滤] 备选模型也失败: %s, 降级返回原始列表", str(e2))
                        ai_result = page_filtered
                        ai_count = len(page_filtered)
                stats["ai_filtered"] += ai_count
                collected.extend(ai_result)
            else:
                collected.extend(page_filtered)

            logger.info(
                "第 %d 页: 获取 %d 条, 基础过滤后 %d 条, AI过滤后 %d 条, 累计合格 %d 条",
                page, len(video_list), len(page_filtered), ai_count, len(collected)
            )

            # ---- 达标检查 — 达到目标数量立即停止 ----
            if len(collected) >= req.result_count:
                break

            # ---- 检查是否还有更多页 ----
            if not has_more or not video_list:
                logger.info("[TikHub] 没有更多数据，停止翻页（已翻 %d 页）", page)
                break

            # 更新翻页参数
            cursor = next_cursor
            search_id = next_search_id
            backtrace = next_backtrace
            await asyncio.sleep(0.5)

    # 按点赞量降序排列（API 已按点赞排序，此处再做一次确保本地也有序）
    collected.sort(key=lambda x: x.statistics.digg_count, reverse=True)
    result = collected[: req.result_count]

    # 将 AI 评估结果映射到 VideoItem 对应字段
    for video in result:
        if hasattr(video, '_ai_score'):
            video.ai_score = video._ai_score
        if hasattr(video, '_ai_category'):
            video.ai_category = video._ai_category
        if hasattr(video, '_ai_reason'):
            video.ai_reason = video._ai_reason
        if hasattr(video, '_ai_cover_description'):
            video.ai_cover_description = video._ai_cover_description

    logger.info(
        "搜索完成: 共搜索 %d 页, 获取 %d 条, 最终返回 %d 条",
        stats["pages_searched"], stats["total_fetched"], len(result)
    )

    logger.info(
        "[TikHub] 搜索完成: keyword=%s 翻页=%d 合格视频=%d 返回=%d stats=%s",
        req.keyword, stats["pages_searched"], len(collected), len(result), stats,
    )

    return VideoSearchResponse(
        total=len(result),
        keyword=req.keyword,
        min_play_count=req.min_play_count,
        min_digg_count=req.min_digg_count,
        items=result,
        search_stats=stats,
    )
