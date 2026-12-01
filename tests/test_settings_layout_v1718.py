"""v1.7.18 系统设置排版守卫: 通用卡 / 开关 2x2 / 说明折行自适应 / ini 键同集。"""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = (ROOT / "main.py").read_text(encoding="utf-8")


class TestSettingsLayout(unittest.TestCase):
    def test_general_section(self):
        self.assertIn('gfrm = self._set_section(frm, self.t("set_general_frame"', SRC)
        self.assertIn('ttk.Checkbutton(gfrm, style="Switch.TCheckbutton", text=self.t("autorun"', SRC)

    def test_translate_toggles_2x2(self):
        self.assertIn('trow2 = ttk.Frame(tfrm); trow2.grid(row=7', SRC)
        self.assertIn('ttk.Checkbutton(trow2, style="Switch.TCheckbutton", text=self.t("tt_copy_on"', SRC)
        self.assertIn('ttk.Checkbutton(trow2, style="Switch.TCheckbutton", text=self.t("tt_copy_auto"', SRC)

    def test_notes_resize_hook(self):
        self.assertIn('def _settings_notes_resize(self, width):', SRC)
        self.assertIn('self._settings_notes_resize(e.width)', SRC)

    def test_ini_key_both_languages(self):
        zh = (ROOT / "Chinese.ini").read_text(encoding="utf-8")
        en = (ROOT / "English.ini").read_text(encoding="utf-8")
        self.assertIn("set_general_frame=通用", zh)
        self.assertIn("set_general_frame=General", en)


if __name__ == "__main__":
    unittest.main()
