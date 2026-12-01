"""KIVO 设计令牌（集中定义，单一事实来源）。

本模块是对 main.py 中 ``App`` 类现有主题令牌的**纯数据镜像**：
颜色（``UI_*`` / ``THEME_DARK``）、间距（``SP_*``）、圆角（``R_*``）、
字号（``TYPE``）、动效时长（``DUR_*``）与字体栈，色值与现有版本逐字一致，
确保未来接入时零视觉变化。

落地路径：组件与新页面统一引用本模块，main.py 再逐步切换引用，
每一步都跑全量测试（当前基线 496 项）确认行为不变。
"""

# ---- 间距（对应 App.SP_1..SP_6，只使用 4 的倍数）----
SPACING = {
    "sp1": 4,
    "sp2": 8,
    "sp3": 12,
    "sp4": 16,
    "sp5": 24,
    "sp6": 32,
}

# ---- 圆角（对应 App.R_CARD/R_BTN/R_INPUT/R_PILL）----
RADIUS = {
    "card": 16,
    "btn": 10,
    "input": 10,
    "pill": 999,
}

# ---- 字号阶梯 pt（对应 App.TYPE）----
FONT_SIZE = {
    "brand": 20,
    "page": 18,
    "card": 12,
    "body": 10,
    "caption": 9,
    "micro": 8,
}

# ---- 动效时长 ms（对应 App.DUR_FAST/DUR_BASE）----
DURATION = {
    "fast": 120,
    "base": 180,
}

# ---- 字体栈（Windows 用 Microsoft YaHei UI，其他平台用 Noto Sans CJK SC）----
FONT_FAMILY = {
    "win32": "Microsoft YaHei UI",
    "other": "Noto Sans CJK SC",
}

# ---- 标准可点击行高 ----
ROW_HEIGHT = 44

# ---- 浅色模式颜色令牌（对应 App 的 UI_* 类属性，Apple HIG 调色板）----
LIGHT = {
    "UI_BG": "#F5F5F7",
    "UI_SURFACE": "#FFFFFF",
    "UI_BORDER": "#E0E0E0",
    "UI_SEP": "#EDEDF0",
    "UI_BORDER_STRONG": "#C7C7CC",
    "UI_TEXT": "#1D1D1F",
    "UI_TEXT_2": "#3C3C43",
    "UI_MUTED": "#6E6E73",
    "UI_MUTED_2": "#8E8E93",
    "UI_ACCENT": "#007AFF",
    "UI_ACCENT_HOVER": "#0A84FF",
    "UI_ACCENT_PRESS": "#0066CC",
    "UI_ACCENT_TEXT": "#0066CC",
    "UI_ACCENT_TINT": "#E8F1FF",
    "UI_ACCENT_LINE": "#99C2FF",
    "UI_SEL_BG": "#D6E6FF",
    "UI_HEAD_BG": "#F5F5F7",
    "UI_STRIPE": "#FAFAFC",
    "UI_SOFT": "#F0F0F2",
    "UI_DANGER": "#D70015",
    "UI_DANGER_BG": "#FDECEA",
    "UI_DANGER_LINE": "#F0B3AE",
    "UI_DANGER_HOVER": "#FADBD8",
    "UI_DANGER_PRESS": "#F5C6C2",
    "UI_HOVER": "#F0F0F2",
    "UI_PRESS": "#E8E8EC",
    "UI_SUCCESS": "#248A3D",
    "UI_WARNING": "#A15C00",
    "UI_WARNING_BG": "#FFF3DC",
    "UI_SIDE": "#F5F5F7",
    "UI_SIDE_TEXT": "#3C3C43",
    "UI_SIDE_ACTIVE_BG": "#D6E6FF",
    "UI_SIDE_ACTIVE_TEXT": "#007AFF",
}

# ---- 深色模式颜色令牌（对应 App.THEME_DARK，四级表面阶梯）----
DARK = {
    "UI_BG": "#191A1C",
    "UI_SURFACE": "#222326",
    "UI_BORDER": "#333438",
    "UI_SEP": "#2B2C30",
    "UI_BORDER_STRONG": "#45464C",
    "UI_TEXT": "#F5F5F7",
    "UI_TEXT_2": "#A1A1A6",
    "UI_MUTED": "#98989F",
    "UI_MUTED_2": "#7C7C82",
    "UI_ACCENT": "#0A84FF",
    "UI_ACCENT_HOVER": "#5AAEFF",
    "UI_ACCENT_PRESS": "#005BBB",
    "UI_ACCENT_TEXT": "#2997FF",
    "UI_ACCENT_TINT": "#1E3A5F",
    "UI_ACCENT_LINE": "#2A6BB0",
    "UI_SEL_BG": "#1E3A5F",
    "UI_HEAD_BG": "#222326",
    "UI_STRIPE": "#242426",
    "UI_SOFT": "#2C2D31",
    "UI_DANGER": "#FF6961",
    "UI_DANGER_BG": "#3A2226",
    "UI_DANGER_LINE": "#8A332E",
    "UI_DANGER_HOVER": "#4A2A2C",
    "UI_DANGER_PRESS": "#553033",
    "UI_HOVER": "#2E2F34",
    "UI_PRESS": "#38393F",
    "UI_SUCCESS": "#30D158",
    "UI_WARNING": "#FF9F0A",
    "UI_WARNING_BG": "#3D2E10",
    "UI_SIDE": "#161617",
    "UI_SIDE_TEXT": "#EBEBF5",
    "UI_SIDE_ACTIVE_BG": "#1E3A5F",
    "UI_SIDE_ACTIVE_TEXT": "#5AAEFF",
}

COLOR_SCHEMES = {"light": LIGHT, "dark": DARK}

_HEX_RE = __import__("re").compile(r"^#[0-9A-Fa-f]{6}$")


def colors(scheme="light"):
    """返回指定配色方案的颜色字典（浅/深）。"""
    try:
        return COLOR_SCHEMES[scheme]
    except KeyError:
        raise ValueError(f"未知配色方案: {scheme!r}，可选 {sorted(COLOR_SCHEMES)}") from None


def get(name, scheme="light"):
    """按令牌名取颜色，找不到时抛出明确的 KeyError。"""
    table = colors(scheme)
    try:
        return table[name]
    except KeyError:
        raise KeyError(f"配色 {scheme!r} 中不存在令牌 {name!r}") from None


def font_family(platform=None):
    """按运行平台返回界面字体族。"""
    import sys
    platform = platform or sys.platform
    return FONT_FAMILY["win32"] if platform == "win32" else FONT_FAMILY["other"]


def is_hex_color(value):
    """判断值是否为合法的 #RRGGBB 十六进制颜色。"""
    return bool(_HEX_RE.match(value))
