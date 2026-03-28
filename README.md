
# feishu-send-voice

发送语音消息到飞书的 OpenClaw Skill。

## 功能

- 使用 OpenClaw 内置 TTS 生成音频
- 使用 ffmpeg 将音频转换为飞书支持的 opus 格式
- 上传音频文件到飞书
- 发送语音消息到飞书单聊或群聊

## 安装

### 前置要求

- ffmpeg：用于音频转码
  - macOS: `brew install ffmpeg`
  - Linux: `apt install ffmpeg` 或 `yum install ffmpeg`
- 飞书机器人权限：需要 `im:resource` 权限
- tenant_access_token：上传接口需要 tenant_access_token（不能用 user token）

### 配置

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

## 使用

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

## 注意事项

1. 上传接口只支持 tenant_access_token，user token 会报错
2. 必须 opus 格式，mp3 不行
3. 机器人需要 im:resource 权限
4. duration 参数是秒数整数

## 许可证

MIT License

