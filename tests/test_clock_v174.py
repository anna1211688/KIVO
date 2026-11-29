"""v1.7.4 回归守卫: 世界时钟 -> 时间天气 (改名/上限 11/大卡片/日历/当地节日)。

节日引擎是纯数据+推算, 用 stub 直接验: 复活节 computus、规则节日
(第 N 个周X)、逐年表 (农历节日)、今日/下一个节日文案、时区->国家映射。
"""
import ast
import copy
import pathlib
import unittest
from datetime import date

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
APP = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "App")


def _clock_stub(lang="Chinese"):
    data_names = {"_CLOCK_TZ_COUNTRY", "_HOL_FIXED", "_HOL_RULES", "_HOL_TABLE"}
    fn_names = {"_easter_sunday", "_holidays_for", "_clock_country", "_holiday_text"}
    body = []
    for node in APP.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in data_names for t in node.targets):
            body.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name in fn_names:
            node = copy.deepcopy(node)
            node.decorator_list = []
            body.append(node)
    ns = {}
    exec(compile(ast.Module(body=body, type_ignores=[]), "<clock>", "exec"), ns)

    class Stub:
        _CLOCK_TZ_COUNTRY = ns["_CLOCK_TZ_COUNTRY"]
        _HOL_FIXED = ns["_HOL_FIXED"]
        _HOL_RULES = ns["_HOL_RULES"]
        _HOL_TABLE = ns["_HOL_TABLE"]
        _easter_sunday = staticmethod(ns["_easter_sunday"])
        _holidays_for = classmethod(ns["_holidays_for"])
        _clock_country = ns["_clock_country"]
        _holiday_text = ns["_holiday_text"]

        def __init__(self):
            self.lang = lang

        def t(self, key, default=""):
            # 英文界面时这两个键在 English.ini 里有正式译文, stub 按 ini 实际值返回
            if lang == "English":
                return {"clk_hol_today": "Holiday today", "clk_hol_next": "Next holiday"}.get(key, default)
            return default

    return Stub()


def _holmap(stub, cc, year):
    return {d: zh for d, zh, _en in stub._holidays_for(cc, year)}


class HolidayEngineTests(unittest.TestCase):
    def setUp(self):
        self.s = _clock_stub()

    def test_easter(self):
        self.assertEqual(self.s._easter_sunday(2026), date(2026, 4, 5))
        self.assertEqual(self.s._easter_sunday(2027), date(2027, 3, 28))

    def test_cn_lunar_table(self):
        m26 = _holmap(self.s, "CN", 2026)
        self.assertEqual(m26[date(2026, 2, 17)], "春节")
        self.assertEqual(m26[date(2026, 9, 25)], "中秋节")
        self.assertEqual(m26[date(2026, 6, 19)], "端午节")
        m27 = _holmap(self.s, "CN", 2027)
        self.assertEqual(m27[date(2027, 2, 6)], "春节")
        self.assertEqual(m27[date(2027, 6, 9)], "端午节")
        self.assertEqual(m27[date(2027, 9, 15)], "中秋节")
        self.assertEqual(m27[date(2027, 4, 5)], "清明节")

    def test_rule_holidays(self):
        us = _holmap(self.s, "US", 2026)
        self.assertEqual(us[date(2026, 11, 26)], "感恩节")   # 11 月第 4 个周四
        self.assertEqual(us[date(2026, 1, 19)], "马丁·路德·金日")
        self.assertEqual(us[date(2026, 5, 25)], "阵亡将士纪念日")  # 5 月最后一个周一
        jp = _holmap(self.s, "JP", 2026)
        self.assertEqual(jp[date(2026, 1, 12)], "成人之日")
        self.assertEqual(jp[date(2026, 7, 20)], "海之日")
        gb = _holmap(self.s, "GB", 2026)
        self.assertEqual(gb[date(2026, 8, 31)], "夏季银行假日")
        br = _holmap(self.s, "BR", 2026)
        self.assertEqual(br[date(2026, 2, 17)], "狂欢节")    # 复活节 -47 天
        self.assertEqual(br[date(2026, 6, 4)], "圣体节")     # 复活节 +60 天

    def test_sg_official_table(self):
        sg = _holmap(self.s, "SG", 2026)
        self.assertEqual(sg[date(2026, 11, 8)], "屠妖节")
        self.assertEqual(sg[date(2026, 3, 21)], "开斋节")
        sg27 = _holmap(self.s, "SG", 2027)
        self.assertEqual(sg27[date(2027, 3, 10)], "开斋节")
        self.assertEqual(sg27[date(2027, 10, 28)], "屠妖节")

    def test_holiday_text_today_and_next(self):
        self.assertEqual(self.s._holiday_text("CN", date(2026, 10, 1)), "今日节日: 国庆节")
        # 2026-11-29 之后 CN 当年节日已过完 -> 跨年取 2027 元旦
        self.assertEqual(self.s._holiday_text("CN", date(2026, 11, 29)), "下一个节日: 元旦 · 1月1日")
        self.assertEqual(self.s._holiday_text("XX", date(2026, 1, 1)), "")
        self.assertEqual(self.s._holiday_text(None, date(2026, 1, 1)), "")

    def test_holiday_text_english(self):
        s = _clock_stub(lang="English")
        self.assertEqual(s._holiday_text("US", date(2026, 7, 4)), "Holiday today: Independence Day")

    def test_tz_country(self):
        self.assertEqual(self.s._clock_country("Asia/Tokyo"), "JP")
        self.assertEqual(self.s._clock_country("America/Los_Angeles"), "US")
        self.assertEqual(self.s._clock_country(None), "CN")  # 本地卡 (中文界面)
        self.assertEqual(_clock_stub(lang="English")._clock_country(None), "US")


class ClockPanelWiringTests(unittest.TestCase):
    def _fn_src(self, name):
        fn = next(n for n in APP.body if isinstance(n, ast.FunctionDef) and n.name == name)
        return ast.get_source_segment(SOURCE, fn)

    def test_city_cap_11(self):
        self.assertIn("[:11]", self._fn_src("_clock_selected"))
        self.assertIn("[:11]", self._fn_src("_clockset_ok"))
        self.assertNotIn("[:15]", SOURCE)
        self.assertIn("/ 11", self._fn_src("_clockset_refresh_cnt"))

    def test_rename(self):
        zh = (ROOT / "Chinese.ini").read_text(encoding="utf-8")
        en = (ROOT / "English.ini").read_text(encoding="utf-8")
        self.assertIn("world_clock=时间天气", zh)
        self.assertIn("world_clock=Time & Weather", en)
        self.assertIn('"world_clock", "时间天气"', SOURCE)

    def test_big_cards_scroll_calendar(self):
        seg = self._fn_src("_build_clock_panel")
        self.assertIn("divmod(idx, 3)", seg)          # 3 列大卡片
        self.assertIn("_clock_scv", seg)              # 滚动区
        self.assertIn("_ui_font(24, True)", seg)      # 时间大字号
        self.assertIn("_clock_hols", seg)             # 节日行收集
        self.assertIn("_cal_render()", seg)           # 日历区
        self.assertIn("displaylines", SOURCE)         # (既有守卫不回退)

    def test_tick_updates_holidays(self):
        seg = self._fn_src("_clock_tick")
        self.assertIn("_holiday_text", seg)
        self.assertIn("_cal_render", seg)


if __name__ == "__main__":
    unittest.main()
