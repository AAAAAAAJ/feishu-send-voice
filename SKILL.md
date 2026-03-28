---
name: feishu-send-voice
description: 发送语音消息到飞书，支持 TTS 生成音频、ffmpeg 转码为 opus 格式、飞书 API 上传文件和发送语音消息。支持单聊和群聊。
metadata:
  openclaw:
    emoji: "🎤"
    requires:
      bins: ["ffmpeg"]
      config: ["~/.config/feishu-send-voice/config.json"]
---

# 飞书发语音 Skill

## 功能概述
这个 skill 可以让你直接通过 OpenClaw 发送语音消息到飞书，支持单聊和群聊。

**整体流程：**
1. TTS 生成音频 → 使用 OpenClaw 内置的 tts 工具
2. ffmpeg 转 opus → 飞书语音只支持 opus 格式
3. 上传到飞书 → 获取 file_key
4. 发送语音消息 → 调用飞书 API 发送

## 安装与配置

### 前置要求
- **ffmpeg**：用于音频转码
  - macOS: `brew install ffmpeg`
  - Linux: `apt install ffmpeg` 或 `yum install ffmpeg`
  - Windows: 下载并安装 ffmpeg
- **飞书机器人权限**：需要 `im:resource` 权限
- **tenant_access_token**：上传接口需要 tenant_access_token（不能用 user token）

### 配置文件
创建配置文件 `~/.config/feishu-send-voice/config.json`：

```json
{
  "feishu": {
    "app_id": "cli_xxx",
    "app_secret": "xxx",
    "default_receive_id": "ou_xxx",
    "default_receive_id_type": "open_id"
  }
}
```

## 使用方式

### 基本使用
```bash
/feishu-send-voice "你好，这是一条语音消息"
```

### 指定接收者
```bash
/feishu-send-voice --text "你好" --receive-id "ou_xxx" --receive-id-type "open_id"
```

### 发送到群聊
```bash
/feishu-send-voice --text "大家好" --receive-id "oc_xxx" --receive-id-type "chat_id"
```

### 从已有音频文件发送
```bash
/feishu-send-voice --file "path/to/audio.mp3"
```

## 参数说明

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `--text` | string | 否 | 要转换为语音的文本 |
| `--file` | string | 否 | 已有音频文件路径（mp3/wav 等） |
| `--receive-id` | string | 否 | 接收者 ID（open_id 或 chat_id） |
| `--receive-id-type` | string | 否 | 接收者类型：`open_id`（单聊）或 `chat_id`（群聊） |

## 工作流程详解

### 第1步：TTS 生成音频
使用 OpenClaw 内置的 tts 工具：
```python
from openclaw import tts

mp3_path = tts(text="要说的话", channel="feishu")
```

### 第2步：ffmpeg 转 opus
飞书语音只支持 opus 格式：
```bash
ffmpeg -y -i voice.mp3 -c:a libopus -b:a 32k output.opus
```

### 第3步：上传到飞书
获取 tenant_access_token 并上传文件：
```python
import requests

# 获取 tenant_access_token
token_url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
token_response = requests.post(token_url, json={
    "app_id": "cli_xxx",
    "app_secret": "xxx"
})
tenant_token = token_response.json()["tenant_access_token"]

# 上传文件
upload_url = "https://open.feishu.cn/open-apis/im/v1/files"
files = {"file": open("output.opus", "rb")}
data = {
    "file_type": "opus",
    "file_name": "voice.opus",
    "duration": 10  # 秒数
}
headers = {"Authorization": f"Bearer {tenant_token}"}
upload_response = requests.post(upload_url, files=files, data=data, headers=headers)
file_key = upload_response.json()["data"]["file_key"]
```

### 第4步：发送语音消息
```python
send_url = "https://open.feishu.cn/open-apis/im/v1/messages"
params = {"receive_id_type": "open_id"}  # 或 "chat_id"
data = {
    "receive_id": "ou_xxx",
    "msg_type": "audio",
    "content": json.dumps({"file_key": file_key})
}
headers = {"Authorization": f"Bearer {tenant_token}"}
requests.post(send_url, params=params, json=data, headers=headers)
```

## 注意事项
1. **上传接口只支持 tenant_access_token**：user token 会报错
2. **必须 opus 格式**：mp3 等其他格式不行
3. **机器人需要 im:resource 权限**：在飞书开放平台配置
4. **duration 参数是秒数整数**：必须是整数

## 故障排除
- **ffmpeg not found**：安装 ffmpeg
- **权限错误**：检查飞书机器人是否有 `im:resource` 权限
- **token 错误**：确认使用的是 tenant_access_token，不是 user token
- **格式错误**：确认音频已转换为 opus 格式

