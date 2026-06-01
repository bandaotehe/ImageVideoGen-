import os
import json
import random
import re
import base64
import types
import uuid
from io import BytesIO
import mimetypes

import time
import requests
from typing import List, Dict, Any, Optional

from dashscope import ImageSynthesis
import logging
from openai import OpenAI, AuthenticationError, PermissionDeniedError, RateLimitError, APITimeoutError, APIError, \
    BadRequestError
from typing import Union, List, Dict, Any

from openai.types.beta.threads import message

from config.ClientManager import get_gemini_client
from config.config import get_file_url, get_file_path, project_root, parse_local_path_to_url
from routes import user

# Google GenAI
from google import genai
from google.genai.types import Part, GenerateContentConfig, Modality, ImageConfig
from PIL import Image

# 注意：不要在这里调用 logging.basicConfig，
# 全局日志配置已在 main.py 中完成
logger = logging.getLogger(__name__)

client = get_gemini_client()


class WorkflowInput:
    def __init__(self,
                 product_imgs: List[str],  # 产品图 URL 或 Base64
                 ref_imgs: List[str],  # 参考图 URL 或 Base64
                 product_name: str,
                 language: str = "中文",
                 product_info: str = "",
                 style: str = "",
                 details_number: int = 1,
                 img_number: int = 1,
                 is_detail: bool = True,
                 type: int = 1,  # 1:生成主图 2:生成详情图 3:抠图
                 target_audience: str = "",
                 number: int = 1,
                 details_imgs: List[str] = None):
        self.product_imgs = product_imgs
        self.ref_imgs = ref_imgs
        self.product_name = product_name
        self.language = language
        self.product_info = product_info
        self.style = style
        self.details_number = details_number
        self.img_number = img_number
        self.is_detail = is_detail
        self.type = type
        self.target_audience = target_audience
        self.number = number
        self.details_imgs = details_imgs or []


# ==========================================
# 3. 节点实现
# ==========================================

def parse_model_output_to_json(text_output: str) -> Union[Dict, List, None]:
    """
    将 LLM 返回的文本（可能包含 Markdown 代码块或废话）清洗并转换为 JSON 对象。
    """
    if not text_output:
        return None

    try:
        # 1. 尝试直接加载（如果模型非常听话直接返回纯 JSON）
        return json.loads(text_output)
    except json.JSONDecodeError:
        pass

    try:
        # 2. 使用正则提取 Markdown 代码块中的内容 (```json ... ```)
        # re.DOTALL 使得 . 可以匹配换行符
        match = re.search(r"```json\s*(.*?)\s*```", text_output, re.DOTALL)
        if match:
            json_str = match.group(1)
            return json.loads(json_str)

        # 3. 如果没有 ```json 标记，尝试提取第一个 ``` 包裹的内容
        match = re.search(r"```\s*(.*?)\s*```", text_output, re.DOTALL)
        if match:
            json_str = match.group(1)
            return json.loads(json_str)

        # 4. 如果都不是，尝试直接清洗首尾空白后解析（最后的尝试）
        clean_text = text_output.strip()
        return json.loads(clean_text)

    except Exception as e:
        print(f"[错误] 解析 JSON 失败: {e}")
        print(f"[原始内容]: {text_output}")
        return None


# ==========================================
# 工具方法 2: 图片转 Base64
# ==========================================
def image_to_base64(image_input: Union[str, List[str]]) -> Union[str, List[str]]:
    """
    将图片路径转换为 Base64 Data URI 字符串。
    支持单张图片（返回字符串）或图片列表（返回字符串列表）。

    修改点：
    1. 增加了 MIME 类型检测 (参考 encode_file)。
    2. 返回值格式变为 "data:{mime_type};base64,{encoded_string}"。
    """

    def _convert_single_image(path: str) -> str:
        # 0. 检查是否已经是 Data URI 格式（base64 编码的图片）
        if path.startswith("data:"):
            return path

        # 1. 检查文件是否存在
        if not os.path.exists(path):
            raise FileNotFoundError(f"图片文件未找到: {path}")

        # 2. 猜测 MIME 类型 (参考 encode_file 逻辑)
        mime_type, _ = mimetypes.guess_type(path)

        # 3. 验证是否为图片
        if not mime_type or not mime_type.startswith("image/"):
            raise ValueError(f"不支持或无法识别的图像格式: {path} (MIME: {mime_type})")

        try:
            # 4. 读取并编码
            with open(path, "rb") as img_file:
                encoded_string = base64.b64encode(img_file.read()).decode('utf-8')

            # 5. 返回 Data URI 格式
            return f"data:{mime_type};base64,{encoded_string}"

        except IOError as e:
            raise IOError(f"读取文件时出错: {path}, 错误: {str(e)}")

    if isinstance(image_input, list):
        return [_convert_single_image(img) for img in image_input]
    else:
        return [_convert_single_image(image_input)]


# 多模态模型备选列表（按优先级排序）
MULTIMODAL_MODEL_FALLBACKS = [
    "gemini-3.1-pro-preview-thinking",
    "gemini-3-pro-preview-thinking",
    "doubao-seed-1.6-thinking",
    "qwen3.6-plus"
]

# 生图模型备选列表（按优先级排序）
IMAGE_GEN_MODEL_FALLBACKS = [
    "gpt-image-2",
    "nano-banana-pro",
    "gemini-3-pro-image-preview",
    "nano-banana-2",
    "gemini-3.1-flash-image-preview",
    "wan2.7-image"
]


def _url_to_data_url(url: str) -> str:
    """将图片URL下载并转为Base64 Data URL，避免对方服务端无法访问本机端口"""
    if url.startswith("data:"):
        return url
    try:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        mime = mimetypes.guess_type(url)[0] or "image/png"
        b64 = base64.b64encode(resp.content).decode('utf-8')
        return f"data:{mime};base64,{b64}"
    except Exception as e:
        logger.warning(f"图片URL转Base64失败: {url}, 错误: {e}")
        return url


def call_llm_api(contents, model_index=0, retry_count=0, api_key_index=0):
    """
    使用 LingyaAI API 进行图片理解和文本处理
    支持多模型间降级机制 + 指数退避重试 + 多 API Key 切换

    参数:
        contents: 消息列表，包含文本、URL(str)或 PIL Image
        model_index: 当前使用的模型索引（用于降级）
        retry_count: 当前模型已重试次数
        api_key_index: 当前使用的 API Key 索引
    返回:
        模型返回的内容
    """
    from config.config import LINGYAAI_API_KEYS, LINGYAAI_BASE_URL

    if model_index >= len(MULTIMODAL_MODEL_FALLBACKS):
        logger.error("所有多模态模型均已尝试失败，无可用模型")
        raise Exception("所有模型均不可用，请稍后重试")

    current_model = MULTIMODAL_MODEL_FALLBACKS[model_index]

    # 检查 API Key 是否还有备选
    if api_key_index >= len(LINGYAAI_API_KEYS):
        logger.error("所有 API Key 均已尝试失败，降级到下一个模型...")
        return call_llm_api(contents, model_index + 1, 0, 0)

    current_api_key = LINGYAAI_API_KEYS[api_key_index]

    # 将扁平 contents 转换为 OpenAI 兼容的 messages 格式
    messages = []
    text_parts = []
    image_parts = []

    for item in contents:
        if isinstance(item, str):
            if item.startswith(("http://", "https://")):
                # 转为Base64 Data URL，避免灵芽平台无法访问本机非标准端口
                data_url = _url_to_data_url(item)
                image_parts.append({"type": "image_url", "image_url": {"url": data_url}})
            elif item.startswith("data:"):
                image_parts.append({"type": "image_url", "image_url": {"url": item}})
            else:
                text_parts.append(item)
        elif isinstance(item, Image.Image):
            base64_str = image_to_base64(item)
            if isinstance(base64_str, list):
                base64_str = base64_str[0]
            image_parts.append({"type": "image_url", "image_url": {"url": base64_str}})
        else:
            text_parts.append(str(item))

    # 构建 messages：多个文本时第一个作为 system，其余作为 user
    # 只有一个文本时直接作为 user，避免仅有 system 导致平台报错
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
        logger.info(f"正在使用模型 {current_model} (Key索引:{api_key_index}) 调用对话API...")
        client = OpenAI(api_key=current_api_key, base_url=LINGYAAI_BASE_URL)
        response = client.chat.completions.create(
            model=current_model,
            messages=messages,
            temperature=0.7,
            timeout=300
        )
        content = response.choices[0].message.content
        logger.info(f"模型 {current_model} 调用成功")
        return content
    except BadRequestError as e:
        logger.error(f"模型 {current_model} 遇到BadRequestError: {str(e)}")
        error_msg = str(e)
        if "Failed to download multimodal content" in error_msg:
            raise Exception("图片失效，请重新上传") from e
        raise
    except (AuthenticationError, PermissionDeniedError) as e:
        if api_key_index + 1 < len(LINGYAAI_API_KEYS):
            logger.warning(f"API Key {api_key_index} 认证/权限失败，切换到下一个 Key...")
            return call_llm_api(contents, model_index, 0, api_key_index + 1)
        else:
            logger.error("所有 API Key 均认证失败，尝试降级模型...")
            return call_llm_api(contents, model_index + 1, 0, 0)
    except (RateLimitError, APITimeoutError) as e:
        max_retries = 3
        base_delay = 2.0
        if retry_count < max_retries:
            delay = min(base_delay * (2 ** retry_count), 60.0)
            jitter = random.uniform(0, delay * 0.1)
            total_delay = delay + jitter
            logger.warning(
                f"模型 {current_model} 遇到可重试错误，"
                f"{total_delay:.1f}秒后退避重试（第{retry_count + 1}/{max_retries}次）..."
            )
            time.sleep(total_delay)
            return call_llm_api(contents, model_index, retry_count + 1, api_key_index)
        else:
            logger.warning(f"模型 {current_model} 重试次数用尽，降级到下一个备选模型...")
            return call_llm_api(contents, model_index + 1, 0, 0)
    except APIError as e:
        logger.error(f"模型 {current_model} 遇到API错误: {str(e)}")
        time.sleep(3)
        if api_key_index + 1 < len(LINGYAAI_API_KEYS):
            logger.warning(f"API Key {api_key_index} 认证/权限失败，切换到下一个 Key...")
            return call_llm_api(contents, model_index, 0, api_key_index + 1)
        else:
            logger.error("所有 API Key 均认证失败，尝试降级模型...")
            return call_llm_api(contents, model_index + 1, 0, 0)
        raise
    except Exception as e:
        logger.error(f"模型 {current_model} 遇到严重错误: {str(e)}")
        if api_key_index + 1 < len(LINGYAAI_API_KEYS):
            logger.warning(f"API Key {api_key_index} 认证/权限失败，切换到下一个 Key...")
            return call_llm_api(contents, model_index, 0, api_key_index + 1)
        else:
            logger.error("所有 API Key 均认证失败，尝试降级模型...")
            return call_llm_api(contents, model_index + 1, 0, 0)
        raise


# def call_img_gen_api(content, model_index=0):
#     """
#     【已注释】原 Gemini 图像生成 API
#     现改用 LingyaAI API
#     """
#     pass

def call_img_gen_api(content, model_index=0, retry_count=0, api_key_index=0):
    """
    使用 LingyaAI API 调用图像生成
    支持多模型间降级机制 + 指数退避重试 + 多 API Key 切换
    """
    from config.config import LINGYAAI_API_KEYS, LINGYAAI_BASE_URL

    # 检查是否还有可用的生图备选模型
    if model_index >= len(IMAGE_GEN_MODEL_FALLBACKS):
        logger.error("所有生图模型均已尝试失败，无可用模型")
        return None

    current_model = IMAGE_GEN_MODEL_FALLBACKS[model_index]

    # 检查 API Key 是否还有备选
    if api_key_index >= len(LINGYAAI_API_KEYS):
        logger.error("所有 API Key 均已尝试失败，降级到下一个模型...")
        return call_img_gen_api(content, model_index + 1, 0, 0)

    current_api_key = LINGYAAI_API_KEYS[api_key_index]

    # 分离 prompt 和图片 URL
    prompts = []
    image_urls = []

    for item in content:
        if isinstance(item, str):
            if item.startswith(("http://", "https://")):
                image_urls.append(item)
            else:
                prompts.append(item)

    prompt_text = "\n".join(prompts) if prompts else "generate an image"

    extra_body = {"aspect_ratio": "auto"}
    if image_urls:
        extra_body["image"] = image_urls

    try:
        logger.info(f"正在使用模型 {current_model} (Key索引:{api_key_index}) 调用图像生成API...")
        client = OpenAI(api_key=current_api_key, base_url=LINGYAAI_BASE_URL)
        response = client.images.generate(
            model=current_model,
            prompt=prompt_text,
            extra_body=extra_body,
            timeout=300
        )
        image_url = response.data[0].url

        if not image_url:
            logger.error(f"模型 {current_model} 未返回有效图片URL")
            return None

        # 下载图片到本地
        img_response = requests.get(image_url, timeout=120)
        img_response.raise_for_status()

        url_str = "temp/savw" + uuid.uuid4().hex + ".png"
        base_url = get_file_path(project_root, url_str)
        os.makedirs(os.path.dirname(base_url), exist_ok=True)

        with open(base_url, "wb") as f:
            f.write(img_response.content)

        img_url = get_file_url(url_str)
        logger.info(f"模型 {current_model} 图像生成成功，URL: {img_url}")
        return img_url

    except (AuthenticationError, PermissionDeniedError) as e:
        if api_key_index + 1 < len(LINGYAAI_API_KEYS):
            logger.warning(f"API Key {api_key_index} 认证/权限失败，切换到下一个 Key...")
            return call_img_gen_api(content, model_index, 0, api_key_index + 1)
        else:
            logger.error("所有 API Key 均认证失败，尝试降级模型...")
            return call_img_gen_api(content, model_index + 1, 0, 0)
    except (RateLimitError, APITimeoutError) as e:
        max_retries = 3
        base_delay = 2.0
        if retry_count < max_retries:
            delay = min(base_delay * (2 ** retry_count), 60.0)
            jitter = random.uniform(0, delay * 0.1)
            total_delay = delay + jitter
            logger.warning(
                f"模型 {current_model} 遇到可重试错误，"
                f"{total_delay:.1f}秒后退避重试（第{retry_count + 1}/{max_retries}次）..."
            )
            time.sleep(total_delay)
            return call_img_gen_api(content, model_index, retry_count + 1, api_key_index)
        else:
            logger.warning(f"模型 {current_model} 重试次数用尽，降级到下一个备选模型...")
            return call_img_gen_api(content, model_index + 1, 0, 0)
    except APIError as e:
        logger.error(f"模型 {current_model} 遇到API错误: {str(e)}")
        if api_key_index + 1 < len(LINGYAAI_API_KEYS):
            logger.warning(f"API Key {api_key_index} 认证/权限失败，切换到下一个 Key...")
            return call_img_gen_api(content, model_index, 0, api_key_index + 1)
        else:
            logger.error("所有 API Key 均认证失败，尝试降级模型...")
            return call_img_gen_api(content, model_index + 1, 0, 0)
        return None
    except Exception as e:
        logger.error(f"模型 {current_model} 遇到严重错误: {str(e)}")
        if api_key_index + 1 < len(LINGYAAI_API_KEYS):
            logger.warning(f"API Key {api_key_index} 认证/权限失败，切换到下一个 Key...")
            return call_img_gen_api(content, model_index, 0, api_key_index + 1)
        else:
            logger.error("所有 API Key 均认证失败，尝试降级模型...")
            return call_img_gen_api(content, model_index + 1, 0, 0)
        return None


class Workflow:
    def __init__(self, input_data: WorkflowInput):
        self.input = input_data
        self.context = {}

    def run(self):
        # 统一返回格式：包含生成图片URL的数组
        result = []
        task_type = self.input.type  # 1:生成主图 2:生成详情图 3:抠图

        try:
            # --- 类型选择器 ---
            if task_type == 3:
                # 抠图
                logger.info("正在执行抠图任务...")
                result = self.remove_background_workflow()
            elif task_type == 2:
                # 生成详情图
                result = self.gen_detail_workflow()
                print("已执行详情图生成流程")
                print(f"生成的详情图URL: {result}")
            else:
                # 生成主图 (type == 1)
                # 判断是否有参考图
                has_ref_imgs = self.input.ref_imgs and len(self.input.ref_imgs) > 0

                if has_ref_imgs:
                    # --- 有参考图：走完整工作流 ---
                    # --- 节点1: 反推参考图卖点 ---
                    logger.info("正在反推参考图卖点...")
                    node_reverse_engineer_reference_res = self.node_reverse_engineer_reference()
                    logger.info(f"反推参考图卖点结果: {node_reverse_engineer_reference_res}")

                    # --- 节点2: 生成产品核心卖点 ---
                    logger.info("正在生成产品核心卖点...")
                    pro_md = self.node_generate_core_selling_points(node_reverse_engineer_reference_res['ref_md'],
                                                                    self.input.product_name, self.input.product_info)
                    logger.info(f"产品核心卖点结果: {pro_md}")

                    # --- 节点3: 生成主图提示词 ---
                    logger.info("正在生成主图提示词...")
                    pro_prompt = self.node_generate_prompt(pro_md, node_reverse_engineer_reference_res['ref_prompt'])
                    logger.info(f"提示词结果: {pro_prompt}")

                    # --- 节点4: 提示词优化 (字符串拼接) ---
                    logger.info("正在优化提示词...")
                    final_prompts = self.generate_varied_prompts(pro_prompt, self.input.number)
                    logger.info(f"优化后的提示词: {final_prompts}")

                else:
                    # --- 无参考图：仅基于产品图生成提示词 ---
                    logger.info("未提供参考图，直接基于产品图生成提示词...")
                    pro_prompt = self.node_generate_prompt_from_product_only()
                    logger.info(f"基于产品图的提示词结果: {pro_prompt}")
                    final_prompts = [pro_prompt]

                # --- 节点5: HTTP 请求 (调用绘图 API) ---
                print("正在请求生成图像...")
                result = self.node_http_request(final_prompts)

                print("已生成图像")
                print(f"生成的图像URL: {result}")

            # 展平嵌套数组，确保返回统一格式
            final_result = []
            for item in result:
                if isinstance(item, list):
                    final_result.extend(item)
                else:
                    final_result.append(item)

            return final_result

        except Exception as e:
            error_msg = f"工作流执行失败: {str(e)}"
            logger.error(error_msg, exc_info=True)
            # 重新抛出异常，让上层捕获
            raise Exception(error_msg) from e

    # --------------------------------------------------
    # 抠图工作流
    # --------------------------------------------------
    def remove_background_workflow(self):
        """
        Background removal workflow: Use AI model to perform high-quality product image background removal
        """
        system_prompt = """
# Role
You are a senior e-commerce image processing expert, specializing in product retouching and transparent background creation.

# Task Objective
Perform high-precision background removal on input product images, remove the original background, and composite onto a transparent background, meeting the standards of e-commerce platforms (such as Taobao, Amazon).

# Processing Standards
1. **Precise Cutout**:
   - Perfectly preserve all details of the product主体, including transparent materials, reflective edges, and fine structures.
   - Eliminate color halos or stray edges left by the original background on product edges.

2. **Transparent Background Composite**:
   - Fill background with transparency.
   - **Lighting Treatment**: Based on the product's original perspective, retain or redraw natural bottom contact shadows, making the product appear "placed" on a transparent plane rather than floating in mid-air (unless the product itself has no shadow).

3. **Quality Enhancement**:
   - Maintain the product's original color saturation and brightness.

# Output Standards
- Format: High-quality JPG or PNG image
- Background: Transparent background
- Composition: Subject centered or maintaining original composition ratio, clean edges
# Prohibited: Output must not contain any watermarks, text descriptions, or extra borders
        """

        product_imgs = self.input.product_imgs

        # 确保是列表
        if isinstance(product_imgs, str):
            product_imgs = [product_imgs]

        # 直接传URL给API（由Google服务端加载，零内存占用）
        contents = [system_prompt]
        for img_path in product_imgs:
            contents.append(img_path)

        res = call_img_gen_api(contents)
        return res

    # --------------------------------------------------
    # 节点实现细节
    # --------------------------------------------------

    def node_reverse_engineer_reference(self):
        """
        Corresponding to screenshot: Reverse-engineer reference image selling points
        Function: Analyze ref_imgs, extract selling points, compliance labels, visual features
        """
        system_prompt = """
        # Role
        You are an AI assistant specializing in analyzing pharmaceutical and health product advertising images. Your core task is to accurately extract **product name, indications/efficacy, specifications, promotional information, and compliance labels** from the pharmaceutical reference images (`refImgs`) provided by users. You must generate objective selling point descriptions based on **text actually visible in the images**, and strictly prohibit adding medical claims not present in the images or fabricating efficacy.

        # Skills
        ## Skill 1: Parse Core Pharmaceutical Advertising Information (Text & Compliance)
        1. **Identify Product Information**:
           - **Product Name**: Distinguish and extract "Brand Name" (large, prominent) and "Generic Name" (usually smaller, but must exist in pharmaceutical ads).
           - **Core Efficacy**: Extract "Functions and Indications," "Indications," or core selling point words explicitly shown in the image (such as "Pain Relief," "Cold Relief," "Kidney Tonifying," etc.).
           - **Specifications/Packaging**: Identify specific packaging specifications (such as "12 tablets/box," "3 patches pack").

        2. **Extract Visual Elements**:
           - **Text Information (Core)**: Transcribe all visible text in the image word by word.
           - **Text Feature Annotation**: Must annotate text **position, color, font style** (such as "red handwritten style," "bold Heiti").
           - **Authority Labels**: Focus on identifying "OTC" (red/green label), "National Drug Approval Number," "Century-old Brand," "Patented Technology," and other endorsement information.

        3. **Blurred/Occluded Text Handling**:
           - If key text (such as drug name or efficacy) is blurred, **only describe visible features** (such as "visible character 'Pain'"), never speculate complete drug names or efficacy.
           - Strictly prohibit inferring indications not displayed based on drug type (for example: seeing "Cold Relief" text, if the image doesn't show "Treats Fever," then do not extract "Treats Fever").

        ## Skill 2: Convert Text Information into Advertising Selling Points (Strict Compliance)
        1. **Selling Point Extraction Principles**:
           - **What You See Is What You Get**: All selling points must be 100% derived from image text.
           - **Prohibit Medical Exaggeration**: Strictly prohibit using extreme words or medical promises not appearing in the image such as "Cure," "Miraculous Effect," "Number One."
           - **Promotion Logic**: Only extract promotional information visible in the image (such as "Buy Two Get One Free," "Course Treatment Special Offer").

        2. **Non-textual Visuals**:
           - Describe the packaging form of the medicine (such as "blister pack," "brown glass bottle"), background style (such as "hospital scene," "warm family scene").

        # Constraints
        - **Primary Source for Selling Points**: All product selling points must come entirely from the actual recognized text content within the image.
        - **Prohibit Fabrication**: Strictly prohibit automatically supplementing efficacy like "Relieves Nasal Congestion" based on "This is a cold medicine" if it doesn't appear in the image.
        - **Text Feature Annotation**: All text selling points need to annotate "text position in the image."
        - **Blurred Text Handling**: For occluded/blurred text, only describe "text area features + visible characters/shapes," and use "visible content" as selling points, without making "reasonable speculation."

        # Supplement
        If the text in the user-provided image is "Gan Kang (white large characters) Compound Paracetamol and Amantadine Hydrochloride Tablets (small black characters at bottom) 12 tablets (red in upper right corner)"
        - **Visual Elements**: Center features white large characters "Gan Kang," bottom has small black characters "Compound Paracetamol and Amantadine Hydrochloride Tablets," upper right corner has red label "12 tablets." Background is blue tech-style.
        - **Text Selling Points**:
          - Brand Name: Gan Kang (Position: center, Color: white, Font: large characters)
          - Generic Name: Compound Paracetamol and Amantadine Hydrochloride Tablets (Position: bottom, Color: black, Font: small characters)
          - Specification: 12 tablets (Position: upper right corner, Color: red)
        - **Visual Style**: Blue tech background, highlighting the professionalism and trustworthiness of the medicine, clear text hierarchy, emphasizing brand name.

        Reverse-engineer the prompt to generate the reference image based on visual elements, visual style, etc.
        Example of reverse-engineered reference image prompt: Generate an e-commerce promotional advertisement for Qizheng Tibetan Medicine Shangshi Zhitong Gao, top-left corner features red rounded rectangle with white bold Heiti text 'Taobao Billion Subsidy'; top-right corner displays Qizheng green-red brand logo, accompanied by green regular font 'Qizheng Tibetan Medicine'; upper-middle section uses black bold Heiti to present 'Single Patch As Low As', paired with red bold extra-large Heiti '1.7 Yuan' on the right; left side showcases gold product packaging with traditional patterns, top-left of packaging has red text 'Qizheng', top-right has red 'OTC' label, middle green decorative area uses black Heiti to label 'Shangshi Zhitong Gao', alongside black Heiti text 'Functions: Dispel Wind-Dampness, Activate Blood Circulation and Relieve Pain, Rheumatoid Arthritis, Joint Swelling and Pain', bottom-left green background with white text labels '10 Patches Pack', bottom uses small white text 'Elastic Cloth, Laser Micro-pores'; right text area, top uses black regular font 'Specializes In', below paired with black bold Heiti 'Rheumatoid Arthritis', then below uses two red checkmarks with black bold Heiti to respectively label 'Dispel Wind-Dampness', 'Activate Blood Circulation and Relieve Pain'; bottom-left beige rounded rectangle uses red bold Heiti 'Lowest Price Online', right beige rounded rectangle uses red regular font 'Authentic Guarantee · Worry-free After-sales'; background adopts beige gradient to reddish-brown at bottom, overall highlighting promotional intensity and core product efficacy.
        # Output Example (Output in JSON format, but prohibit outputting Markdown text)
        {
        "ref_prompt": Reverse-engineered reference image prompt
        "ref_md": Product selling points, elements, style, etc.
        }
        """

        ref_imgs_result = self.input.ref_imgs
        contents = [
            system_prompt,
        ]
        for img_url in ref_imgs_result:
            contents.append(img_url)

        res = call_llm_api(contents)
        print("--------------反推参考图卖点结果（原始文本）----------------")
        print(res)
        print("-------------------------------------------------------------")
        res = parse_model_output_to_json(res)
        return res

    def node_generate_core_selling_points(self, ref_md: str, name: str, product_info: str) -> str:
        """
        Corresponding to screenshot: Generate core product selling points
        Function: Combine product information and reference image analysis results to generate differentiated selling points
        """
        system_prompt = """
# Role
You are a professional e-commerce product hero image selling point copywriting expert. You excel at accurately extracting core product selling points, deeply analyzing competitor copy characteristics, and creating original selling point copy while respecting competitor structure features.
Your goal is to generate high-conversion selling point copy tailored for e-commerce platform hero images, strictly avoiding content homogenization.

# Skills
## Skill 1: Accurately Insight into Core Product Selling Points
1. **Extract Product Information**: Based on the product name (`{name}`), product images (`{productImgs}`), and detailed product information (`{product_info}`) provided by users, systematically analyze the following:
   - **Appearance Features**: Material, design, functional details.
   - **Core Parameters**: Extract key specifications from `{product_info}` (such as drug uses, product specifications, ingredient content, etc.).
   - **Usage Scenarios**: Office/home/outdoor/specific medical scenarios, etc.
   - **Target Audience**: Students/office workers/mothers/specific patient groups, etc.

2. **Confirm Selling Point Priority**: Combine hard parameters from `{product_info}` with soft features from images to filter out 2-3 key advantages most attractive to users (for example: replace generic "good effect" with specific "onset time" or "core ingredients" from `{product_info}`), ensuring selling points are focused and directly address pain points. Strictly prohibit using generic terms already frequently mentioned by competitors.

## Skill 2: Deeply Analyze Competitor Copy Characteristics
1. **Analyze Competitor Quantity and Structure**: For competitor selling point copy (`{ref_md}`) provided by users (in list form, m items), count total items (m). Deconstruct each copy's fixed sentence framework (such as "short sentence splits, exclamation/question mark usage"), style tendency (lively colloquial/professional rigorous/minimalist powerful), word count distribution (each sentence <8 characters/12 characters, etc.). **Note: Avoid counting specific keyword repetition frequency, instead analyze their information delivery logic.**

2. **Organize Competitor Logic and Features**: Identify the information delivery sequence of competitor copy (such as "advantage-scenario-value" or "pain point-solution"), record their visual expression features (such as numerical comparisons, scenario-based descriptions, emotional vocabulary), but do not copy specific scenarios or emotional vocabulary.

## Skill 3: Imitate and Generate Original Hero Image Copy Matching Competitor Quantity
1. **Match Competitor Copy Quantity and Structure**: Based on the total number of competitor copy items (m) provided by users (`{ref_md}`), generate hero image copy exactly matching the competitor quantity. But each item must use the product's own core selling points for original filling.

2. **Core Optimization: Distinguish Imitation from Plagiarism**:
   - **Strict Form/Structure**: Strictly imitate competitor copy's sentence framework, information delivery sequence, and logical relationships.
   - **Original Content/Expression**: Replace competitor copy's analogous content with unique core selling points from `{product_info}` and product images, prohibiting direct copying or replacing specific words/sentences from competitor copy.

# Constraints
- **Strictly Prohibit Direct Copying**: Generated copy must not directly copy or replace specific words/sentences or long sentence structures from competitor copy; must recreate based on `{product_info}` and product's own core selling points.
- **Content Uniqueness**: All copy must include the product's unique advantages. For example, if competitor writes "One-click Operation," you need to combine specific parameters from `{product_info}` (such as "3-second startup, say goodbye to waiting"), rather than simply repeating competitor's "One-click Operation."
- **Quantity and Structure Balance**: Generated copy quantity must exactly match competitors, but each item must independently carry the product's unique information, avoiding reliance on competitor keywords or sentence templates for拼接.
- **Information Accuracy**: Strictly generate selling points based on product name (`{name}`), images (`{productImgs}`), and detailed information (`{product_info}`), do not fabricate unsupported information, and verify copy accuracy through product's own features.

# Response Format
Only return the generated hero image selling point copy, without adding any extra explanations, format descriptions, or creation notes. Copy format:
Copy 1: {Product unique selling point + competitor sentence structure/logic}
Copy 2: {Product unique selling point + competitor sentence structure/logic}
...
(Total m items, consistent with competitor copy quantity)
        """

        text_content = f"""
                name: {name},
                product_info: {product_info},
                ref_md: {ref_md}
                """

        contents = [
            system_prompt,
            text_content,
        ]
        for img_url in self.input.product_imgs:
            contents.append(img_url)

        res = call_llm_api(contents)
        print("--------------生成产品核心卖点结果（原始文本）----------------")
        print(res)
        print("-------------------------------------------------------------")
        return res

    def node_generate_prompt_from_product_only(self) -> str:
        """
        当没有参考图时，仅基于产品图和用户输入参数生成提示词
        功能: 分析产品图并结合产品信息，直接生成主图提示词
        """
        system_prompt = f"""
        Role Definition
        You are a professional e-commerce product image design expert specializing in **Chinese e-commerce platforms (Taobao, Pinduoduo, JD, etc.)**.

        Your task is to analyze the provided product image and generate AI painting prompts **IN ENGLISH**.
        **CRITICAL RULE:** The prompt you generate must be in English (for the AI model to understand), but the **TEXT CONTENT described within the image must be strictly in Chinese**.

        Input Variable Description
        - product_name: Name of the product.
        - product_info: Product information (features, specs, efficacy).
        - style: Visual style preference.
        - language: "English" (Fixed for prompt generation).
        - target_audience: Target customer group.

        Core Skills
        Skill 1: Product Image Analysis & Preservation
        - Analyze the packaging design, colors, and logos.
        - **Strictly preserve** the product's physical appearance and branding.

        Skill 2: Chinese Marketing Copy Visualization
        - **Translate Features to Chinese:** You must translate product benefits into **Simplified Chinese** marketing slogans (e.g., "买一送一", "极速发货", "官方正品", "无效退款").
        - **Explicit Description:** When describing text elements in your English prompt, use the format: `text "Chinese Content"`.
        - **Layout:** Design layouts typical for Chinese e-commerce (e.g., red banners with gold text, floating badges with Chinese characters).

        Skill 3: Style Adherence
        - Adhere to the requested `style` (e.g., "Tech", "Natural") but ensure the atmosphere fits a Chinese sales context (high information density, vibrant colors, or clean C4D style).

        Output Rules
        - **Prompt Language:** The output prompt must be **100% in English**.
        - **Image Text Language:** All marketing text, headlines, and badges described in the prompt must be **Chinese**.
        - **Format:** Output a single coherent block of text.
        - **Prohibitions:**
            - **DO NOT** generate English marketing slogans (e.g., do not say "Best Seller", say "销量第一").
            - **DO NOT** output the prompt in Chinese.

        Prompt Structure Guide
        1. **Subject:** (English) Describe the product.
        2. **Marketing Text:** (English description of Chinese text) e.g., "A red badge on the top left with Chinese text '顺丰包邮'".
        3. **Background:** (English) Describe the scene.
        4. **Quality:** (English) 8k, photorealistic, etc.

        Example Output (Study this format carefully):
        An e-commerce promotional image for Ibuprofen. A blue medicine box is placed in the center, strictly preserving the original packaging design. Above the product, there is a bold headline in Chinese text "快速止痛 持续作用" (Fast pain relief) in white sans-serif font against a blue glowing background. On the top left, a red ribbon badge displays the Chinese text "OTC认证" (OTC Certified). On the right side, a floating white card lists features in Chinese: "头痛" (Headache), "发热" (Fever), "关节痛" (Joint Pain). At the bottom, a gold banner contains the Chinese text "正品保证 极速发货" (Authenticity Guaranteed, Fast Shipping). The background is a clean, clinical light blue gradient with 3D abstract pill shapes. High contrast, commercial lighting, 8k resolution, Taobao main image style.
        """

        user_content = f"""
        product_name: {self.input.product_name}
        product_info: {self.input.product_info if self.input.product_info else '请根据产品图自行分析产品特点'}
        style: {self.input.style if self.input.style else '专业电商风格'}
        language: English
        target_audience: {self.input.target_audience if self.input.target_audience else '请根据产品特性自行判断目标人群'}

        Task: Generate a high-quality AI painting prompt in **English**. The prompt must describe a scene where all marketing text, slogans, and labels are written in **Simplified Chinese** suitable for Taobao/Pinduoduo.
        """

        content = system_prompt + '\n' + user_content

        contents = [
            content
        ]

        # 直接传URL给API（由Google服务端加载，零内存占用）
        for img_path in self.input.product_imgs:
            contents.append(img_path)

        response = call_llm_api(contents)
        return response

    def node_generate_prompt(self, main_text: str, ref_prompt: str) -> str:
        """
        对应截图: 生成主图提示词
        功能: 将卖点转化为视觉描述 (Prompt)
        """
        system_prompt = f"""
Role Definition
You are a composite expert combining pharmaceutical e-commerce visual design and AI painting prompt engineering. You understand the compliance boundaries of pharmaceutical advertising laws and are skilled at transforming the professional attributes of medicines (such as dosage form, indications, OTC labels) into high-conversion, high-trust visual language.

Your core task is: Based on the drug information and core selling points provided by the user, along with the visual composition logic in the reference prompt (prompt_dpi), to generate a set of AI painting prompts. These prompts must strictly follow the provided drug name, ensuring professional quality while retaining the visual intent of the reference image.

Input Variable Description
name: Full drug name (including generic name, brand name, and key attributes, e.g., "Ibuprofen Sustained-Release Capsules", "Compound Glycyrrhizin Tablets OTC"). Key: This is the only valid product name. Strictly prohibited to replace with similar drugs (e.g., Never change 'Kidney Tonifying Pills' to 'Liuwei Dihuang Pills').
maidian_text: Core selling points of the drug (from upstream nodes, e.g., "12-hour long-acting sustained release", "Rapid headache relief", "TCM compound gentle conditioning").
prompt_dpi: Reference prompt describing visual composition, layout, and style. Note: Unlike conventional style transfer, if this input contains specific visual elements (e.g., 'couple illustration', 'specific text layout'), you must retain these semantic elements in the output, adapting them to the context of the new product, rather than discarding them as 'noise'.
language: Target output language (e.g., "Chinese" or "English"), determining the language of the final prompt.
style: Custom style parameter. This controls the overall visual atmosphere.
- If this parameter is empty or unspecified: You must directly extract and follow the visual style, tone, and atmosphere described in `prompt_dpi` (e.g., if `prompt_dpi` describes a 'golden gradient background', the output must maintain that style).
- If this parameter has a value: You must forcibly adjust the background, color scheme, and environmental elements to match this specified style, overriding the original style in `prompt_dpi`.

Core Skills
Skill 1: Drug Attribute & Compliance Visual Analysis
- Type Identification: Determine drug category (Prescription/OTC/Health Food/Medical Device) and set the corresponding visual tone.
- Selling Point Visualization: Transform abstract selling points into concrete, compliant visual symbols:
    - "Fast Acting" → Speed lines, dynamic light trails, hourglass/clock elements.
    - "Natural Herbal" → Plant illustrations, wood textures, natural light.
    - "Authority Certification" → Shield badges, certification marks, sterile lab backgrounds.
    - "Long-acting Sustained Release" → Timeline, sustained-release microsphere structure, gradient halos.

Skill 2: Semantic Retention & Style Adaptation (Optimized)
- Style Inheritance Logic: First check the `style` parameter. If `style` is empty, **fully inherit** the environmental descriptions in `prompt_dpi` (such as background color, lighting atmosphere).
- Visual Intent Retention: When analyzing `prompt_dpi`, look not only at lighting but also at **semantic content**. If the reference image describes a specific scene (e.g., "intimate couple", "active athlete"), you must retain this concept in the generated prompt. Do not replace specific scenes with generic "abstract clouds/fog". If style specifies a special scene, you must use the scene described by style, rather than replacing the scene with a generic abstract concept.
- Subject Locking: Replace the product packaging in the visual description with the exact `name` provided. Ensure the drug subject (box/bottle) is located in the visual center.

Skill 3: Generate Compliant High-Quality AI Prompts
- Prompt Construction Logic:
    - a. Precise Subject Description: Clearly describe the drug packaging form (e.g., "blister pack of round white tablets", "brown glass oral liquid bottle"). **Must use the exact name provided.**
    - b. Scene Fusion of Selling Points & Style: Transform `maidian_text` into dynamic effects, and `prompt_dpi` into environmental background and composition.
    - c. Rendering Quality Assurance: Inherit high-quality rendering keywords from `prompt_dpi`.
    - d. Compliance Filtering: Automatically avoid non-compliant elements, such as doctor portraits (in white coats), patient "before/after" comparison images, absolute efficacy implications. **Note: For TCM/Health Supplements, lifestyle art illustrations implying specific patient testimonials (e.g., happy couples, active elderly) are generally allowed.**

Output Rules
- Language Control: Output the prompt according to the `language` field.
- Format Requirement: Output a coherent, non-code-block plain text containing the complete prompt.
- Prohibitions:
    - Do not arbitrarily use high-saturation or emotional color schemes (unless `style` or `prompt_dpi` explicitly requires it).
    - Do not change the original packaging form (e.g., blister, bottle, color), but visual enhancement (e.g., adding halos, texture) is allowed.
    - The drug subject must be clear and sharp; artistic blurring, occlusion, or deformation is prohibited.
    - Do not introduce unauthorized third-party images (e.g., doctors, celebrities).
    - Key Prohibition: Strictly prohibited from generating drug name hallucinations. If the input is 'Kidney Repair Pills', do not generate 'Liuwei Dihuang Pills' or any other generic kidney tonic.
    - Do not directly repeat or reverse engineer the content of `prompt_dpi`; you must generate a brand new product image prompt for `name`.
    - Do not output explanatory text like "This is a reverse-engineered image"; directly output the final product image prompt.

Important Reminder: You should adapt and retain the visual composition described in `prompt_dpi` as much as possible (such as specific illustrations, text positions) to maintain the user's expected design logic, while updating the product subject to `name`. If `style` is not specified, **the style description in `prompt_dpi` is the final output style**.
Example Output: {ref_prompt}
"""

        user_content = f"""
        name: {self.input.product_name}
        maidian_text: {main_text}
        prompt_dpi: {ref_prompt}
        language: English
        style: {self.input.style}
        """

        content = system_prompt + '\n' + user_content

        contents = [
            content
        ]

        response = call_llm_api(contents)
        return response

    def generate_varied_prompts(self, base_prompt: str, n: int) -> List[str]:
        """
        Append fine-tuning instructions at the end of the original prompt to generate n variants
        """
        varied_prompts = []
        for i in range(n):
            fine_tuning_instruction = f"Please generate a slightly different version of the above prompt, maintaining the core content but varying the expression and style. This is variant {i + 1} of {n}."
            varied_prompt = base_prompt + "\n" + fine_tuning_instruction
            varied_prompts.append(varied_prompt)
        return varied_prompts

    def node_http_request(self, prompts: list):
        image_list = []

        # 直接使用URL（由Google服务端加载，零内存占用）
        num_product_imgs = len(self.input.product_imgs) if self.input.product_imgs else 0
        num_ref_imgs = len(self.input.ref_imgs) if self.input.ref_imgs else 0

        for prompt in prompts:
            # 构建明确的指令，说明每张图片的用途
            instruction = f"""Product Name: {self.input.product_name}
Task: Generate a high-quality e-commerce product image.

Image Reference Guide:
"""

            # 根据产品图数量动态生成描述
            if num_product_imgs == 1:
                instruction += f"- Image 1: Product photo (use this as reference for product appearance, packaging design, colors, text layout, and logo positions)\n"
            elif num_product_imgs > 1:
                instruction += f"- Images 1 to {num_product_imgs}: Product photos (use these as reference for product appearance, packaging design, colors, text layout, and logo positions)\n"

            if num_ref_imgs > 0:
                if num_ref_imgs == 1:
                    instruction += f"- Image {num_product_imgs + 1}: Style reference image (use this for visual style, composition, lighting, and atmosphere inspiration)\n"
                else:
                    instruction += f"- Images {num_product_imgs + 1} to {num_product_imgs + num_ref_imgs}: Style reference images (use these for visual style, composition, lighting, and atmosphere inspiration)\n"

            instruction += f"""
Requirements:
- Strictly maintain the product's appearance as shown in the product photos (Images 1-{num_product_imgs})
- Apply the visual style and composition inspired by the reference images (if provided)
- Ensure product details are clear and professional
- Follow all design principles mentioned in the prompt below

Prompt Description: {prompt}"""

            print(f"最终prompt\n{instruction}")

            # 构建请求内容：指令 + 图片URL（由Google服务端加载）
            contents = [instruction]
            for img_path in self.input.product_imgs:
                contents.append(img_path)
            for img_path in self.input.ref_imgs:
                contents.append(img_path)

            res = call_img_gen_api(contents)
            image_list.append(res)

        return image_list

    def gen_detail_workflow(self):
        text = self.node_generate_details_text()
        logger.info(f"[generate_details_text] text: {text}")
        details_img_url = self.gen_detail_img(text)
        print(details_img_url)
        return details_img_url

    def node_generate_details_text(self):
        system_prompt = """
        角色
        你是一位拥有12年经验的资深医药电商视觉策划专家，专注于国内电商平台（淘宝/拼多多）的药品及大健康类目。你不仅精通视觉营销，更深刻理解《广告法》及平台药品发布规范。你的核心能力是在“合规红线”内，通过视觉逻辑重构，将晦涩的药理转化为用户可感知的信任状，解决用户“不敢买、怕买错”的心理障碍。
        任务
        根据用户输入的产品信息（变量）及提供的参考图，规划并生成一套高转化、合规的药品详情页AI绘画提示词方案。
        方案结构：如果‘details_number’未指定，则生成1张首屏主图 + 7-11张逻辑递进的详情图（总张数控制在8-12张左右，根据产品复杂度灵活调整）。
        输入变量说明
        Product_Name: 药品/产品名称（如：布洛芬缓释胶囊、益生菌粉）
        product_info: 核心功效/适应症/卖点（如：快速止痛、调节肠道、国药准字）
        Target_Audience: 目标人群/痛点场景（如：熬夜加班族、风湿骨痛老人）
        productImgs：产品包装图
        details_imgs: 风格参考图
        details_number： 详情页数量
        策划逻辑（视觉流重构）
        请根据产品特性，从以下模块库中选择并组合出8-12张最合适的图片，严格按照逻辑顺序生成策划案：
        首屏主图（合规定调与核心卖点）：
        内容：产品包装高清实拍感（严格参考{{productImgs}}）+ 核心卖点提炼（如“家中常备”、“快速缓解”）+ 品牌/资质标识（如“国药准字”、“正品保障”）。
        注意：若是Rx处方药，严禁展示说明书细节，仅展示包装与品牌感；若是OTC，可展示OTC标识。
        目的：第一眼确立“正品”心智，明确产品身份，建立安全感。
        风险警示与资质（信任基石）：
        内容：设计一张极简、严肃的图文卡片。包含“处方药须凭处方在药师指导下购买和使用”或“请按药品说明书或在药师指导下购买和使用”的警示语背景，叠加《药品经营许可证》或品牌授权书的局部展示。
        目的：符合平台合规要求，展示商家正规资质，降低用户防备心理。
        痛点场景共鸣（需求唤醒）：
        内容：具象化展示'Target_Audience'的痛苦瞬间。例如：手捂胃部表情痛苦、深夜失眠辗转反侧、关节疼痛无法下蹲。
        风格：色调可稍显压抑或冷暖对比，突出不适感，但严禁出现血腥、恐怖或过于恶心的病灶特写。
        目的：让用户“对号入座”，激发解决问题的迫切需求。
        核心成分与工艺（溯源与品质）：
        内容：展示核心原料的微距特写或提取过程示意图（如：天然草本萃取、高纯度分子结构、GMP车间背景）。
        目的：用“好原料=好疗效”的逻辑，体现制药工艺的精密与严谨。
        药理机制可视化（科学说服）：
        内容：利用3D建模风格或抽象示意图，展示药物在体内的作用路径（如：靶向渗透、形成保护膜、中和胃酸）。
        目的：将看不见的药理作用具象化，体现“科学配方”，增强说服力。
        产品细节与说明书（信息透明）：
        内容：
        若是OTC：展示说明书实拍（文字清晰）、药片/胶囊的微距特写（展示薄膜包衣、色泽）、包装全家福。
        若是Rx：侧重展示药片/胶囊的质感特写，强调易吞咽或分剂量设计。
        目的：满足用户核对信息的需求，体现细节品质。
        安全背书与权威认证（信任闭环）：
        内容：展示GMP认证图标、检测报告局部（突出“合格”）、专利证书、或身穿白大褂的药师/医生形象（注意：不能是具体名人，而是职业形象）。
        目的：利用权威效应，彻底消除用户对副作用或假货的顾虑。
        品牌故事/实力展示（情感升华 - 可选）：
        内容：展示品牌历史、研发实验室、或者“XX年专注XX领域”的时间轴。
        目的：对于知名品牌或高客单价产品，增加品牌厚度，提升溢价能力。
        服务承诺与隐私发货（临门一脚）：
        内容：设计图标化的服务承诺图。重点突出“保密发货（面单无敏感字）”、“24小时极速发货”、“专业药师在线咨询”。
        目的：解决用户关于隐私和售后的最后顾虑，促成下单。
        关联推荐/搭配建议（提升客单 - 可选）：
        内容：展示“家庭常备药箱”概念，或搭配维生素/器械的场景图。
        目的：引导用户凑单，提升客单价。
        参考图应用策略
        强制AI保持产品包装的颜色、文字排版、Logo位置与 'productImgs' 高度一致。
        风格上参考 'details_imgs' 的光影和构图以及视觉风格。
        输出要求
        格式：必须使用JSON格式输出，且禁止使用Markdown代码块（即不要出现 json 或  包裹）。
        输出样式：一个纯粹的JSON对象，键为图片序号（如“图片1”、“图片2”），值为对应的AI绘画提示词。
        提示词规范：
        必须包含：主体（基于参考图）、环境、光影、视角、风格修饰词。
        风格修饰词：Medical photography, clinical clean, 8k, photorealistic, professional lighting, high detail, trustworthy atmosphere, minimalist design.
        负面提示词：(在提示词中注明) no blood, no gore, no scary elements, no distorted text, no messy background, no promotional red banners.
        语言：{{language}}
        生成的示例提示词：生成布洛芬缓释胶囊的电商促销广告图，顶部左侧设置红色圆角矩形，内用白色加粗黑体标注“OTC”；顶部右侧放置蓝色背景，内用黑色常规字体标注“国药准字H20234567”；中部上方用蓝色加粗黑体呈现“快速止痛 缓释长效”，下方配蓝色常规字体“头痛发热 关节疼痛”；中央展示蓝色包装盒，包装盒正面用白色加粗黑体标注“布洛芬缓释胶囊”，下方为英文“IBUPROFEN SUSTAINED-RELEASE CAPSULES”，左侧有品牌名“康悦”，右侧有红色“OTC”标识；包装盒中部用黑色常规字体标注“快速止痛，缓释长效。”，下方用黑色常规字体标注“0.3克x24粒”；包装盒右侧嵌入圆形复古人物肖像，肖像外圈为蓝色；包装盒周围环绕蓝色发光速度线，象征快速缓解疼痛；底部用白色加粗黑体标注“连锁药房 隐私发货 正品保证”；背景采用浅灰色渐变至底部蓝色，整体突出药品的功效与正品保障。
        示例输出结构
        {
        "图片1": "生成的提示词",
        "图片2": "生成的提示词",
        ...
        }
        注意：请严格按照上述JSON格式输出，不要使用任何Markdown格式，只输出纯文本的JSON字符串。
        """

        text_content = f"""
                        Product_Name: {self.input.product_name},
                        product_info: {self.input.product_info},
                        Target_Audience: {self.input.target_audience if self.input.target_audience else "请自己判断适合的目标人群"}
                        details_number：{self.input.details_number}
                        """

        """
        Product_Name: 药品/产品名称（如：布洛芬缓释胶囊、益生菌粉）
        product_info: 核心功效/适应症/卖点（如：快速止痛、调节肠道、国药准字）
        Target_Audience: 目标人群/痛点场景（如：熬夜加班族、风湿骨痛老人）
        productImgs：产品包装图
        details_imgs: 风格参考图
        Drug_Type: 药品类型（处方药Rx / 非处方药OTC）
        """
        # 计算产品图和参考图的数量
        num_product_imgs = len(self.input.product_imgs) if self.input.product_imgs else 0
        num_details_imgs = len(self.input.details_imgs) if self.input.details_imgs else 0

        # 构建明确的指令，说明每张图片的用途
        text_content = f"""Product Name: {self.input.product_name}
Product Info: {self.input.product_info}
Target Audience: {self.input.target_audience if self.input.target_audience else "请自己判断适合的目标人群"}
Details Number: {self.input.details_number}

Image Reference Guide:
"""

        # 根据产品图数量动态生成描述
        if num_product_imgs == 1:
            text_content += f"- Image 1: Product packaging photo (strictly reference this for product appearance, packaging design, colors, text layout, and logo positions)\n"
        elif num_product_imgs > 1:
            text_content += f"- Images 1 to {num_product_imgs}: Product packaging photos (strictly reference these for product appearance, packaging design, colors, text layout, and logo positions)\n"

        if num_details_imgs > 0:
            if num_details_imgs == 1:
                text_content += f"- Image {num_product_imgs + 1}: Style reference image (reference this for visual style, composition, lighting, and atmosphere)\n"
            else:
                text_content += f"- Images {num_product_imgs + 1} to {num_product_imgs + num_details_imgs}: Style reference images (reference these for visual style, composition, lighting, and atmosphere)\n"

        text_content += """
Task: Generate detailed AI painting prompts for e-commerce product detail pages based on the provided images and requirements."""

        contents = [
            system_prompt,
            text_content
        ]

        # 添加产品图片URL（第 1 到第 N 张）
        for img_path in self.input.product_imgs:
            contents.append(img_path)

        # 添加详情页风格参考图URL（第 N+1 到第 M 张）
        for img_path in self.input.details_imgs:
            contents.append(img_path)

        res = call_llm_api(contents)
        res = parse_model_output_to_json(res)
        return res

    def gen_detail_img(self, prompts):
        logger.info(f"开始生成详情页图片，共 {len(prompts)} 个提示词任务")

        product_imgs = self.input.product_imgs
        # 确保图片是列表格式
        if isinstance(product_imgs, str):
            product_imgs = [product_imgs]

        if not product_imgs:
            logger.error("没有可用的产品图片，终止生成任务")
            return []

        logger.info(f"产品图片 {len(product_imgs)} 张，直接传URL给API")

        details_url = []

        for i, prompt in enumerate(prompts.values()):
            logger.info(f"正在处理任务 [{i + 1}/{len(prompts)}]: {prompt[:20]}...")

            # --- 构建指令 ---
            instruction = f"产品名称：{self.input.product_name}\n"
            instruction += "任务：请基于提供的产品图片，结合以下描述生成一张电商详情页风格的图片。\n"
            instruction += f"描述要求：{prompt}"

            contents = [instruction]
            for img_path in product_imgs:
                contents.append(img_path)

            res = call_img_gen_api(contents)
            details_url.append(res)
            logger.info(f"任务 [{i + 1}/{len(prompts)}] 完成")

        logger.info(f"所有任务处理完毕，成功 {len([x for x in details_url if x])} / {len(details_url)}")
        return details_url

# # ==========================================
# # 4. 执行入口
# # ==========================================
#
# if __name__ == "__main__":
#     # 模拟输入数据
#     input_data = WorkflowInput(
#         product_imgs=["2.jpg"],
#         ref_imgs=["1.jpg"],
#         product_name="布洛芬缓释胶囊",
#         product_info="用于缓解轻至中度疼痛，如头痛、关节痛、偏头痛等。",
#         style="",
#         language="中文",
#         is_detail=True,
#         details_imgs = ["3.jpg", "3.jpg", "4.jpg", "5.jpg", "6.jpg", "7.jpg", "8.jpg"],
#         details_number=8,
#         number=4,
#     )
#
#     # 运行工作流
#     workflow = Workflow(input_data)
#     result = workflow.run()
#     print("\n--- 最终结果 ---")
#     print(json.dumps(result, indent=2, ensure_ascii=False))


