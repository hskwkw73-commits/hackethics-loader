import json
import os
import time
from pathlib import Path

from kivy.app import App
from kivy.clock import Clock, mainthread
from kivy.core.text import Label as CoreLabel
from kivy.core.window import Window
from kivy.graphics import Color, Line, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.screenmanager import FadeTransition, Screen, ScreenManager
from kivy.uix.textinput import TextInput
from kivy.uix.togglebutton import ToggleButton
from kivy.utils import platform

GAME_PACKAGE = "com.tencent.ig"
GAME_FILES_URL = "https://example.com"
ACCESS_CODE = "GILO-VIP"
MAX_ATTEMPTS = 3
LOCKOUT_SECONDS = 300

STRINGS = {
    "en": {
        "welcome_title": "WELCOME TO GILO VIP",
        "welcome_sub": "Preparing PUBG Mobile loader...",
        "login_title": "GILO VIP LOGIN",
        "password_hint": "Enter VIP Key",
        "show_pass": "Show",
        "hide_pass": "Hide",
        "unlock": "UNLOCK",
        "locked": "Locked. Wait {sec}s",
        "wrong_key": "Invalid key ({left} left)",
        "main_title": "GILO VIP PANEL",
        "game_name": "PUBG MOBILE GLOBAL",
        "play_now": "Play Now",
        "game_files": "Game Files",
        "lang_btn": "العربية",
        "launching": "Launching PUBG Mobile...",
        "not_installed": "Game not found; Play Store opened.",
        "android_only": "Launching is supported on Android only.",
        "activity_err": "Could not launch activity (com.tencent.ig).",
        "files_opened": "Opening game files link...",
        "activation_hook_on": "Activation hook: ON",
        "activation_hook_off": "Activation hook: OFF",
    },
    "ar": {
        "welcome_title": "مرحباً بك في GILO VIP",
        "welcome_sub": "جاري تجهيز واجهة ببجي موبايل...",
        "login_title": "دخول GILO VIP",
        "password_hint": "أدخل رمز الدخول",
        "show_pass": "إظهار",
        "hide_pass": "إخفاء",
        "unlock": "دخول",
        "locked": "مقفل. انتظر {sec} ثانية",
        "wrong_key": "رمز غير صحيح (المتبقي {left})",
        "main_title": "لوحة GILO VIP",
        "game_name": "ببجي موبايل العالمية",
        "play_now": "العب الآن",
        "game_files": "ملفات اللعبة",
        "lang_btn": "English",
        "launching": "جاري فتح ببجي موبايل العالمية...",
        "not_installed": "اللعبة غير ظاهرة؛ تم فتح المتجر.",
        "android_only": "تشغيل اللعبة متاح على أندرويد فقط.",
        "activity_err": "تعذر العثور على نشاط التشغيل (com.tencent.ig).",
        "files_opened": "جاري فتح رابط ملفات اللعبة...",
        "activation_hook_on": "ربط ملف التفعيل: مفعل",
        "activation_hook_off": "ربط ملف التفعيل: متوقف",
    },
}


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
        "/system/fonts/Roboto-Regular.ttf",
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


def launch_pubg_mobile(app_instance) -> None:
    lang = app_instance.state.get("lang", "ar")
    s = STRINGS.get(lang, STRINGS["ar"])

    if platform != "android":
        _toast(s["android_only"])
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
            _toast(s["launching"])
            activity.startActivity(launch_intent)
            return

        _toast(s["not_installed"])
        market_intent = Intent(
            Intent.ACTION_VIEW,
            Uri.parse(f"market://details?id={GAME_PACKAGE}"),
        )
        market_intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        try:
            activity.startActivity(market_intent)
        except Exception:
            _open_url_android(f"https://play.google.com/store/apps/details?id={GAME_PACKAGE}")
    except Exception:
        _toast(s["activity_err"])


class GoldCard(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.padding = dp(18)
        self.spacing = dp(12)
        with self.canvas.before:
            Color(0.06, 0.08, 0.14, 0.88)
            self._bg = Rectangle(pos=self.pos, size=self.size)
            Color(0.95, 0.76, 0.25, 0.95)
            self._border = Line(rectangle=(self.x, self.y, self.width, self.height), width=1.4)
        self.bind(pos=self._update_canvas, size=self._update_canvas)

    def _update_canvas(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size
        self._border.rectangle = (self.x, self.y, self.width, self.height)


class SplashWelcomeScreen(Screen):
    def __init__(self, font_name, **kwargs):
        super().__init__(**kwargs)
        root = FloatLayout()

        bg_path = "assets/space_bg.jpg" if Path("assets/space_bg.jpg").exists() else "assets/app_icon.png"
        bg = Image(
            source=bg_path,
            allow_stretch=True,
            keep_ratio=False,
            size_hint=(1, 1),
            pos_hint={"x": 0, "y": 0},
        )
        root.add_widget(bg)

        overlay = BoxLayout(
            orientation="vertical",
            size_hint=(0.9, None),
            height=dp(130),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
            spacing=dp(8),
        )
        with overlay.canvas.before:
            Color(0.02, 0.03, 0.07, 0.62)
            self._rect = Rectangle(pos=overlay.pos, size=overlay.size)
        overlay.bind(pos=self._sync_rect, size=self._sync_rect)

        kw = {"font_name": font_name} if font_name else {}
        self.title_lbl = Label(
            text="",
            font_size=dp(26),
            bold=True,
            color=(1, 0.86, 0.35, 1),
            **kw,
        )
        self.sub_lbl = Label(
            text="",
            font_size=dp(15),
            color=(0.95, 0.96, 1, 1),
            **kw,
        )
        overlay.add_widget(self.title_lbl)
        overlay.add_widget(self.sub_lbl)
        root.add_widget(overlay)
        self.add_widget(root)
        self._timer = None

    def _sync_rect(self, instance, *_):
        self._rect.pos = instance.pos
        self._rect.size = instance.size

    def on_enter(self):
        app = App.get_running_app()
        s = STRINGS.get(app.state.get("lang", "ar"), STRINGS["ar"])
        self.title_lbl.text = s["welcome_title"]
        self.sub_lbl.text = s["welcome_sub"]
        if self._timer:
            self._timer.cancel()
        self._timer = Clock.schedule_once(self._go_login, 2.5)

    def _go_login(self, *_):
        if self.manager:
            self.manager.current = "login"


class LoginScreen(Screen):
    def __init__(self, font_name, **kwargs):
        super().__init__(**kwargs)
        self.font_name = font_name
        root = FloatLayout()

        bg_path = "assets/space_bg.jpg" if Path("assets/space_bg.jpg").exists() else "assets/app_icon.png"
        root.add_widget(Image(source=bg_path, allow_stretch=True, keep_ratio=False))

        card = GoldCard(size_hint=(0.88, None), height=dp(310), pos_hint={"center_x": 0.5, "center_y": 0.5})
        kw = {"font_name": font_name} if font_name else {}

        self.title_lbl = Label(text="", font_size=dp(22), bold=True, color=(1, 0.85, 0.3, 1), **kw)
        card.add_widget(self.title_lbl)

        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        self.pass_input = TextInput(password=True, multiline=False, **kw)
        self.eye_btn = Button(text="", size_hint_x=0.3, **kw)
        self.eye_btn.bind(on_release=self.toggle_eye)
        row.add_widget(self.pass_input)
        row.add_widget(self.eye_btn)
        card.add_widget(row)

        self.unlock_btn = Button(text="", size_hint_y=None, height=dp(50), **kw)
        self.unlock_btn.bind(on_release=self.verify_key)
        card.add_widget(self.unlock_btn)

        self.status_lbl = Label(text="", font_size=dp(14), color=(1, 0.55, 0.45, 1), **kw)
        card.add_widget(self.status_lbl)

        root.add_widget(card)
        self.add_widget(root)
        Clock.schedule_interval(self.refresh_ui, 1)

    def toggle_eye(self, *_):
        self.pass_input.password = not self.pass_input.password
        self.refresh_ui()

    def verify_key(self, *_):
        app = App.get_running_app()
        now = time.time()
        lock_until = float(app.state.get("lock_until", 0))
        if now < lock_until:
            self.refresh_ui()
            return

        if self.pass_input.text.strip() == ACCESS_CODE:
            app.state["failed_attempts"] = 0
            app.state["lock_until"] = 0
            app.save_state()
            self.manager.current = "main"
        else:
            attempts = int(app.state.get("failed_attempts", 0)) + 1
            if attempts >= MAX_ATTEMPTS:
                app.state["failed_attempts"] = 0
                app.state["lock_until"] = now + LOCKOUT_SECONDS
            else:
                app.state["failed_attempts"] = attempts
            app.save_state()
            self.refresh_ui()

    def refresh_ui(self, *_):
        app = App.get_running_app()
        if not app:
            return
        lang = app.state.get("lang", "ar")
        s = STRINGS.get(lang, STRINGS["ar"])
        self.title_lbl.text = s["login_title"]
        self.pass_input.hint_text = s["password_hint"]
        self.eye_btn.text = s["show_pass"] if self.pass_input.password else s["hide_pass"]
        self.unlock_btn.text = s["unlock"]

        rem = int(float(app.state.get("lock_until", 0)) - time.time())
        if rem > 0:
            self.unlock_btn.disabled = True
            self.status_lbl.text = s["locked"].format(sec=rem)
        else:
            self.unlock_btn.disabled = False
            left = MAX_ATTEMPTS - int(app.state.get("failed_attempts", 0))
            self.status_lbl.text = "" if left == MAX_ATTEMPTS else s["wrong_key"].format(left=left)


class MainVipScreen(Screen):
    def __init__(self, font_name, **kwargs):
        super().__init__(**kwargs)
        root = FloatLayout()

        bg_path = "assets/space_bg.jpg" if Path("assets/space_bg.jpg").exists() else "assets/app_icon.png"
        root.add_widget(Image(source=bg_path, allow_stretch=True, keep_ratio=False))

        card = GoldCard(size_hint=(0.9, None), height=dp(390), pos_hint={"center_x": 0.5, "center_y": 0.5})
        kw = {"font_name": font_name} if font_name else {}

        self.title_lbl = Label(text="", font_size=dp(22), bold=True, color=(1, 0.85, 0.3, 1), **kw)
        card.add_widget(self.title_lbl)

        game_row = BoxLayout(size_hint_y=None, height=dp(72), spacing=dp(12))
        icon_path = "assets/pubg_global.png" if Path("assets/pubg_global.png").exists() else "assets/app_icon.png"
        game_row.add_widget(Image(source=icon_path, size_hint_x=None, width=dp(72)))
        self.game_lbl = Label(text="", font_size=dp(17), bold=True, **kw)
        game_row.add_widget(self.game_lbl)
        card.add_widget(game_row)

        self.hook_toggle = ToggleButton(text="", size_hint_y=None, height=dp(48), **kw)
        self.hook_toggle.bind(on_release=self.toggle_hook)
        card.add_widget(self.hook_toggle)

        self.play_btn = Button(text="", size_hint_y=None, height=dp(52), **kw)
        self.play_btn.bind(on_release=lambda *_: launch_pubg_mobile(App.get_running_app()))
        card.add_widget(self.play_btn)

        self.files_btn = Button(text="", size_hint_y=None, height=dp(48), **kw)
        self.files_btn.bind(on_release=self.open_files)
        card.add_widget(self.files_btn)

        self.lang_btn = Button(text="", size_hint_y=None, height=dp(44), **kw)
        self.lang_btn.bind(on_release=self.switch_lang)
        card.add_widget(self.lang_btn)

        root.add_widget(card)
        self.add_widget(root)

    def on_enter(self):
        self.refresh_ui()

    def toggle_hook(self, *_):
        app = App.get_running_app()
        app.state["hook_enabled"] = self.hook_toggle.state == "down"
        app.save_state()
        s = STRINGS.get(app.state.get("lang", "ar"), STRINGS["ar"])
        _toast(s["activation_hook_on"] if app.state["hook_enabled"] else s["activation_hook_off"])
        self.refresh_ui()

    def open_files(self, *_):
        app = App.get_running_app()
        s = STRINGS.get(app.state.get("lang", "ar"), STRINGS["ar"])
        _toast(s["files_opened"])
        if platform == "android":
            _open_url_android(GAME_FILES_URL)

    def switch_lang(self, *_):
        app = App.get_running_app()
        app.state["lang"] = "en" if app.state.get("lang", "ar") == "ar" else "ar"
        app.save_state()
        self.refresh_ui()

    def refresh_ui(self):
        app = App.get_running_app()
        if not app:
            return
        lang = app.state.get("lang", "ar")
        s = STRINGS.get(lang, STRINGS["ar"])
        self.title_lbl.text = s["main_title"]
        self.game_lbl.text = s["game_name"]
        self.play_btn.text = s["play_now"]
        self.files_btn.text = s["game_files"]
        self.lang_btn.text = s["lang_btn"]
        hook_on = bool(app.state.get("hook_enabled", False))
        self.hook_toggle.state = "down" if hook_on else "normal"
        self.hook_toggle.text = s["activation_hook_on"] if hook_on else s["activation_hook_off"]


class GiloVipApp(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.state = {"lang": "ar", "failed_attempts": 0, "lock_until": 0, "hook_enabled": False}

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
        font_name = resolve_arabic_font()
        sm = ScreenManager(transition=FadeTransition(duration=0.25))
        sm.add_widget(SplashWelcomeScreen(font_name=font_name, name="splash"))
        sm.add_widget(LoginScreen(font_name=font_name, name="login"))
        sm.add_widget(MainVipScreen(font_name=font_name, name="main"))
        sm.current = "splash"
        return sm


if __name__ == "__main__":
    os.environ.setdefault("KIVY_NO_ARGS", "1")
    GiloVipApp().run()
