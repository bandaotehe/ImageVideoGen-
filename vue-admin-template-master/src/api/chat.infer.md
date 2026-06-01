# Chat 对话式AI聊天平台接口文档

## 概述

本模块提供对话式AI聊天平台的后端 API，支持文字对话、图片输入和图片生成的多模态交互。会话数据存储在 SQLite 数据库中 (`chat_sessions.db`)。

**核心功能**:
- 纯对话式AI聊天（类似ChatGPT）
- 支持文字和图片输入
- 支持图片生成（当用户要求时）
- 上下文记忆（保留最近10条消息）
- 自动会话标题生成
- **异步任务模式**：避免阻塞主线程，支持高并发

**使用的API**:
- LLM对话: Gemini 2.5 Flash
- 图片生成: Gemini 3.1 Flash Image Preview

**架构特点**:
- 采用异步任务模式，参考 `generate.py` 的设计
- 使用线程池管理并发任务（max_workers=10）
- 前端通过轮询获取任务状态和结果
- 任务完成后自动保存会话历史

---

## 接口列表

### 1. 创建会话

**接口地址**: `POST /chat/session`

**描述**: 创建新的对话会话

**请求体**:
```json
{
    "user_id": "string"
}
```

**参数说明**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| user_id | string | 是 | 用户ID |

**响应示例**:
```json
{
    "code": 20000,
    "status": "success",
    "session_id": "uuid-string",
    "message": "会话创建成功"
}
```

---

### 2. 获取会话详情

**接口地址**: `GET /chat/session/{session_id}`

**描述**: 根据会话ID获取会话详细信息

**路径参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| session_id | string | 是 | 会话ID |

**响应示例**:
```json
{
    "code": 20000,
    "status": "success",
    "data": {
        "session_id": "uuid-string",
        "session_title": "会话标题",
        "messages": [
            {
                "role": "user",
                "content": "用户消息",
                "images": ["图片URL列表"],
                "created_at": "2024-01-01T00:00:00"
            },
            {
                "role": "assistant",
                "content": "AI回复",
                "images": ["生成的图片URL"],
                "created_at": "2024-01-01T00:00:00"
            }
        ],
        "created_at": "2024-01-01T00:00:00",
        "updated_at": "2024-01-01T00:00:00"
    }
}
```

**错误响应**:
- 404: 会话不存在

---

### 3. 发送对话消息（异步任务）

**接口地址**: `POST /chat/message`

**描述**: 发送用户消息，启动异步AI处理任务。**立即返回 task_id**，前端需通过 `/chat/status/{task_id}` 轮询获取结果。支持文字和图片输入。

**请求体**:
```json
{
    "session_id": "string",
    "message": "string",
    "images": ["图片URL列表"]
}
```

**参数说明**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| session_id | string | 是 | 会话ID |
| message | string | 是 | 用户消息内容 |
| images | string[] | 否 | 图片URL列表（可选） |

**响应示例**:
```json
{
    "code": 20000,
    "status": "success",
    "taskId": "uuid-string",
    "message": "任务已开始处理"
}
```

**处理流程**:
1. 验证会话是否存在
2. 如果是第一条消息，自动生成会话标题
3. 生成唯一的 task_id
4. 初始化任务状态为 "processing"
5. **立即返回 task_id**（不等待AI处理完成）
6. 在线程池中异步执行：
   - 调用 Gemini LLM 进行对话
   - 如果用户消息包含"生成图片"、"画一张"等关键词，自动生成图片
   - 将用户消息和AI回复保存到会话历史
   - 更新任务状态为 "completed" 或 "failed"
7. 前端通过 `GET /chat/status/{task_id}` 轮询获取结果

**轮询结果示例** (当任务完成时):
```json
{
    "code": 20000,
    "task_id": "uuid-string",
    "status": "completed",
    "result": {
        "text": "AI的回复内容",
        "image": "生成的图片URL（如果有）",
        "session_id": "uuid-string"
    }
}
```

**任务状态**:
- `processing`: 任务正在处理中
- `completed`: 任务已完成，result 中包含 AI 回复
- `failed`: 任务失败，result 中包含错误信息

**错误响应**:
- 404: 会话不存在
- 500: 服务器内部错误

---

### 4. 发送消息（支持文件上传，异步任务）

**接口地址**: `POST /chat/message_with_file`

**描述**: 发送用户消息，支持上传图片文件。**立即返回 task_id**，前端需通过 `/chat/status/{task_id}` 轮询获取结果。

**表单参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| session_id | string | 是 | 会话ID |
| message | string | 是 | 用户消息内容 |
| file | file | 否 | 上传的图片文件（可选） |

**响应示例**:
```json
{
    "code": 20000,
    "status": "success",
    "taskId": "uuid-string",
    "message": "任务已开始处理"
}
```

**注意**: 此接口与 `/chat/message` 类似，但支持直接上传文件。任务处理流程和轮询方式完全相同。

---

### 5. 查询任务状态（新增）

**接口地址**: `GET /chat/status/{task_id}`

**描述**: 查询聊天任务的执行状态，供前端轮询使用。返回格式与 `generate.py` 保持一致。

**路径参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| task_id | string | 是 | 任务ID（从发送消息接口返回） |

**响应示例**:

**处理中**:
```json
{
    "code": 20000,
    "task_id": "uuid-string",
    "status": "processing",
    "result": null
}
```

**已完成**:
```json
{
    "code": 20000,
    "task_id": "uuid-string",
    "status": "completed",
    "result": {
        "text": "AI的回复内容",
        "image": "生成的图片URL（如果有）",
        "session_id": "uuid-string"
    }
}
```

**失败**:
```json
{
    "code": 20000,
    "task_id": "uuid-string",
    "status": "failed",
    "result": null
}
```

**错误响应**:
- 404: 任务不存在

---

### 6. 获取对话历史

**接口地址**: `GET /chat/history/{session_id}`

**描述**: 获取指定会话的完整对话历史

**路径参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| session_id | string | 是 | 会话ID |

**响应示例**:
```json
{
    "code": 20000,
    "status": "success",
    "data": {
        "session_id": "uuid-string",
        "session_title": "会话标题",
        "messages": [
            {
                "role": "user",
                "content": "用户消息",
                "images": [],
                "created_at": "2024-01-01T00:00:00"
            },
            {
                "role": "assistant",
                "content": "AI回复",
                "images": [],
                "created_at": "2024-01-01T00:00:00"
            }
        ],
        "created_at": "2024-01-01T00:00:00",
        "updated_at": "2024-01-01T00:00:00"
    }
}
```

---

### 7. 专门生成图片

**接口地址**: `POST /chat/generate_image`

**描述**: 根据提示词生成图片（可指定会话ID使用上下文）

**查询参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| session_id | string | 是 | 会话ID |
| prompt | string | 是 | 图片生成提示词 |

**响应示例**:
```json
{
    "code": 20000,
    "status": "success",
    "image_url": "http://example.com/temp/gen_xxx.png"
}
```

**错误响应**:
- 404: 会话不存在
- 500: 图片生成失败

---

### 8. 删除会话

**接口地址**: `DELETE /chat/session/{session_id}`

**描述**: 删除指定的对话会话

**路径参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| session_id | string | 是 | 会话ID |

**响应示例**:
```json
{
    "code": 20000,
    "status": "success",
    "message": "会话已删除"
}
```

**错误响应**:
- 404: 会话不存在

---

### 9. 获取会话列表

**接口地址**: `GET /chat/sessions`

**描述**: 获取所有会话或指定用户的会话列表

**查询参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| user_id | string | 否 | 用户ID，不提供则返回所有会话 |

**响应示例**:
```json
{
    "code": 20000,
    "status": "success",
    "data": [
        {
            "session_id": "uuid-string",
            "user_id": "user123",
            "session_title": "会话标题",
            "message_count": 5,
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-01T00:00:00"
        }
    ]
}
```

---

## 数据模型

### ChatMessage
```python
{
    "role": "user" | "assistant" | "system",  # 消息角色
    "content": "消息内容",                     # 文字内容
    "images": ["图片URL列表"],                 # 关联的图片
    "created_at": "创建时间"                   # ISO格式时间戳
}
```

### ChatSession
```python
{
    "session_id": "会话ID",
    "user_id": "用户ID",
    "session_title": "会话标题（自动生成）",
    "messages": [ChatMessage列表],
    "created_at": "创建时间",
    "updated_at": "更新时间"
}
```

---

## 响应状态码说明

| code | 说明 |
|------|------|
| 20000 | 成功 |
| 500 | 服务器内部错误 |
| 404 | 资源不存在 |
| 400 | 请求参数错误 |

---

## 技术实现说明

1. **数据库**: 使用 SQLite 存储会话数据 (`chat_sessions.db`)
2. **LLM对话**: 使用 Gemini 2.5 Flash 进行多模态对话
3. **图片生成**: 使用 Gemini 3.1 Flash Image Preview 生成图片
4. **上下文记忆**: 保留最近10条消息作为对话上下文
5. **图片支持**: 支持本地文件路径和URL格式的图片
6. **自动标题**: 根据第一条用户消息自动生成会话标题（前30字符）
7. **异步任务**: 
   - 使用 `ThreadPoolExecutor(max_workers=10)` 管理并发任务
   - 任务状态存储在内存中的 `TASK_DB` 字典
   - 使用线程锁 `db_lock` 确保线程安全
   - 任务完成后自动保存会话历史到数据库

### 异步任务工作流程

```
前端发送消息 → POST /chat/message
    ↓
后端立即返回 task_id (status: "processing")
    ↓
后台线程池执行 AI 调用（不阻塞主线程）
    ↓
前端轮询 GET /chat/status/{task_id}
    ↓
任务完成 (status: "completed")
    ↓
前端从 result 中获取 AI 回复
    ↓
前端可通过 GET /chat/history/{session_id} 获取完整会话历史
```

### 图片生成触发条件

当用户消息包含以下关键词时，AI会自动生成图片：
- "生成图片"
- "画一张"
- "生成图"
- "画图"

---

## 使用示例

### 创建会话
```bash
curl -X POST http://localhost:8000/chat/session \
  -H "Content-Type: application/json" \
  -d '{"user_id": "user123"}'
```

### 发送消息（异步模式）
```bash
# 1. 发送消息，获取 task_id
curl -X POST http://localhost:8000/chat/message \
  -H "Content-Type: application/json" \
  -d '{"session_id": "xxx", "message": "你好，请介绍一下自己"}'

# 返回: {"code": 20000, "taskId": "xxx", "message": "任务已开始处理"}

# 2. 轮询任务状态
curl http://localhost:8000/chat/status/xxx

# 返回: {"code": 20000, "status": "completed", "result": {...}}
```

### 发送消息（带图片，异步模式）
```bash
# 1. 发送消息
curl -X POST http://localhost:8000/chat/message \
  -H "Content-Type: application/json" \
  -d '{"session_id": "xxx", "message": "这张图里有什么?", "images": ["temp/test.png"]}'

# 2. 轮询获取结果
curl http://localhost:8000/chat/status/{task_id}
```

### 请求AI生成图片（异步模式）
```bash
# 1. 发送生成图片的请求
curl -X POST http://localhost:8000/chat/message \
  -H "Content-Type: application/json" \
  -d '{"session_id": "xxx", "message": "帮我画一张风景图"}'

# 2. 轮询获取生成的图片
curl http://localhost:8000/chat/status/{task_id}
```

### 上传文件发送消息（异步模式）
```bash
# 1. 上传文件并发送消息
curl -X POST http://localhost:8000/chat/message_with_file \
  -F "session_id=xxx" \
  -F "message=这张图里有什么?" \
  -F "file=@/path/to/image.png"

# 2. 轮询获取结果
curl http://localhost:8000/chat/status/{task_id}
```

### 获取对话历史
```bash
curl http://localhost:8000/chat/history/xxx
```

### 获取会话列表
```bash
curl http://localhost:8000/chat/sessions?user_id=user123
```

### 删除会话
```bash
curl -X DELETE http://localhost:8000/chat/session/xxx
```

### 专门生成图片
```bash
curl -X POST "http://localhost:8000/chat/generate_image?session_id=xxx&prompt=一只可爱的猫咪"
```