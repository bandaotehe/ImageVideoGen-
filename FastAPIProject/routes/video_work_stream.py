import base64
import hashlib
import json
import logging
import os
import random
import re
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Union

import requests
from openai import OpenAI, AuthenticationError, PermissionDeniedError, RateLimitError, APITimeoutError, APIError

from config.config import LINGYAAI_API_KEYS, LINGYAAI_BASE_URL, project_root, get_file_url, get_file_path

logger = logging.getLogger(__name__)

# ==========================================
# Video Understanding Model Fallbacks
# ==========================================
VIDEO_UNDERSTANDING_MODEL_FALLBACKS = [
    "gemini-3.1-pro-preview",
    "gemini-3-pro-preview",
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-1.5-pro",
]

# ==========================================
# Video Generation Model Fallbacks
# ==========================================
VIDEO_GEN_MODEL_FALLBACKS = [
    "kling-v3-omni-video-generation",
    "wan2.7-videoedit",
]


def parse_model_output_to_json(text_output: str) -> Union[Dict, List, None]:
    """Extract and parse JSON from LLM text output (may contain markdown code blocks)."""
    if not text_output:
        return None
    try:
        return json.loads(text_output)
    except json.JSONDecodeError:
        pass
    try:
        match = re.search(r"```json\s*(.*?)\s*```", text_output, re.DOTALL)
        if match:
            return json.loads(match.group(1))
        match = re.search(r"```\s*(.*?)\s*```", text_output, re.DOTALL)
        if match:
            return json.loads(match.group(1))
        return json.loads(text_output.strip())
    except Exception as e:
        logger.warning(f"Failed to parse JSON from model output: {e}")
        return None


def _call_video_understanding_api(video_url: str, prompt: str, model_index=0, retry_count=0, api_key_index=0) -> str:
    """Analyze video using Gemini API via LingyaAI platform."""

    if model_index >= len(VIDEO_UNDERSTANDING_MODEL_FALLBACKS):
        raise Exception("所有视频理解模型均已尝试失败,请稍后重试")

    current_model = VIDEO_UNDERSTANDING_MODEL_FALLBACKS[model_index]

    if api_key_index >= len(LINGYAAI_API_KEYS):
        return _call_video_understanding_api(video_url, prompt, model_index + 1, 0, 0)

    current_api_key = LINGYAAI_API_KEYS[api_key_index]

    try:
        from config.config import parse_url_to_local_path
        local_path = parse_url_to_local_path(video_url)
        if local_path and Path(local_path).exists():
            logger.info(f"Reading video from local path: {local_path}")
            with open(local_path, "rb") as f:
                video_bytes = f.read()
        else:
            logger.info(f"Downloading video: {video_url[:80]}...")
            resp = requests.get(video_url, timeout=120)
            resp.raise_for_status()
            video_bytes = resp.content
        logger.info(f"Video loaded: {len(video_bytes)} bytes ({len(video_bytes)/(1024*1024):.1f}MB)")
    except Exception as e:
        logger.error(f"Failed to load video: {e}")
        raise

    try:
        video_b64 = base64.b64encode(video_bytes).decode("utf-8")
        payload = {
            "contents": [{
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": "video/mp4", "data": video_b64}},
                ]
            }]
        }

        api_url = f"https://api.lingyaai.cn/v1beta/models/{current_model}:generateContent?key={current_api_key}"
        logger.info(f"Analyzing video with model {current_model}...")
        response = requests.post(api_url, json=payload, timeout=300)
        response.raise_for_status()
        result = response.json()

        candidates = result.get("candidates", [])
        if candidates and len(candidates) > 0:
            parts = candidates[0].get("content", {}).get("parts", [])
            if parts and len(parts) > 0:
                text = parts[0].get("text", "")
                logger.info(f"Video analysis succeeded with {current_model}")
                return text

        logger.warning(f"Model {current_model} returned empty response")
        return ""
    except Exception as e:
        error_str = str(e).lower()
        if any(kw in error_str for kw in ["401", "403", "unauthorized", "invalid key", "incorrect api key", "authentication", "api key has been disabled"]):
            if api_key_index + 1 < len(LINGYAAI_API_KEYS):
                logger.warning(f"API Key {api_key_index} auth failed, trying next key...")
                return _call_video_understanding_api(video_url, prompt, model_index, 0, api_key_index + 1)
            else:
                logger.error("All API keys failed, trying next model...")
                return _call_video_understanding_api(video_url, prompt, model_index + 1, 0, 0)
        elif any(kw in error_str for kw in ["429", "rate limit", "quota", "timeout"]):
            max_retries = 3
            if retry_count < max_retries:
                delay = min(2.0 * (2 ** retry_count), 60.0)
                jitter = random.uniform(0, delay * 0.1)
                logger.warning(f"Retryable error, waiting {delay + jitter:.1f}s (retry {retry_count + 1}/{max_retries})...")
                time.sleep(delay + jitter)
                return _call_video_understanding_api(video_url, prompt, model_index, retry_count + 1, api_key_index)
            else:
                logger.warning(f"Retries exhausted, trying next model...")
                return _call_video_understanding_api(video_url, prompt, model_index + 1, 0, 0)
        else:
            logger.error(f"Model {current_model} encountered fatal error: {e}")
            raise


def call_video_gen_api(prompt: str, aspect_ratio: str = "16:9", reference_image: str = "",
                       shot_duration: int = 5, audio: bool = False,
                       model_index=0, retry_count=0, api_key_index=0) -> Optional[str]:
    """Generate a single video clip using Kling API via LingyaAI.

    Uses the native Kling /v1/videos endpoint with first_frame media support
    for seamless visual continuity between shots.

    Args:
        prompt: English video generation prompt
        aspect_ratio: video aspect ratio (16:9, 9:16, 1:1, 4:3)
        reference_image: URL of last frame from previous shot for continuity
        shot_duration: video duration in seconds (5 or 10, Kling constraint)
    """

    if model_index >= len(VIDEO_GEN_MODEL_FALLBACKS):
        logger.error("所有视频生成模型均已尝试失败")
        return None

    current_model = VIDEO_GEN_MODEL_FALLBACKS[model_index]

    if api_key_index >= len(LINGYAAI_API_KEYS):
        return call_video_gen_api(prompt, aspect_ratio, reference_image, shot_duration, audio,
                                  model_index + 1, 0, 0)

    current_api_key = LINGYAAI_API_KEYS[api_key_index]

    # Build Kling-format request body
    body = {
        "model": current_model,
        "input": {
            "prompt": prompt,
        },
        "parameters": {
            "mode": "std",
            "duration": shot_duration,
            "audio": audio,
            "watermark": False,
        },
    }
    if reference_image:
        body["input"]["media"] = [{"type": "first_frame", "url": reference_image}]

    ratio_map = {"16:9": "16:9", "9:16": "9:16", "1:1": "1:1", "4:3": "4:3"}
    body["parameters"]["aspect_ratio"] = ratio_map.get(aspect_ratio, "16:9")

    try:
        logger.info(f"Submitting Kling video task: model={current_model}, duration={shot_duration}s, "
                     f"has_ref_image={bool(reference_image)}, prompt_len={len(prompt)}")
        if reference_image:
            print(f"[可灵API] first_frame参考图: {reference_image}")

        # Step 1: Submit video generation task
        submit_url = "https://api.lingyaai.cn/v1/videos"
        headers = {
            "Authorization": f"Bearer {current_api_key}",
            "Content-Type": "application/json",
        }
        submit_resp = requests.post(submit_url, json=body, headers=headers, timeout=120)
        submit_resp.raise_for_status()
        submit_data = submit_resp.json()

        task_id = submit_data.get("id") or submit_data.get("task_id") or submit_data.get("data", {}).get("task_id")
        if not task_id:
            logger.error(f"Kling submit response missing task_id: {submit_data}")
            return None

        logger.info(f"Kling task submitted: task_id={task_id}")

        # Step 2: Poll for completion
        poll_url = f"https://api.lingyaai.cn/v1/videos/{task_id}"
        max_polls = 40  # 40 * 15s = 10 minutes max
        for poll_count in range(max_polls):
            time.sleep(15)
            try:
                poll_resp = requests.get(poll_url, headers=headers, timeout=60)
                poll_resp.raise_for_status()
                poll_data = poll_resp.json()

                status = poll_data.get("status") or poll_data.get("data", {}).get("status") or ""
                logger.info(f"Kling poll {poll_count + 1}/{max_polls}: task_id={task_id}, status={status}")

                if status in ("completed", "succeed", "success"):
                    video_url = (
                        poll_data.get("video_url")
                        or poll_data.get("output", {}).get("video_url")
                        or poll_data.get("data", {}).get("video_url")
                        or poll_data.get("data", {}).get("output", {}).get("video_url")
                    )
                    if video_url:
                        logger.info(f"Kling video generated: {video_url}")
                        return video_url
                    else:
                        logger.error(f"Kling task completed but no video URL: {poll_data}")
                        return None

                if status in ("failed", "error"):
                    error_msg = poll_data.get("error") or poll_data.get("message") or "未知错误"
                    logger.error(f"Kling task failed: {error_msg}")
                    return None

            except requests.RequestException as e:
                logger.warning(f"Kling poll error: {e}")

        logger.error(f"Kling task {task_id} timed out after {max_polls} polls")
        return None

    except requests.RequestException as e:
        error_str = str(e).lower()
        if any(kw in error_str for kw in ["401", "403", "unauthorized", "authentication"]):
            if api_key_index + 1 < len(LINGYAAI_API_KEYS):
                return call_video_gen_api(prompt, aspect_ratio, reference_image, shot_duration,
                                          model_index, 0, api_key_index + 1)
            else:
                return call_video_gen_api(prompt, aspect_ratio, reference_image, shot_duration,
                                          model_index + 1, 0, 0)
        elif any(kw in error_str for kw in ["429", "rate limit", "quota", "timeout"]):
            if retry_count < 3:
                delay = min(2.0 * (2 ** retry_count), 60.0)
                jitter = random.uniform(0, delay * 0.1)
                logger.warning(f"Retryable error, waiting {delay + jitter:.1f}s...")
                time.sleep(delay + jitter)
                return call_video_gen_api(prompt, aspect_ratio, reference_image, shot_duration,
                                          model_index, retry_count + 1, api_key_index)
            else:
                return call_video_gen_api(prompt, aspect_ratio, reference_image, shot_duration,
                                          model_index + 1, 0, 0)
        else:
            logger.error(f"Kling API fatal error: {e}")
            if api_key_index + 1 < len(LINGYAAI_API_KEYS):
                return call_video_gen_api(prompt, aspect_ratio, reference_image, shot_duration,
                                          model_index, 0, api_key_index + 1)
            else:
                return call_video_gen_api(prompt, aspect_ratio, reference_image, shot_duration,
                                          model_index + 1, 0, 0)
    except Exception as e:
        logger.error(f"Kling API unexpected error: {e}")
        if api_key_index + 1 < len(LINGYAAI_API_KEYS):
            return call_video_gen_api(prompt, aspect_ratio, reference_image, shot_duration,
                                      model_index, 0, api_key_index + 1)
        else:
            return call_video_gen_api(prompt, aspect_ratio, reference_image, shot_duration,
                                      model_index + 1, 0, 0)


def call_llm_api(contents: list, model_index=0, retry_count=0, api_key_index=0) -> str:
    """Call LLM via LingyaAI API. Local copy to avoid circular imports."""
    from routes.chat import MULTIMODAL_MODEL_FALLBACKS

    if model_index >= len(MULTIMODAL_MODEL_FALLBACKS):
        logger.error("All multimodal models exhausted")
        raise Exception("所有模型均不可用,请稍后重试")

    current_model = MULTIMODAL_MODEL_FALLBACKS[model_index]

    if api_key_index >= len(LINGYAAI_API_KEYS):
        return call_llm_api(contents, model_index + 1, 0, 0)

    current_api_key = LINGYAAI_API_KEYS[api_key_index]

    messages = []
    text_parts = []
    image_parts = []

    for item in contents:
        if isinstance(item, str):
            if item.startswith(("http://", "https://")):
                image_parts.append({"type": "image_url", "image_url": {"url": item}})
            elif item.startswith("data:"):
                image_parts.append({"type": "image_url", "image_url": {"url": item}})
            else:
                text_parts.append(item)
        else:
            text_parts.append(str(item))

    if len(text_parts) > 1:
        messages.append({"role": "system", "content": text_parts[0]})
        user_text = "\n\n".join(text_parts[1:])
    elif text_parts:
        user_text = text_parts[0]
    else:
        user_text = ""

    user_content = []
    if user_text:
        user_content.append({"type": "text", "text": user_text})
    user_content.extend(image_parts)
    if user_content:
        messages.append({"role": "user", "content": user_content})

    try:
        logger.info(f"Calling LLM with model {current_model} (Key index:{api_key_index})...")
        client = OpenAI(api_key=current_api_key, base_url=LINGYAAI_BASE_URL)
        response = client.chat.completions.create(
            model=current_model, messages=messages, temperature=0.7, timeout=300
        )
        content = response.choices[0].message.content
        logger.info(f"LLM call succeeded with {current_model}")
        return content if content else ""
    except (AuthenticationError, PermissionDeniedError):
        if api_key_index + 1 < len(LINGYAAI_API_KEYS):
            return call_llm_api(contents, model_index, 0, api_key_index + 1)
        else:
            return call_llm_api(contents, model_index + 1, 0, 0)
    except (RateLimitError, APITimeoutError):
        max_retries = 3
        if retry_count < max_retries:
            delay = min(2.0 * (2 ** retry_count), 60.0)
            jitter = random.uniform(0, delay * 0.1)
            time.sleep(delay + jitter)
            return call_llm_api(contents, model_index, retry_count + 1, api_key_index)
        else:
            return call_llm_api(contents, model_index + 1, 0, 0)
    except APIError:
        if api_key_index + 1 < len(LINGYAAI_API_KEYS):
            return call_llm_api(contents, model_index, 0, api_key_index + 1)
        else:
            return call_llm_api(contents, model_index + 1, 0, 0)
    except Exception as e:
        logger.error(f"LLM call fatal error: {e}")
        raise


def call_llm_api_fast(contents: list) -> str:
    """Call LLM with fast model only (for translation and simple tasks)."""
    current_api_key = LINGYAAI_API_KEYS[0]
    messages = []
    text_parts = [c for c in contents if isinstance(c, str)]

    if len(text_parts) > 1:
        messages.append({"role": "system", "content": text_parts[0]})
        user_text = "\n\n".join(text_parts[1:])
    elif text_parts:
        user_text = text_parts[0]
    else:
        user_text = ""

    if user_text:
        messages.append({"role": "user", "content": user_text})

    client = OpenAI(api_key=current_api_key, base_url=LINGYAAI_BASE_URL)
    response = client.chat.completions.create(
        model="gemini-2.5-flash", messages=messages, temperature=0.3, max_tokens=8192, timeout=120
    )
    return response.choices[0].message.content or ""


def translate_text_sync(text: str, target: str = "en") -> str:
    """Synchronous translation using fast model."""
    lang = "Chinese" if target == "zh" else ("English" if target == "en" else target)
    contents = [
        f"Translate the following video script to {lang}. Preserve all formatting, line breaks, and structure. "
        "Output ONLY the translated text, no explanations.",
        text,
    ]
    return call_llm_api_fast(contents)


# ==========================================
# Pipeline Stage Worker Functions
# ==========================================

def process_analyze_task(task_id: str, db, db_lock, save_fn,
                         video_url: str, duration: int, aspect_ratio: str, max_segment_duration: int):
    """Stage 1: Analyze reference video features."""
    try:
        prompt = f"""Analyze this video and output valid JSON only (no markdown): {{ "style": "visual style description", "color_palette": "dominant colors and tone", "pacing": "fast/medium/slow", "camera_language": "camera movement and framing style", "scene_count": number of distinct scenes, "key_elements": ["notable visual elements"], "composition": "framing and layout approach", "lighting": "lighting setup description", "mood": "overall atmosphere" }} Context: target duration={duration}s, aspect_ratio={aspect_ratio}, max segment={max_segment_duration}s"""
        result_text = _call_video_understanding_api(video_url, prompt)
        parsed = parse_model_output_to_json(result_text)

        with db_lock:
            db[task_id] = {
                "status": "completed",
                "result": parsed if parsed else {"analysis": result_text},
                "_finished_at": time.time(),
            }
            save_fn()
    except Exception as e:
        logger.error(f"Analyze task {task_id} failed: {e}")
        with db_lock:
            db[task_id] = {"status": "failed", "error": str(e), "_finished_at": time.time()}
            save_fn()


def process_script_task(task_id: str, db, db_lock, save_fn,
                        video_url: str, script: str, duration: int,
                        aspect_ratio: str, max_segment_duration: int):
    """Stage 2: Generate script that matches reference video style with user's content."""
    try:
        style_context = ""
        if video_url:
            try:
                analysis_prompt = """Analyze this video's VISUAL elements only (ignore audio/narration/subtitles). Output valid JSON only (no markdown):
                {
                "style": "visual style description",
                "color_palette": "dominant colors and tone",
                "pacing": "fast/medium/slow",
                "camera_language": "camera movement and framing style",
                "composition": "shot composition approach",
                "mood": "overall visual atmosphere",
                "lighting": "lighting style",
                "key_elements": ["recurring visual elements"]
                }"""
                result_text = _call_video_understanding_api(video_url, analysis_prompt)
                parsed = parse_model_output_to_json(result_text)
                if parsed:
                    style_context = f"Reference video style reference:\n{json.dumps(parsed, ensure_ascii=False, indent=2)}"
                else:
                    style_context = f"Reference video style description:\n{result_text}"
            except Exception as e:
                logger.warning(f"Video analysis for script generation failed, proceeding without: {e}")

        user_input = script.strip() if script.strip() else "Generate a complete video script"

        contents = [
            "You are a professional video script writer. Generate a PURE VISUAL script that COPIES the visual style, "
            "camera language, color palette, pacing, and mood of the reference video, but uses the user's "
            "topic/content as the subject matter. IMPORTANT: This is a silent video with NO audio, NO narration, "
            "NO subtitles, NO voiceover. Describe ONLY visual elements — scenes, camera movements, colors, "
            "compositions, transitions. Output valid JSON only (no markdown):\n"
            '{"script": "full visual-only script text describing scenes, imagery, camera work, and transitions"}',
        ]
        if style_context:
            contents.append(style_context)
        contents.append(f"User content/topic: {user_input}")
        contents.append(f"Target: duration={duration}s, aspect_ratio={aspect_ratio}, max_segment={max_segment_duration}s")

        result_text = call_llm_api(contents)
        parsed = parse_model_output_to_json(result_text)
        script_data = parsed.get("script", result_text) if parsed else result_text

        with db_lock:
            db[task_id] = {
                "status": "completed",
                "result": {"script": script_data},
                "_finished_at": time.time(),
            }
            save_fn()
    except Exception as e:
        logger.error(f"Script task {task_id} failed: {e}")
        with db_lock:
            db[task_id] = {"status": "failed", "error": str(e), "_finished_at": time.time()}
            save_fn()


def process_preview_frame_task(task_id: str, db, db_lock, save_fn,
                               prompt: str, duration: int, aspect_ratio: str):
    """Stage 4: Generate first frame preview image from the first shot's optimized prompt."""
    try:
        from routes.chat import call_img_gen_api

        ratio_map = {"16:9": "16:9", "9:16": "9:16", "1:1": "1:1", "4:3": "4:3"}
        img_ratio = ratio_map.get(aspect_ratio, "16:9")

        shot_prompt = prompt if prompt else "A visually stunning opening scene"
        logger.info(f"Preview frame task {task_id}: generating image from shot prompt, ratio={img_ratio}, prompt_len={len(shot_prompt)}")

        # Optimize the shot's video prompt into a dedicated image generation prompt
        contents = [
            "You are an image generation prompt optimizer. Take the video shot description below "
            "and convert it into a single, detailed, high-quality image generation prompt (for a still frame). "
            "Focus on: composition, lighting, color, subject, camera angle, atmosphere. "
            "Output ONLY the optimized prompt text, no explanations, no JSON.",
            f"Shot description: {shot_prompt}",
        ]
        optimized = call_llm_api(contents)
        if not optimized:
            optimized = shot_prompt
        logger.info(f"Preview frame task {task_id}: optimized prompt: {optimized[:150]}...")

        image_url = call_img_gen_api([optimized], ratio=img_ratio)

        if not image_url:
            raise Exception("生图模型均返回空结果,所有模型可能均已尝试失败")

        logger.info(f"Preview frame task {task_id}: image generated successfully: {image_url}")
        print(f"\n{'='*60}\n[首帧图片] 生成成功\n  原始shot prompt: {shot_prompt[:100]}\n  优化后生图prompt: {optimized[:100]}\n  URL: {image_url}\n{'='*60}\n")

        with db_lock:
            db[task_id] = {
                "status": "completed",
                "result": {"preview_image_url": image_url},
                "_finished_at": time.time(),
            }
            save_fn()
    except Exception as e:
        logger.error(f"Preview frame task {task_id} failed: {type(e).__name__}: {e}", exc_info=True)
        with db_lock:
            db[task_id] = {"status": "failed", "error": str(e), "_finished_at": time.time()}
            save_fn()


def process_split_shots_task(task_id: str, db, db_lock, save_fn,
                             script: str, duration: int, max_segment_duration: int):
    """Stage 4: Split script into shot segments with prompts."""
    try:
        contents = [
            "You are a video shot planner. Divide the provided visual script into discrete shots. "
            "Each shot is purely visual — NO audio, NO subtitles, NO voiceover. "
            "The prompt field should be a detailed English image/video generation prompt describing ONLY the visual scene. "
            "Output valid JSON array only (no markdown):\n"
            '[{"shot_index": 1, "prompt": "detailed English visual prompt for image/video generation", "duration": 3.0, "description": "what the viewer SEES in this shot"}]',
            f"Script:\n{script}",
            f"Total duration: {duration}s. STRICT: each shot duration MUST be exactly {max_segment_duration}s. "
            f"You MUST output exactly {max(1, duration // max_segment_duration)} shots, no more, no less. "
            f"Total of all shot durations must equal {duration}s.",
        ]

        result_text = call_llm_api(contents)
        shots = parse_model_output_to_json(result_text)

        if not isinstance(shots, list):
            shots = [{"shot_index": 1, "prompt": script, "duration": duration, "description": "Full video"}]

        with db_lock:
            db[task_id] = {
                "status": "completed",
                "result": {"shots": shots},
                "_finished_at": time.time(),
            }
            save_fn()
    except Exception as e:
        logger.error(f"Split shots task {task_id} failed: {e}")
        with db_lock:
            db[task_id] = {"status": "failed", "error": str(e), "_finished_at": time.time()}
            save_fn()


# ==========================================
# Stage 5: Render Video (with checkpoint/resume)
# ==========================================

def process_render_task(task_id: str, db, db_lock, save_fn,
                        shots: List[dict], duration: int, aspect_ratio: str,
                        first_frame_url: str = "", audio: bool = False,
                        stitch_mode: str = "crossfade", fade_duration: float = 0.5):
    """Stage 5: Generate per-shot clips and stitch into a seamless long video.

    Checkpoint/Resume:
    - Work dir is keyed by shots content hash — retries with same shots reuse existing clips
    - After each shot, progress is saved in TASK_DB so crash recovery can skip completed shots
    - If ffmpeg is unavailable, returns individual clips instead of stitching
    """

    # Deterministic work dir — same shots produce same hash, enabling resume across retries
    shots_hash = hashlib.md5(json.dumps(shots, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
    work_dir = os.path.join(str(project_root), "temp", "video_render", shots_hash)
    os.makedirs(work_dir, exist_ok=True)

    ffmpeg_available = shutil.which("ffmpeg") is not None
    if not ffmpeg_available:
        logger.warning("ffmpeg not found — will skip stitching, returning individual clips")

    try:
        if not shots:
            raise Exception("没有分镜数据可供渲染")

        style_keywords = " ".join([
            s.get("description", "") for s in shots[:3] if s.get("description")
        ])[:200]
        logger.info(f"Render task {task_id}: {len(shots)} shots, ffmpeg={ffmpeg_available}, "
                     f"first_frame={bool(first_frame_url)}, work_dir={shots_hash}")
        print(f"\n{'='*60}\n[渲染任务] 开始\n  总镜头数: {len(shots)}\n  ffmpeg: {ffmpeg_available}\n  首帧参考图: {first_frame_url if first_frame_url else '(无)'}\n  工作目录: {work_dir}\n{'='*60}\n")

        clip_paths = []
        clip_infos = []  # [{shot_index, prompt, duration, description, clip_url}]
        last_frame_url = first_frame_url or ""

        for i, shot in enumerate(shots):
            shot_duration = shot.get("duration", 3.0)
            clip_filename = f"shot_{i+1:02d}.mp4"
            local_path = os.path.join(work_dir, clip_filename)
            frame_filename = f"lastframe_{i+1:02d}.png"
            frame_path = os.path.join(work_dir, frame_filename)

            # --- CHECKPOINT: reuse existing clip if already generated ---
            if os.path.exists(local_path) and os.path.getsize(local_path) > 0:
                logger.info(f"Shot {i+1}/{len(shots)}: reusing existing clip {clip_filename}")
                clip_paths.append(local_path)
                clip_infos.append({
                    "shot_index": i + 1,
                    "prompt": shot.get("prompt", ""),
                    "duration": shot_duration,
                    "description": shot.get("description", ""),
                    "clip_url": get_file_url(f"temp/video_render/{shots_hash}/{clip_filename}"),
                    "is_reused": True,
                })
                # Try to recover last frame for next shot continuity
                if i < len(shots) - 1:
                    if os.path.exists(frame_path) and os.path.getsize(frame_path) > 0:
                        last_frame_url = _image_to_served_url(frame_path)
                        print(f"[分镜 {i+1}/{len(shots)}] 复用已有尾帧: {last_frame_url}")
                    elif ffmpeg_available:
                        try:
                            frame_path = _extract_last_frame(local_path, shot_duration, work_dir, frame_filename)
                            last_frame_url = _image_to_served_url(frame_path)
                        except Exception:
                            pass
                _save_render_progress(task_id, i + 1, clip_paths, db, db_lock, save_fn)
                continue

            # --- GENERATE: this shot needs to be created ---
            shot_prompt = shot.get("prompt", "")
            parts = [shot_prompt]
            if i > 0:
                parts.insert(0, (
                    "CONTINUITY: This shot must visually continue from the previous scene. "
                    "Match the exact same lighting, color tone, art style, and atmosphere. "
                    "The camera movement should flow naturally from the previous cut. "
                ))
            if style_keywords:
                parts.append(f"Visual style: {style_keywords}")
            prompt = ". ".join(p.strip() for p in parts if p.strip())

            logger.info(f"Shot {i+1}/{len(shots)}: duration={shot_duration}s, "
                         f"prompt_len={len(prompt)}, has_ref={bool(last_frame_url)}")
            print(f"\n[分镜 {i+1}/{len(shots)}] 开始生成\n  时长: {shot_duration}s → Kling: {5 if shot_duration <= 5 else 10}s\n  首帧参考图: {last_frame_url if last_frame_url else '(无)'}\n  专属prompt: {shot_prompt[:120]}\n  完整长度: {len(prompt)}")

            kling_duration = shot_duration
            clip_url = call_video_gen_api(
                prompt=prompt, aspect_ratio=aspect_ratio,
                reference_image=last_frame_url or "",
                shot_duration=kling_duration,
                audio=audio,
            )

            if not clip_url:
                raise Exception(f"分镜 {i+1} 视频生成失败: 所有模型均返回空结果")

            print(f"[分镜 {i+1}/{len(shots)}] 可灵生成完成\n  视频URL: {clip_url}")
            local_path = _download_video(clip_url, work_dir, clip_filename)
            print(f"[分镜 {i+1}/{len(shots)}] 下载完成\n  本地路径: {local_path}")
            clip_paths.append(local_path)
            clip_infos.append({
                "shot_index": i + 1,
                "prompt": shot.get("prompt", ""),
                "duration": shot_duration,
                "description": shot.get("description", ""),
                "clip_url": get_file_url(f"temp/video_render/{shots_hash}/{clip_filename}"),
            })

            # Extract last frame for next shot
            if i < len(shots) - 1 and ffmpeg_available:
                try:
                    frame_path = _extract_last_frame(local_path, shot_duration, work_dir, frame_filename)
                    last_frame_url = _image_to_served_url(frame_path)
                    logger.info(f"Shot {i+1} last frame: {last_frame_url}")
                    print(f"[分镜 {i+1}/{len(shots)}] 提取尾帧\n  ffmpeg输入: {local_path}\n  尾帧本地: {frame_path}\n  尾帧URL: {last_frame_url}")
                except Exception as e:
                    logger.warning(f"Failed to extract last frame for shot {i+1}: {e}, continuing without")
                except Exception as e:
                    logger.warning(f"Failed to extract last frame for shot {i+1}: {e}, continuing without")

            # Save checkpoint after each successful shot
            _save_render_progress(task_id, i + 1, clip_paths, db, db_lock, save_fn)

        # --- STITCH or return individual clips ---
        if ffmpeg_available and len(clip_paths) > 1:
            logger.info(f"Stitching {len(clip_paths)} clips with mode={stitch_mode}, fade={fade_duration}s...")
            final_local_path = _stitch_videos(clip_paths, work_dir, stitch_mode, fade_duration)
        elif ffmpeg_available:
            final_local_path = clip_paths[0]
        else:
            # No ffmpeg: return first clip URL, but include all clips in result
            logger.warning("ffmpeg unavailable — returning individual clips without stitching")
            clip_urls = _clip_paths_to_urls(clip_paths, shots_hash)
            with db_lock:
                db[task_id] = {
                    "status": "completed",
                    "result": {"video_url": clip_urls[0] if clip_urls else "",
                                "clips": clip_infos, "stitched": False},
                    "_finished_at": time.time(),
                }
                save_fn()
            return

        # Serve final video
        served_dir = os.path.join(str(project_root), "temp", "generated_image")
        os.makedirs(served_dir, exist_ok=True)
        final_served_name = f"video_{uuid.uuid4().hex}.mp4"
        final_served_path = os.path.join(served_dir, final_served_name)
        with open(final_local_path, "rb") as src, open(final_served_path, "wb") as dst:
            dst.write(src.read())

        final_url = get_file_url(f"temp/generated_image/{final_served_name}")
        logger.info(f"Final video URL: {final_url}")
        print(f"\n{'='*60}\n[渲染完成]\n  拼接后完整视频: {final_url}\n  分镜片段数: {len(clip_infos)}")
        for ci in clip_infos:
            print(f"    分镜 {ci['shot_index']}: {ci['clip_url']}")
        print(f"{'='*60}\n")

        with db_lock:
            db[task_id] = {
                "status": "completed",
                "result": {"video_url": final_url, "clips": clip_infos},
                "_finished_at": time.time(),
            }
            save_fn()
    except Exception as e:
        logger.error(f"Render task {task_id} failed: {e}", exc_info=True)
        with db_lock:
            db[task_id] = {
                "status": "failed",
                "error": str(e),
                "_finished_at": time.time(),
                "_checkpoint": {"completed_shots": len(clip_paths), "work_dir_hash": shots_hash},
            }
            save_fn()


def _save_render_progress(task_id: str, completed_shots: int, clip_paths: List[str],
                          db, db_lock, save_fn):
    """Save intermediate render progress to TASK_DB for crash recovery."""
    try:
        with db_lock:
            if task_id in db:
                db[task_id]["_checkpoint"] = {
                    "completed_shots": completed_shots,
                    "clip_count": len(clip_paths),
                }
                save_fn()
    except Exception:
        pass


def regenerate_single_shot(task_id: str, db, db_lock, save_fn,
                           shots_hash: str, shot_index: int, prompt: str,
                           shot_duration: float, aspect_ratio: str,
                           reference_image: str = ""):
    """Regenerate a single shot's video clip, overwriting the existing one.

    Called when user is unhappy with a specific clip and wants to redo it.
    The new clip replaces the old one at the same path, maintaining the
    stitching chain.
    """
    work_dir = os.path.join(str(project_root), "temp", "video_render", shots_hash)
    os.makedirs(work_dir, exist_ok=True)

    clip_filename = f"shot_{shot_index:02d}.mp4"
    local_path = os.path.join(work_dir, clip_filename)

    try:
        logger.info(f"Regenerating shot {shot_index}: duration={shot_duration}s, "
                     f"has_ref={bool(reference_image)}")

        kling_duration = 5 if shot_duration <= 5 else 10
        clip_url = call_video_gen_api(
            prompt=prompt, aspect_ratio=aspect_ratio,
            reference_image=reference_image or "",
            shot_duration=kling_duration,
            audio=audio,
        )

        if not clip_url:
            raise Exception(f"分镜 {shot_index} 重新生成失败: 所有模型均返回空结果")

        # Overwrite the old clip
        _download_video(clip_url, work_dir, clip_filename)

        new_clip_url = get_file_url(f"temp/video_render/{shots_hash}/{clip_filename}")

        with db_lock:
            db[task_id] = {
                "status": "completed",
                "result": {"clips": [{"shot_index": shot_index, "clip_url": new_clip_url, "prompt": prompt}]},
                "_finished_at": time.time(),
            }
            save_fn()

        logger.info(f"Shot {shot_index} regenerated: {new_clip_url}")
    except Exception as e:
        logger.error(f"Regenerate shot {shot_index} failed: {e}")
        with db_lock:
            db[task_id] = {"status": "failed", "error": str(e), "_finished_at": time.time()}
            save_fn()


def restitch_videos(task_id: str, db, db_lock, save_fn,
                    shots_hash: str, stitch_mode: str, fade_duration: float):
    """Re-stitch existing clips without regenerating — for crash recovery."""
    work_dir = os.path.join(str(project_root), "temp", "video_render", shots_hash)
    if not os.path.exists(work_dir):
        raise Exception(f"工作目录不存在: {work_dir}")

    try:
        # Find all shot_*.mp4 files in work_dir
        clip_files = sorted([f for f in os.listdir(work_dir) if f.startswith("shot_") and f.endswith(".mp4")])
        if len(clip_files) < 2:
            raise Exception(f"找到的分镜片段不足（{len(clip_files)}个），无法拼接")

        clip_paths = [os.path.join(work_dir, f) for f in clip_files]
        logger.info(f"Re-stitching {len(clip_paths)} existing clips: mode={stitch_mode}, fade={fade_duration}")

        final_local = _stitch_videos(clip_paths, work_dir, stitch_mode, fade_duration)

        served_dir = os.path.join(str(project_root), "temp", "generated_image")
        os.makedirs(served_dir, exist_ok=True)
        final_name = f"video_{uuid.uuid4().hex}.mp4"
        final_served = os.path.join(served_dir, final_name)
        with open(final_local, "rb") as src, open(final_served, "wb") as dst:
            dst.write(src.read())

        final_url = get_file_url(f"temp/generated_image/{final_name}")

        # Build clip infos from existing files so frontend can show them after refresh
        clip_infos = []
        for f in clip_files:
            idx = int(f.replace("shot_", "").replace(".mp4", ""))
            clip_infos.append({
                "shot_index": idx,
                "clip_url": get_file_url(f"temp/video_render/{shots_hash}/{f}"),
            })

        with db_lock:
            db[task_id] = {
                "status": "completed",
                "result": {"video_url": final_url, "clips": clip_infos, "stitched": True},
                "_finished_at": time.time(),
            }
            save_fn()
        logger.info(f"Re-stitch completed: {final_url}")
    except Exception as e:
        logger.error(f"Re-stitch failed: {e}")
        with db_lock:
            db[task_id] = {"status": "failed", "error": str(e), "_finished_at": time.time()}
            save_fn()


def generate_script_sync(text: str, duration: int, aspect_ratio: str, max_segment_duration: int) -> str:
    """Synchronous script generation from user text (no task system)."""
    contents = [
        "You are a professional video script outline generator. "
        "Generate a PURE VISUAL video script — NO audio, NO narration, NO subtitles, NO voiceover. "
        "Based on the user's text, describe only what the viewer SEES: opening scene, key visual elements, "
        "camera movements, color schemes, shot compositions, transitions, and closing scene. "
        "Output the full visual-only script as plain text (not JSON).",
        f"Topic: {text}",
        f"Target: duration={duration}s, aspect_ratio={aspect_ratio}, max_segment={max_segment_duration}s",
    ]
    return call_llm_api(contents)


# ==========================================
# Helper: Video download, frame extraction, stitching
# ==========================================

def _download_video(video_url: str, output_dir: str, filename: str) -> str:
    """Download a video from URL to local path. Returns local path."""
    local_path = os.path.join(output_dir, filename)
    resp = requests.get(video_url, timeout=300)
    resp.raise_for_status()
    with open(local_path, "wb") as f:
        f.write(resp.content)
    logger.info(f"Video downloaded: {local_path} ({len(resp.content)} bytes)")
    return local_path


def _extract_last_frame(video_path: str, duration: float, output_dir: str, filename: str) -> str:
    """Extract the last video frame as an image using ffmpeg. Returns local image path."""
    frame_path = os.path.join(output_dir, filename)
    seek_time = max(0, duration - 0.5)
    cmd = [
        "ffmpeg", "-y", "-ss", str(seek_time), "-i", video_path,
        "-vframes", "1", "-q:v", "2", frame_path
    ]
    print(f"[ffmpeg-尾帧] {' '.join(cmd)}")
    subprocess.run(cmd, capture_output=True, check=True)
    logger.info(f"Last frame extracted: {frame_path}")
    print(f"[ffmpeg-尾帧] 输出: {frame_path}")
    return frame_path


def _get_video_duration(video_path: str) -> Optional[float]:
    """Get video duration in seconds using ffprobe."""
    try:
        cmd = [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", video_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return float(result.stdout.strip())
    except Exception:
        return None


def _image_to_served_url(local_path: str) -> str:
    """Copy image to a served directory and return accessible URL."""
    served_dir = os.path.join(str(project_root), "temp", "generated_image")
    os.makedirs(served_dir, exist_ok=True)
    served_name = f"lastframe_{uuid.uuid4().hex}.png"
    served_path = os.path.join(served_dir, served_name)
    with open(local_path, "rb") as src, open(served_path, "wb") as dst:
        dst.write(src.read())
    url_str = f"temp/generated_image/{served_name}"
    return get_file_url(url_str)


def _clip_paths_to_urls(clip_paths: List[str], shots_hash: str) -> List[str]:
    """Convert local clip paths to accessible URLs."""
    urls = []
    for p in clip_paths:
        rel = f"temp/video_render/{shots_hash}/{os.path.basename(p)}"
        urls.append(get_file_url(rel))
    return urls


def _stitch_videos(clip_paths: List[str], output_dir: str,
                   stitch_mode: str = "crossfade", fade_duration: float = 0.5) -> str:
    """Stitch multiple video clips. Supports concat (direct) or crossfade mode.
    Returns path to the final stitched video."""
    if len(clip_paths) == 1:
        final_path = os.path.join(output_dir, "final.mp4")
        with open(clip_paths[0], "rb") as src, open(final_path, "wb") as dst:
            dst.write(src.read())
        return final_path

    final_path = os.path.join(output_dir, "final.mp4")

    if stitch_mode == "concat":
        # Direct concatenation — no transitions, full durations preserved
        concat_list = os.path.join(output_dir, "concat_list.txt")
        with open(concat_list, "w") as f:
            for p in clip_paths:
                f.write(f"file '{os.path.abspath(p)}'\n")

        cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list,
               "-c", "copy", final_path]
        print(f"[ffmpeg-拼接] 直接拼接模式")
        for idx, p in enumerate(clip_paths):
            print(f"  [{idx}] {p}")
        print(f"[ffmpeg-拼接] 命令: {' '.join(cmd)}")
        subprocess.run(cmd, capture_output=True, check=True)
        print(f"[ffmpeg-拼接] 输出: {final_path}")
        return final_path

    # Crossfade mode
    input_args = []
    for p in clip_paths:
        input_args.extend(["-i", p])

    clip_durations = []
    for p in clip_paths:
        dur = _get_video_duration(p)
        clip_durations.append(max(dur, 0.5) if dur else 5.0)
    print(f"[ffmpeg-拼接] 交叉淡入淡出模式, fade={fade_duration}s, 各片段时长: {clip_durations}")

    # [v0][v1]xfade=transition=fade:duration=X:offset=d0-X[x1]
    # [x1][v2]xfade=transition=fade:duration=X:offset=d0-X+d1-X[out]
    filter_lines = []
    prev_label = "0:v"
    cumulative = clip_durations[0] - fade_duration
    for i in range(1, len(clip_paths)):
        offset = cumulative
        next_label = f"x{i}" if i < len(clip_paths) - 1 else "out"
        filter_lines.append(
            f"[{prev_label}][{i}:v]xfade=transition=fade:duration={fade_duration}:offset={offset}[{next_label}]"
        )
        prev_label = next_label
        cumulative += clip_durations[i] - fade_duration

    filter_complex = ";".join(filter_lines)

    cmd = ["ffmpeg", "-y"] + input_args + [
        "-filter_complex", filter_complex,
        "-map", "[out]",
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        final_path
    ]
    print(f"[ffmpeg-拼接] 输入: {len(clip_paths)} 个片段")
    for idx, p in enumerate(clip_paths):
        print(f"  [{idx}] {p}")
    print(f"[ffmpeg-拼接] 命令: {' '.join(cmd)}")
    subprocess.run(cmd, capture_output=True, check=True)
    print(f"[ffmpeg-拼接] 输出: {final_path}")
    return final_path
