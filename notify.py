"""通知模块（开源占位版）。

原部署里这里接 Gotify 等推送渠道；开源版只提供同名接口的空实现，
面板与 MCP 可正常启动。需要推送时按 status/send_all/gotify_messages
三个函数的签名自行接入你的渠道（凭据放 ~/.panel/ 下 600 权限文件，
不要写进代码）。
"""


def status():
    return {"configured": False, "note": "开源占位实现，未配置推送渠道"}


def send_all(title, message, level="info"):
    return {"ok": False, "error": "未配置推送渠道（见 notify.py）"}


def gotify_messages(limit=20):
    return {"ok": False, "messages": [], "error": "未配置 Gotify（见 notify.py）"}
