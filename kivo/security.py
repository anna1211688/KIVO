"""KIVO 安全工具：敏感信息脱敏。

本模块从 main.py 迁移模块级纯函数 ``_redact_secrets``，逻辑逐字保持一致，
仅依赖标准库 ``re``，不依赖 Tk 或任何第三方库，可在任意平台直接导入测试。

迁移纪律：当前为纯增量阶段，main.py 仍保留其原有定义；待行为测试与
一致性验证通过后，再让 main.py 改为从本模块导入，确保功能零变化。
"""

import re


def _redact_secrets(text, secret=""):
    """把文本里的密钥类内容抹掉再显示/记录 (2026-11-27 GPT 审计 P1-06): 接口报错可能回显请求头、
    谷歌翻译的报错 URL 里直接带着 key, 这些文本会进弹窗和日志, 必须先脱敏。
    审查 P2: 与 _redact_ai_detail 对齐 — 补 AIza/ghp_ 形状与「当前 Key 原文」兜底替换 (secret 给了才替)。"""
    s = str(text or "")
    s = re.sub(r"(?i)bearer\s+[A-Za-z0-9\-._~+/]+={0,2}", "Bearer ***", s)
    s = re.sub(r"(?i)([?&]key=)[^&\s]+", r"\1***", s)
    s = re.sub(r"(?i)((?:api[-_]?key|secret|sign|token)[\"']?\s*[:=]\s*[\"']?)[^\"'\s,}]+", r"\1***", s)
    s = re.sub(r"sk-[A-Za-z0-9\-_]{8,}", "sk-***", s)
    s = re.sub(r"\b(AIza[A-Za-z0-9_\-]{10,}|ghp_[A-Za-z0-9]{12,})", "***", s)
    if secret and len(secret) >= 4:
        s = s.replace(secret, "***")
    return s


def _redact_ai_detail(detail, secret=""):
    """AI 接口报错文案的统一脱敏: 服务端可能在错误体里回显请求头/Key/带 Key 的 URL,
    原样显示或存进记录都会泄密。覆盖 Authorization 整行 / Bearer / api_key 的裸写与
    JSON 带引号写法 / URL 查询参数 / 常见 Key 形状 (sk-…、AIza…、ghp_…), 最后再按
    当前 Key 原文兜底替换。GPT 在 PR #13 的内联版经实测漏了带引号 JSON、URL 参数和
    裸 sk- 三种, 这里一并补齐并收敛成一处实现, 两个调用点共用。"""
    s = str(detail or "")
    s = re.sub(r"(?i)(authorization\s*[:=]\s*)[^\r\n]+", r"\1***", s)
    s = re.sub(r"(?i)(bearer\s+)[^\s,;\"']+", r"\1***", s)
    s = re.sub(r"(?i)((?:api[-_ ]?key|access[-_ ]?token|token)\"?\s*[:=]\s*\"?)"
               r"[^\s,;\"}\]&]+", r"\1***", s)
    s = re.sub(r"(?i)([?&](?:key|api_key|token|access_token)=)[^&\s\"']+", r"\1***", s)
    s = re.sub(r"\b(sk-[A-Za-z0-9_\-]{6,}|AIza[A-Za-z0-9_\-]{10,}|ghp_[A-Za-z0-9]{12,})", "***", s)
    if secret:
        s = s.replace(secret, "***")
    return s
