import json
import os
import time
from pathlib import Path

from kivy.app import App
from kivy.clock import Clock, mainthread
from kivy.core.text import Label as CoreLabel
from kivy.core.window import Window
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.screenmanager import FadeTransition, Screen, ScreenManager
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.utils import platform

GAME_PACKAGE = "com.tencent.ig"
GAME_FILES_URL = "https://example.com"
ACCESS_CODE = "GILO-VIP"
MAX_ATTEMPTS = 3
LOCKOUT_SECONDS = 300

UI_TEXT = {
    "welcome_title": "WELCOME TO GILO VIP",
    "welcome_sub": "Loading VIP loader...",
    "timer_ready": "COOLDOWN: READY",
    "timer_lock": "COOLDOWN: {mm:02d}:{ss:02d}",
    "pass_hint": "Password",
    "eye_show": "EYE",
    "eye_hide": "HIDE",
    "login_btn": "LOGIN",
    "wrong_pass": "Invalid password ({left} tries left)",
    "locked_msg": "Locked. Wait {sec}s",
    "toggle_on": "ACTIVATED",
    "toggle_off": "DEACTIVATED",
    "activate_hint": "Tap here to activate",
    "panel_welcome": "WELCOME",
    "game_title": "PUBG MOBILE",
    "game_sub": "GLOBAL VERSION",
    "launch_btn": "LAUNCH GAME",
    "files_btn": "DOWNLOAD GAME FILES",
    "settings_title": "LANGUAGE SETTINGS",
    "lang_en": "English",
    "lang_ar": "العربية",
    "launching": "Launching PUBG Mobile...",
    "not_installed": "Game not found; Play Store opened.",
    "android_only": "Android only.",
    "activity_err": "Failed to launch com.tencent.ig.",
    "files_msg": "Opening game files...",
    "hook_on_toast": "Activation hook: ON",
    "hook_off_toast": "Activation hook: OFF",
}


def shape_arabic(text: str) -> str:
    if not text:
        return text
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display

        reshaped = arabic_reshaper.reshape(text)
        return get_display(reshaped)
    except Exception:
        return text


def _can_render_font(font_path: str) -> bool:
    try:
        p = Path(font_path)
        if not p.exists() or p.stat().st_size <= 0:
            return False
        lbl = CoreLabel(text="GILO", font_name=str(p), font_size=20)
        lbl.refresh()
        return lbl.texture is not None
    except Exception:
        return False


def resolve_arabic_font() -> str | None:
    candidates = [
        "assets/fonts/AL-Mohanad.ttf",
        "assets/fonts/Cairo-Regular.ttf",
        "assets/fonts/NotoNaskhArabic-Regular.ttf",
        "/system/fonts/NotoSansArabic-Regular.ttf",
        "/system/fonts/NotoSansArabic-UI-Regular.ttf",
        "/system/fonts/DroidSansArabic.ttf",
    ]
    for path in candidates:
        if _can_render_font(path):
            return path
    return None


@mainthread
def _toast(message: str) -> None:
    if platform == "android":
        try:
            from jnius import autoclass

            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Toast = autoclass("android.widget.Toast")
            String = autoclass("java.lang.String")
            activity = PythonActivity.mActivity
            Toast.makeText(activity, String(message), Toast.LENGTH_SHORT).show()
            return
        except Exception:
            pass
    print(f"[TOAST] {message}")


def _open_url_android(url: str) -> bool:
    if platform == "android":
        try:
            from jnius import autoclass

            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            intent = Intent(Intent.ACTION_VIEW, Uri.parse(url))
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            PythonActivity.mActivity.startActivity(intent)
            return True
        except Exception:
            return False
    return False


def launch_pubg_mobile() -> None:
    if platform != "android":
        _toast(UI_TEXT["android_only"])
        return
    try:
        from jnius import autoclass

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")

        activity = PythonActivity.mActivity
        pm = activity.getPackageManager()
        launch_intent = pm.getLaunchIntentForPackage(GAME_PACKAGE)

        if launch_intent is not None:
            launch_intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            _toast(UI_TEXT["launching"])
            activity.startActivity(launch_intent)
            return

        _toast(UI_TEXT["not_installed"])
        market_intent = Intent(Intent.ACTION_VIEW, Uri.parse(f"market://details?id={GAME_PACKAGE}"))
        market_intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        try:
            activity.startActivity(market_intent)
        except Exception:
            _open_url_android(f"https://play.google.com/store/apps/details?id={GAME_PACKAGE}")
    except Exception:
        _toast(UI_TEXT["activity_err"])


class TimerBox(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "horizontal"
        self.size_hint = (0.86, None)
        self.height = dp(48)
        self.padding = (dp(12), dp(6))
        with self.canvas.before:
            Color(0.06, 0.09, 0.16, 0.88)
            self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)])
            Color(0.95, 0.76, 0.25, 0.9)
            self._border = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(10)), width=1.2)
        self.bind(pos=self._sync, size=self._sync)

        self.label = Label(
            text=UI_TEXT["timer_ready"],
            font_size=dp(15),
            bold=True,
            color=(1, 0.86, 0.35, 1),
        )
        self.add_widget(self.label)

    def _sync(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size
        self._border.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(10))


class PillButton(Button):
    def __init__(self, fill_rgba=(0.95, 0.76, 0.25, 1), text_rgba=(0.05, 0.07, 0.12, 1), **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.color = text_rgba
        self._fill = list(fill_rgba)
        with self.canvas.before:
            self._col = Color(*self._fill)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self.height * 0.5 if self.height else dp(24)])
        self.bind(pos=self._sync, size=self._sync)

    def set_fill(self, rgba):
        self._fill = list(rgba)
        self._col.rgba = self._fill

    def _sync(self, *_):
        r = min(self.height * 0.5, self.width * 0.5)
        self._rect.pos = self.pos
        self._rect.size = self.size
        self._rect.radius = [r]


class GoldCornerPanel(FloatLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        corner_sz = dp(16)
        with self.canvas.before:
            Color(1, 1, 1, 0.22)
            self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)])
            Color(1, 1, 1, 0.75)
            self._frame = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(14)), width=1.2)
            Color(0.95, 0.76, 0.25, 1)
            self._c_bl = Rectangle(pos=self.pos, size=(corner_sz, corner_sz))
            self._c_br = Rectangle(pos=self.pos, size=(corner_sz, corner_sz))
            self._c_tl = Rectangle(pos=self.pos, size=(corner_sz, corner_sz))
            self._c_tr = Rectangle(pos=self.pos, size=(corner_sz, corner_sz))
        self._corner_sz = corner_sz
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_):
        s = self._corner_sz
        self._bg.pos = self.pos
        self._bg.size = self.size
        self._frame.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(14))
        self._c_bl.pos = (self.x, self.y)
        self._c_br.pos = (self.right - s, self.y)
        self._c_tl.pos = (self.x, self.top - s)
        self._c_tr.pos = (self.right - s, self.top - s)


class SplashWelcomeScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = FloatLayout()
        bg = "assets/space_bg.jpg" if Path("assets/space_bg.jpg").exists() else "assets/app_icon.png"
        root.add_widget(Image(source=bg, allow_stretch=True, keep_ratio=False, size_hint=(1, 1)))

        box = BoxLayout(
            orientation="vertical",
            size_hint=(0.88, None),
            height=dp(120),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
            spacing=dp(6),
        )
        box.add_widget(Label(text=UI_TEXT["welcome_title"], font_size=dp(26), bold=True, color=(1, 0.86, 0.35, 1)))
        box.add_widget(Label(text=UI_TEXT["welcome_sub"], font_size=dp(15), color=(1, 1, 1, 0.95)))
        root.add_widget(box)
        self.add_widget(root)
        self._timer = None

    def on_enter(self):
        if self._timer:
            self._timer.cancel()
        self._timer = Clock.schedule_once(self._next, 2.5)

    def _next(self, *_):
        if self.manager:
            self.manager.current = "login"


class LoginScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = FloatLayout()
        bg = "assets/space_bg.jpg" if Path("assets/space_bg.jpg").exists() else "assets/app_icon.png"
        root.add_widget(Image(source=bg, allow_stretch=True, keep_ratio=False, size_hint=(1, 1)))

        # مستطيل العداد التنازلي في الأعلى
        self.timer_box = TimerBox(pos_hint={"center_x": 0.5, "top": 0.93})
        root.add_widget(self.timer_box)

        # منتصف الشاشة: مستطيل كلمة المرور + عين داخل نفس المستطيل
        pass_wrap = BoxLayout(
            orientation="horizontal",
            size_hint=(0.86, None),
            height=dp(54),
            pos_hint={"center_x": 0.5, "center_y": 0.54},
            padding=(dp(12), dp(4)),
            spacing=dp(6),
        )
        with pass_wrap.canvas.before:
            Color(0.08, 0.11, 0.18, 0.92)
            self._p_bg = RoundedRectangle(pos=pass_wrap.pos, size=pass_wrap.size, radius=[dp(10)])
            Color(0.95, 0.76, 0.25, 0.95)
            self._p_br = Line(rounded_rectangle=(pass_wrap.x, pass_wrap.y, pass_wrap.width, pass_wrap.height, dp(10)), width=1.3)
        pass_wrap.bind(pos=self._sync_pass, size=self._sync_pass)

        self.pass_input = TextInput(
            hint_text=UI_TEXT["pass_hint"],
            hint_text_color=(0.75, 0.78, 0.85, 0.55),
            password=True,
            password_mask="*",
            multiline=False,
            background_color=(0, 0, 0, 0),
            foreground_color=(1, 1, 1, 1),
            cursor_color=(1, 0.85, 0.3, 1),
            font_size=dp(17),
            valign="middle",
        )
        self.eye_btn = Button(
            text=UI_TEXT["eye_show"],
            size_hint_x=None,
            width=dp(64),
            background_normal="",
            background_color=(0.95, 0.76, 0.25, 0.18),
            color=(1, 0.86, 0.35, 1),
            font_size=dp(13),
            bold=True,
        )
        self.eye_btn.bind(on_release=self.toggle_eye)
        pass_wrap.add_widget(self.pass_input)
        pass_wrap.add_widget(self.eye_btn)
        root.add_widget(pass_wrap)

        # مستطيل أصغر أسفل كلمة المرور لتسجيل الدخول
        self.login_btn = PillButton(
            text=UI_TEXT["login_btn"],
            size_hint=(0.56, None),
            height=dp(48),
            pos_hint={"center_x": 0.5, "center_y": 0.42},
            font_size=dp(16),
            bold=True,
        )
        self.login_btn.bind(on_release=self.verify_password)
        root.add_widget(self.login_btn)

        self.status_lbl = Label(
            text="",
            size_hint=(0.9, None),
            height=dp(32),
            pos_hint={"center_x": 0.5, "center_y": 0.33},
            font_size=dp(14),
            color=(1, 0.45, 0.4, 1),
        )
        root.add_widget(self.status_lbl)

        self.add_widget(root)
        Clock.schedule_interval(self.tick, 1)

    def _sync_pass(self, inst, *_):
        self._p_bg.pos = inst.pos
        self._p_bg.size = inst.size
        self._p_br.rounded_rectangle = (inst.x, inst.y, inst.width, inst.height, dp(10))

    def toggle_eye(self, *_):
        self.pass_input.password = not self.pass_input.password
        self.eye_btn.text = UI_TEXT["eye_show"] if self.pass_input.password else UI_TEXT["eye_hide"]

    def verify_password(self, *_):
        app = App.get_running_app()
        now = time.time()
        lock_until = float(app.state.get("lock_until", 0))
        if now < lock_until:
            self.tick()
            return

        if self.pass_input.text.strip() == ACCESS_CODE:
            app.state["failed_attempts"] = 0
            app.state["lock_until"] = 0
            app.save_state()
            self.pass_input.text = ""
            self.status_lbl.text = ""
            self.manager.current = "main"
        else:
            attempts = int(app.state.get("failed_attempts", 0)) + 1
            if attempts >= MAX_ATTEMPTS:
                app.state["failed_attempts"] = 0
                app.state["lock_until"] = now + LOCKOUT_SECONDS
            else:
                app.state["failed_attempts"] = attempts
            app.save_state()
            self.tick()

    def tick(self, *_):
        app = App.get_running_app()
        if not app:
            return
        rem = int(float(app.state.get("lock_until", 0)) - time.time())
        if rem > 0:
            mm, ss = divmod(rem, 60)
            self.timer_box.label.text = UI_TEXT["timer_lock"].format(mm=mm, ss=ss)
            self.login_btn.disabled = True
            self.status_lbl.text = UI_TEXT["locked_msg"].format(sec=rem)
        else:
            self.timer_box.label.text = UI_TEXT["timer_ready"]
            self.login_btn.disabled = False
            left = MAX_ATTEMPTS - int(app.state.get("failed_attempts", 0))
            self.status_lbl.text = "" if left == MAX_ATTEMPTS else UI_TEXT["wrong_pass"].format(left=left)


class MainVipScreen(Screen):
    def __init__(self, arabic_font: str | None, **kwargs):
        super().__init__(**kwargs)
        self.arabic_font = arabic_font
        root = FloatLayout()

        bg = "assets/space_bg.jpg" if Path("assets/space_bg.jpg").exists() else "assets/app_icon.png"
        root.add_widget(Image(source=bg, allow_stretch=True, keep_ratio=False, size_hint=(1, 1)))

        # أيقونة الإعدادات في أعلى الشاشة
        self.settings_btn = PillButton(
            text="SETTINGS",
            fill_rgba=(0.12, 0.16, 0.26, 0.92),
            text_rgba=(1, 0.86, 0.35, 1),
            size_hint=(None, None),
            size=(dp(112), dp(40)),
            pos_hint={"right": 0.94, "top": 0.96},
            font_size=dp(13),
            bold=True,
        )
        self.settings_btn.bind(on_release=self.open_settings)
        root.add_widget(self.settings_btn)

        # صندوق الزمن نفسه
        self.timer_box = TimerBox(pos_hint={"center_x": 0.5, "top": 0.88})
        root.add_widget(self.timer_box)

        # زر التفعيل (أخضر/أحمر) وبجواره عبارة للتفعيل اضغط هنا
        hook_row = BoxLayout(
            orientation="horizontal",
            size_hint=(0.88, None),
            height=dp(46),
            pos_hint={"center_x": 0.5, "top": 0.78},
            spacing=dp(10),
        )
        self.hook_btn = PillButton(
            text=UI_TEXT["toggle_off"],
            fill_rgba=(0.82, 0.16, 0.18, 1),
            text_rgba=(1, 1, 1, 1),
            size_hint_x=0.45,
            font_size=dp(13),
            bold=True,
        )
        self.hook_btn.bind(on_release=self.toggle_hook)
        self.hook_hint_lbl = Label(
            text=UI_TEXT["activate_hint"],
            font_size=dp(13),
            bold=True,
            color=(1, 0.92, 0.65, 1),
            halign="left",
            valign="middle",
        )
        self.hook_hint_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        hook_row.add_widget(self.hook_btn)
        hook_row.add_widget(self.hook_hint_lbl)
        root.add_widget(hook_row)

        # عبارة ترحيب فوق المستطيل الأبيض الشفاف
        self.panel_welcome_lbl = Label(
            text=UI_TEXT["panel_welcome"],
            size_hint=(0.88, None),
            height=dp(36),
            pos_hint={"center_x": 0.5, "center_y": 0.64},
            font_size=dp(21),
            bold=True,
            color=(1, 0.86, 0.35, 1),
        )
        root.add_widget(self.panel_welcome_lbl)

        # مستطيل أبيض شفاف بزوايا ذهبية صغيرة
        panel = GoldCornerPanel(
            size_hint=(0.88, None),
            height=dp(330),
            pos_hint={"center_x": 0.5, "center_y": 0.40},
        )
        inner = BoxLayout(
            orientation="vertical",
            padding=dp(18),
            spacing=dp(16),
            size_hint=(1, 1),
        )

        game_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(84), spacing=dp(14))
        icon_path = "assets/pubg_global.png" if Path("assets/pubg_global.png").exists() else "assets/app_icon.png"
        game_row.add_widget(Image(source=icon_path, size_hint_x=None, width=dp(84), allow_stretch=True))

        names = BoxLayout(orientation="vertical", spacing=dp(4))
        names.add_widget(Label(text=UI_TEXT["game_title"], font_size=dp(20), bold=True, color=(0.06, 0.08, 0.14, 1), halign="left", valign="middle"))
        names.add_widget(Label(text=UI_TEXT["game_sub"], font_size=dp(14), bold=True, color=(0.35, 0.25, 0.04, 1), halign="left", valign="middle"))
        for lbl in names.children:
            lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        game_row.add_widget(names)
        inner.add_widget(game_row)

        inner.add_widget(Widget(size_hint_y=None, height=dp(6)))

        self.launch_btn = PillButton(
            text=UI_TEXT["launch_btn"],
            fill_rgba=(0.12, 0.55, 0.26, 1),
            text_rgba=(1, 1, 1, 1),
            size_hint_y=None,
            height=dp(56),
            font_size=dp(16),
            bold=True,
        )
        self.launch_btn.bind(on_release=lambda *_: launch_pubg_mobile())
        inner.add_widget(self.launch_btn)

        self.files_btn = PillButton(
            text=UI_TEXT["files_btn"],
            fill_rgba=(0.95, 0.76, 0.25, 1),
            text_rgba=(0.06, 0.08, 0.14, 1),
            size_hint_y=None,
            height=dp(54),
            font_size=dp(15),
            bold=True,
        )
        self.files_btn.bind(on_release=self.open_files)
        inner.add_widget(self.files_btn)

        panel.add_widget(inner)
        root.add_widget(panel)

        self.add_widget(root)
        Clock.schedule_interval(self.sync_state, 1)

    def on_enter(self):
        self.sync_state()

    def toggle_hook(self, *_):
        app = App.get_running_app()
        enabled = not bool(app.state.get("hook_enabled", False))
        app.state["hook_enabled"] = enabled
        app.save_state()
        _toast(UI_TEXT["hook_on_toast"] if enabled else UI_TEXT["hook_off_toast"])
        self.sync_state()

    def open_files(self, *_):
        _toast(UI_TEXT["files_msg"])
        if platform == "android":
            _open_url_android(GAME_FILES_URL)

    def open_settings(self, *_):
        app = App.get_running_app()
        modal = ModalView(size_hint=(0.8, None), height=dp(230), background_color=(0, 0, 0, 0.55))
        box = BoxLayout(orientation="vertical", padding=dp(18), spacing=dp(12))
        with box.canvas.before:
            Color(0.08, 0.11, 0.18, 0.98)
            rect = RoundedRectangle(pos=box.pos, size=box.size, radius=[dp(14)])
        box.bind(pos=lambda i, v: setattr(rect, "pos", i.pos), size=lambda i, v: setattr(rect, "size", i.size))

        font_kw = {"font_name": self.arabic_font} if self.arabic_font else {}
        box.add_widget(Label(text=UI_TEXT["settings_title"], font_size=dp(17), bold=True, color=(1, 0.86, 0.35, 1)))

        btn_en = PillButton(text=UI_TEXT["lang_en"], size_hint_y=None, height=dp(46), font_size=dp(15), bold=True)
        btn_ar = PillButton(
            text=shape_arabic(UI_TEXT["lang_ar"]),
            size_hint_y=None,
            height=dp(46),
            font_size=dp(16),
            bold=True,
            **font_kw,
        )

        def _set_lang(code):
            app.state["lang"] = code
            app.save_state()
            modal.dismiss()
            _toast(f"Language: {code.upper()}")

        btn_en.bind(on_release=lambda *_: _set_lang("en"))
        btn_ar.bind(on_release=lambda *_: _set_lang("ar"))
        box.add_widget(btn_en)
        box.add_widget(btn_ar)
        modal.add_widget(box)
        modal.open()

    def sync_state(self, *_):
        app = App.get_running_app()
        if not app:
            return
        rem = int(float(app.state.get("lock_until", 0)) - time.time())
        if rem > 0:
            mm, ss = divmod(rem, 60)
            self.timer_box.label.text = UI_TEXT["timer_lock"].format(mm=mm, ss=ss)
        else:
            self.timer_box.label.text = UI_TEXT["timer_ready"]

        hook_on = bool(app.state.get("hook_enabled", False))
        if hook_on:
            self.hook_btn.set_fill((0.12, 0.65, 0.28, 1))
            self.hook_btn.text = UI_TEXT["toggle_on"]
        else:
            self.hook_btn.set_fill((0.82, 0.16, 0.18, 1))
            self.hook_btn.text = UI_TEXT["toggle_off"]


class GiloVipApp(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.state = {"lang": "en", "failed_attempts": 0, "lock_until": 0, "hook_enabled": False}

    def _state_file(self) -> Path:
        base = Path(self.user_data_dir)
        base.mkdir(parents=True, exist_ok=True)
        return base / "gilo_state.json"

    def load_state(self) -> None:
        try:
            p = self._state_file()
            if p.exists():
                data = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    self.state.update(data)
        except Exception:
            pass

    def save_state(self) -> None:
        try:
            self._state_file().write_text(json.dumps(self.state), encoding="utf-8")
        except Exception:
            pass

    def build(self):
        self.load_state()
        try:
            Window.clearcolor = (0.02, 0.03, 0.07, 1)
        except Exception:
            pass
        arabic_font = resolve_arabic_font()
        sm = ScreenManager(transition=FadeTransition(duration=0.25))
        sm.add_widget(SplashWelcomeScreen(name="splash"))
        sm.add_widget(LoginScreen(name="login"))
        sm.add_widget(MainVipScreen(arabic_font=arabic_font, name="main"))
        sm.current = "splash"
        return sm


if __name__ == "__main__":
    os.environ.setdefault("KIVY_NO_ARGS", "1")
    GiloVipApp().run()
