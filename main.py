import json
import os
import time
from pathlib import Path
from kivy.app import App
from kivy.clock import Clock, mainthread
from kivy.core.window import Window
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.properties import BooleanProperty, StringProperty
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.screenmanager import FadeTransition, Screen, ScreenManager
from kivy.uix.textinput import TextInput
from kivy.utils import platform

TARGET_PACKAGE = "com.tencent.ig"
ACCESS_PASSWORD = os.environ.get("GILO_VIP_PASSWORD", "GILO138")
GAME_FILES_URL = os.environ.get(
    "GILO_GAME_FILES_URL",
    "https://play.google.com/store/apps/details?id=com.tencent.ig",
)

MAX_FAILED_ATTEMPTS = 3
BASE_LOCKOUT_SECONDS = 30
MAX_LOCKOUT_SECONDS = 300
LOCKOUT_STATE_FILENAME = "gilo_lockout_state.json"
LANG_STATE_FILENAME = "gilo_lang_state.json"

STRINGS = {
    "en": {
        "timer_idle": "KEY COOLDOWN: 00:00",
        "timer_active": "KEY LOCKED: {mm:02d}:{ss:02d}",
        "password_hint": "Password",
        "login_btn": "Login",
        "wrong_password": "Incorrect password ({left} attempts left)",
        "locked_msg": "Too many attempts. Key locked.",
        "wait_cooldown": "Key is locked. Wait for the timer.",
        "act_on": "ENABLED",
        "act_off": "DISABLED",
        "act_hint": "Press here to activate",
        "welcome": "Welcome",
        "pubg_title": "PUBG Mobile",
        "pubg_sub": "Global Version",
        "launch_game": "Launch Game",
        "download_files": "Download Game Files",
        "settings_title": "Language Settings",
        "lang_en": "English",
        "lang_ar": "العربية",
        "launching": "Launching PUBG Mobile Global...",
        "not_installed": "Game not found. Opening store...",
        "android_only": "Game launch is available on Android only.",
        "activity_err": "ActivityNotFoundException: Unable to launch com.tencent.ig.",
        "files_opened": "Opening game files link...",
        "activation_hook_on": "Activation file hook: ON",
        "activation_hook_off": "Activation file hook: OFF",
    },
    "ar": {
        "timer_idle": "عدّاد المفتاح: 00:00",
        "timer_active": "المفتاح متوقف: {mm:02d}:{ss:02d}",
        "password_hint": "كلمة المرور",
        "login_btn": "تسجيل الدخول",
        "wrong_password": "كلمة المرور غير صحيحة (المتبقي {left})",
        "locked_msg": "تم تجاوز المحاولات. تم إيقاف المفتاح.",
        "wait_cooldown": "المفتاح متوقف مؤقتاً، انتظر انتهاء العداد.",
        "act_on": "مفعّل",
        "act_off": "متوقف",
        "act_hint": "للتفعيل اضغط هنا",
        "welcome": "مرحباً بك",
        "pubg_title": "ببجي موبايل",
        "pubg_sub": "النسخة العالمية",
        "launch_game": "تشغيل اللعبة",
        "download_files": "تحميل ملفات اللعبة",
        "settings_title": "إعدادات اللغة",
        "lang_en": "English",
        "lang_ar": "العربية",
        "launching": "جاري فتح ببجي موبايل العالمية...",
        "not_installed": "اللعبة غير ظاهرة؛ تم فتح المتجر.",
        "android_only": "تشغيل اللعبة متاح على أندرويد فقط.",
        "activity_err": "تعذر العثور على نشاط التشغيل (com.tencent.ig).",
        "files_opened": "جاري فتح رابط ملفات اللعبة...",
        "activation_hook_on": "ربط ملف التفعيل: مفعّل",
        "activation_hook_off": "ربط ملف التفعيل: متوقف",
    },
}


def resolve_arabic_font() -> str | None:
    candidates = [
        "assets/fonts/AL-Mohanad.ttf",
        "assets/fonts/Cairo-Regular.ttf",
        "assets/fonts/Cairo-Bold.ttf",
        "assets/fonts/NotoNaskhArabic-Regular.ttf",
        "assets/fonts/NotoSansArabic-Regular.ttf",
        "/system/fonts/NotoSansArabic-Regular.ttf",
        "/system/fonts/NotoSansArabic-UI-Regular.ttf",
        "/system/fonts/DroidSansArabic.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return path
    return None


def _toast(message: str) -> None:
    @mainthread
    def _run():
        if platform == "android":
            try:
                from jnius import autoclass

                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                Toast = autoclass("android.widget.Toast")
                String = autoclass("java.lang.String")
                activity = PythonActivity.mActivity
                if activity is not None:
                    Toast.makeText(activity, String(message), Toast.LENGTH_LONG).show()
            except Exception:
                pass

    _run()


def launch_pubg_global(package_name: str = TARGET_PACKAGE, on_status=None) -> bool:
    def report(msg: str):
        if callable(on_status):
            on_status(msg)
        _toast(msg)

    if platform != "android":
        report(STRINGS["en"]["android_only"])
        return False

    try:
        from jnius import autoclass

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")

        activity = PythonActivity.mActivity
        if activity is None:
            report("Activity is unavailable.")
            return False

        pm = activity.getPackageManager()

        launch_intent = pm.getLaunchIntentForPackage(package_name)
        if launch_intent is not None:
            launch_intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            activity.startActivity(launch_intent)
            report(STRINGS["en"]["launching"])
            return True

        fallback = Intent(Intent.ACTION_MAIN)
        fallback.addCategory(Intent.CATEGORY_LAUNCHER)
        fallback.setPackage(package_name)
        fallback.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        if fallback.resolveActivity(pm) is not None:
            activity.startActivity(fallback)
            report(STRINGS["en"]["launching"])
            return True

        market_intent = Intent(Intent.ACTION_VIEW, Uri.parse(f"market://details?id={package_name}"))
        market_intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        activity.startActivity(market_intent)
        report(STRINGS["en"]["not_installed"])
        return False
    except Exception as exc:
        if "ActivityNotFoundException" in f"{type(exc).__name__}: {exc}":
            report(STRINGS["en"]["activity_err"])
        else:
            report(f"Launch error: {exc}")
        return False


def open_external_url(url: str, on_status=None) -> None:
    if platform == "android":
        try:
            from jnius import autoclass

            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            activity = PythonActivity.mActivity
            if activity is not None:
                intent = Intent(Intent.ACTION_VIEW, Uri.parse(url))
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                activity.startActivity(intent)
                if callable(on_status):
                    on_status(url)
                return
        except Exception:
            pass
    import webbrowser

    webbrowser.open(url)
    if callable(on_status):
        on_status(url)


class SpaceBackdrop(FloatLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        bg_path = Path("assets/space_bg.jpg")
        with self.canvas.before:
            Color(0.015, 0.04, 0.09, 1)
            self._base_rect = Rectangle(pos=self.pos, size=self.size)
            if bg_path.exists():
                Color(1, 1, 1, 0.42)
                self._img_rect = Rectangle(source=str(bg_path), pos=self.pos, size=self.size)
            else:
                self._img_rect = None
            Color(0.02, 0.05, 0.12, 0.45)
            self._overlay_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_):
        self._base_rect.pos = self.pos
        self._base_rect.size = self.size
        if self._img_rect is not None:
            self._img_rect.pos = self.pos
            self._img_rect.size = self.size
        self._overlay_rect.pos = self.pos
        self._overlay_rect.size = self.size


class TimerBox(BoxLayout):
    def __init__(self, font_name=None, **kwargs):
        super().__init__(orientation="horizontal", size_hint=(0.9, None), height=dp(50), **kwargs)
        self.font_name = font_name
        with self.canvas.before:
            Color(0.07, 0.12, 0.22, 0.92)
            self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)])
            Color(0.83, 0.69, 0.22, 0.85)
            self._border = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(10)), width=1.2)
        self.bind(pos=self._sync, size=self._sync)

        self.label = Label(
            text="KEY COOLDOWN: 00:00",
            font_size=dp(15),
            bold=True,
            color=(0.96, 0.88, 0.55, 1),
            halign="center",
            valign="middle",
        )
        if self.font_name:
            self.label.font_name = self.font_name
        self.label.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        self.add_widget(self.label)

    def _sync(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size
        self._border.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(10))


class PillButton(Button):
    def __init__(self, fill_color=(0.12, 0.48, 0.90, 1), font_name=None, **kwargs):
        super().__init__(background_normal="", background_color=(0, 0, 0, 0), **kwargs)
        self.fill_color = list(fill_color)
        if font_name:
            self.font_name = font_name
        with self.canvas.before:
            self._c = Color(*self.fill_color)
            self._r = RoundedRectangle(pos=self.pos, size=self.size, radius=[self.height * 0.5 if self.height else dp(28)])
        self.bind(pos=self._sync, size=self._sync)

    def set_fill_color(self, rgba):
        self.fill_color = list(rgba)
        self._c.rgba = self.fill_color

    def _sync(self, *_):
        radius = min(self.height * 0.5, self.width * 0.5)
        self._c.rgba = self.fill_color
        self._r.pos = self.pos
        self._r.size = self.size
        self._r.radius = [radius]


class GoldCornerCard(FloatLayout):
    """مستطيل أبيض شفاف في المنتصف مع مربعات ذهبية صغيرة في الزوايا الأربع."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        gold = (0.83, 0.69, 0.22, 1)
        sq = dp(12)
        with self.canvas.before:
            Color(1, 1, 1, 0.14)
            self._card = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(18)])
            Color(1, 1, 1, 0.35)
            self._frame = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(18)), width=1.1)
            Color(*gold)
            self._tl = Rectangle(pos=(self.x, self.top - sq), size=(sq, sq))
            self._tr = Rectangle(pos=(self.right - sq, self.top - sq), size=(sq, sq))
            self._bl = Rectangle(pos=(self.x, self.y), size=(sq, sq))
            self._br = Rectangle(pos=(self.right - sq, self.y), size=(sq, sq))
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_):
        sq = dp(12)
        self._card.pos = self.pos
        self._card.size = self.size
        self._frame.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(18))
        self._tl.pos = (self.x, self.y + self.height - sq)
        self._tr.pos = (self.x + self.width - sq, self.y + self.height - sq)
        self._bl.pos = (self.x, self.y)
        self._br.pos = (self.x + self.width - sq, self.y)


class LoginScreen(Screen):
    def __init__(self, app_ref, **kwargs):
        super().__init__(**kwargs)
        self.app_ref = app_ref
        root = SpaceBackdrop()

        # عداد زمني تنازلي في الأعلى
        top_anchor = AnchorLayout(anchor_x="center", anchor_y="top", padding=[0, dp(28), 0, 0])
        self.timer_box = TimerBox(font_name=app_ref.ui_font)
        top_anchor.add_widget(self.timer_box)
        root.add_widget(top_anchor)

        # منتصف الشاشة: مستطيل كلمة المرور مع زر العين + زر تسجيل الدخول تحته
        center_box = BoxLayout(
            orientation="vertical",
            size_hint=(0.86, None),
            height=dp(136),
            spacing=dp(14),
            pos_hint={"center_x": 0.5, "center_y": 0.52},
        )

        pw_container = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(56), padding=[dp(10), 0, dp(6), 0])
        with pw_container.canvas.before:
            Color(0.08, 0.13, 0.22, 0.90)
            self._pw_bg = RoundedRectangle(pos=pw_container.pos, size=pw_container.size, radius=[dp(12)])
            Color(0.83, 0.69, 0.22, 0.70)
            self._pw_border = Line(
                rounded_rectangle=(pw_container.x, pw_container.y, pw_container.width, pw_container.height, dp(12)),
                width=1.0,
            )
        pw_container.bind(
            pos=lambda inst, _: (
                setattr(self._pw_bg, "pos", inst.pos),
                setattr(self._pw_border, "rounded_rectangle", (inst.x, inst.y, inst.width, inst.height, dp(12))),
            ),
            size=lambda inst, _: (
                setattr(self._pw_bg, "size", inst.size),
                setattr(self._pw_border, "rounded_rectangle", (inst.x, inst.y, inst.width, inst.height, dp(12))),
            ),
        )

        self.password_input = TextInput(
            hint_text="Password",
            hint_text_color=(0.70, 0.76, 0.86, 0.45),
            foreground_color=(1, 1, 1, 1),
            background_color=(0, 0, 0, 0),
            password=True,
            password_mask="*",
            multiline=False,
            font_size=dp(17),
            valign="center",
        )
        self.eye_btn = Button(
            text="👁",
            font_size=dp(20),
            size_hint_x=None,
            width=dp(50),
            background_normal="",
            background_color=(0, 0, 0, 0),
        )
        self.eye_btn.bind(on_release=self.toggle_password_visibility)

        pw_container.add_widget(self.password_input)
        pw_container.add_widget(self.eye_btn)

        login_row = AnchorLayout(anchor_x="center", size_hint_y=None, height=dp(52))
        self.login_btn = PillButton(
            text="Login",
            fill_color=(0.83, 0.69, 0.22, 1),
            color=(0.04, 0.06, 0.12, 1),
            bold=True,
            font_size=dp(16),
            size_hint=(0.56, 1),
        )
        self.login_btn.bind(on_release=self.on_login)
        login_row.add_widget(self.login_btn)

        center_box.add_widget(pw_container)
        center_box.add_widget(login_row)
        root.add_widget(center_box)

        self.feedback_label = Label(
            text="",
            font_size=dp(14),
            color=(1, 0.48, 0.48, 1),
            size_hint=(0.9, None),
            height=dp(34),
            pos_hint={"center_x": 0.5, "y": 0.31},
            halign="center",
        )
        root.add_widget(self.feedback_label)
        self.add_widget(root)

    def toggle_password_visibility(self, *_):
        self.password_input.password = not self.password_input.password
        self.eye_btn.text = "🙈" if not self.password_input.password else "👁"

    def set_locked_ui(self, locked: bool):
        self.password_input.disabled = locked
        self.login_btn.disabled = locked

    def on_login(self, *_):
        if self.app_ref.remaining_lockout_seconds() > 0:
            self.feedback_label.text = self.app_ref.tr("wait_cooldown")
            return
        entered = (self.password_input.text or "").strip()
        if entered == ACCESS_PASSWORD:
            self.feedback_label.text = ""
            self.app_ref.reset_lockout_state()
            self.app_ref.go_to_main_screen()
        else:
            self.app_ref.register_failed_attempt(self.feedback_label)

    def apply_language(self, lang: str, remaining_sec: int):
        s = STRINGS[lang]
        font = self.app_ref.ui_font
        if font:
            self.feedback_label.font_name = font
        self.password_input.hint_text = s["password_hint"]
        self.login_btn.text = s["login_btn"]
        if remaining_sec > 0:
            mm, ss = divmod(remaining_sec, 60)
            self.timer_box.label.text = s["timer_active"].format(mm=mm, ss=ss)
        else:
            self.timer_box.label.text = s["timer_idle"]


class MainVipScreen(Screen):
    def __init__(self, app_ref, **kwargs):
        super().__init__(**kwargs)
        self.app_ref = app_ref
        root = SpaceBackdrop()

        # شريط علوي: أيقونة الإعدادات في الأعلى + صندوق الزمن
        top_bar = BoxLayout(
            orientation="vertical",
            size_hint=(0.92, None),
            height=dp(116),
            spacing=dp(8),
            pos_hint={"center_x": 0.5, "top": 0.96},
        )

        settings_row = AnchorLayout(anchor_x="right", size_hint_y=None, height=dp(42))
        self.settings_btn = Button(
            text="⚙",
            font_size=dp(24),
            size_hint=(None, None),
            size=(dp(44), dp(42)),
            background_normal="",
            background_color=(0.12, 0.18, 0.30, 0.85),
        )
        self.settings_btn.bind(on_release=self.open_language_modal)
        settings_row.add_widget(self.settings_btn)

        self.timer_box = TimerBox(font_name=app_ref.ui_font, size_hint=(1, None))
        top_bar.add_widget(settings_row)
        top_bar.add_widget(self.timer_box)
        root.add_widget(top_bar)

        # زر التفعيل (أخضر عند التفعيل / أحمر عند الإطفاء) + عبارة بجانبه
        act_row = BoxLayout(
            orientation="horizontal",
            size_hint=(0.92, None),
            height=dp(50),
            spacing=dp(12),
            pos_hint={"center_x": 0.5, "top": 0.78},
        )
        self.toggle_btn = PillButton(
            text="DISABLED",
            fill_color=(0.82, 0.16, 0.18, 1),
            color=(1, 1, 1, 1),
            bold=True,
            font_size=dp(14),
            size_hint_x=0.38,
        )
        self.toggle_btn.bind(on_release=self.on_toggle_activation)

        self.act_hint_label = Label(
            text="Press here to activate",
            font_size=dp(14),
            color=(0.95, 0.96, 1, 1),
            halign="left",
            valign="middle",
        )
        self.act_hint_label.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))

        act_row.add_widget(self.toggle_btn)
        act_row.add_widget(self.act_hint_label)
        root.add_widget(act_row)

        # المستطيل الكبير الأبيض الشفاف في المنتصف بزوايا ذهبية
        card_wrap = AnchorLayout(anchor_x="center", anchor_y="center", padding=[dp(22), dp(140), dp(22), dp(42)])
        self.card = GoldCornerCard(size_hint=(1, None), height=dp(330))

        card_content = BoxLayout(
            orientation="vertical",
            padding=[dp(20), dp(22), dp(20), dp(22)],
            spacing=dp(14),
            size_hint=(1, 1),
        )

        self.welcome_label = Label(
            text="Welcome",
            font_size=dp(24),
            bold=True,
            color=(1, 1, 1, 1),
            size_hint_y=None,
            height=dp(36),
        )
        card_content.add_widget(self.welcome_label)

        game_row = BoxLayout(orientation="horizontal", spacing=dp(14), size_hint_y=None, height=dp(84))
        icon_path = Path("assets/app_icon.png")
        game_icon = Image(
            source=str(icon_path) if icon_path.exists() else "",
            size_hint=(None, None),
            size=(dp(76), dp(76)),
        )
        game_text_box = BoxLayout(orientation="vertical", spacing=dp(2))
        self.game_title_label = Label(
            text="PUBG Mobile",
            font_size=dp(21),
            bold=True,
            color=(1, 1, 1, 1),
            halign="left",
            valign="bottom",
        )
        self.game_sub_label = Label(
            text="Global Version",
            font_size=dp(14),
            color=(0.95, 0.86, 0.55, 1),
            halign="left",
            valign="top",
        )
        for lbl in (self.game_title_label, self.game_sub_label):
            lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        game_text_box.add_widget(self.game_title_label)
        game_text_box.add_widget(self.game_sub_label)
        game_row.add_widget(game_icon)
        game_row.add_widget(game_text_box)
        card_content.add_widget(game_row)

        self.launch_btn = PillButton(
            text="Launch Game",
            fill_color=(0.10, 0.65, 0.35, 1),
            color=(1, 1, 1, 1),
            bold=True,
            font_size=dp(17),
            size_hint_y=None,
            height=dp(54),
        )
        self.launch_btn.bind(on_release=self.on_launch_game)

        self.files_btn = PillButton(
            text="Download Game Files",
            fill_color=(0.14, 0.44, 0.84, 1),
            color=(1, 1, 1, 1),
            bold=True,
            font_size=dp(16),
            size_hint_y=None,
            height=dp(54),
        )
        self.files_btn.bind(on_release=self.on_download_files)

        card_content.add_widget(self.launch_btn)
        card_content.add_widget(self.files_btn)
        self.card.add_widget(card_content)
        card_wrap.add_widget(self.card)
        root.add_widget(card_wrap)

        self.status_label = Label(
            text="",
            font_size=dp(13),
            color=(0.85, 0.92, 1, 1),
            size_hint=(0.92, None),
            height=dp(28),
            pos_hint={"center_x": 0.5, "y": 0.02},
        )
        root.add_widget(self.status_label)
        self.add_widget(root)

    def on_toggle_activation(self, *_):
        active = self.app_ref.toggle_activation_hook()
        self.apply_activation_style(active)

    def apply_activation_style(self, active: bool):
        s = STRINGS[self.app_ref.lang]
        if active:
            self.toggle_btn.set_fill_color((0.11, 0.68, 0.34, 1))
            self.toggle_btn.text = s["act_on"]
            self.status_label.text = s["activation_hook_on"]
        else:
            self.toggle_btn.set_fill_color((0.82, 0.16, 0.18, 1))
            self.toggle_btn.text = s["act_off"]
            self.status_label.text = s["activation_hook_off"]

    def on_launch_game(self, *_):
        launch_pubg_global(
            package_name=TARGET_PACKAGE,
            on_status=lambda msg: setattr(self.status_label, "text", msg),
        )

    def on_download_files(self, *_):
        open_external_url(
            GAME_FILES_URL,
            on_status=lambda _: setattr(self.status_label, "text", STRINGS[self.app_ref.lang]["files_opened"]),
        )

    def open_language_modal(self, *_):
        view = ModalView(size_hint=(0.78, None), height=dp(220), background_color=(0, 0, 0, 0.55))
        box = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(14))
        with box.canvas.before:
            Color(0.06, 0.11, 0.20, 0.98)
            rect = RoundedRectangle(pos=box.pos, size=box.size, radius=[dp(16)])
            Color(0.83, 0.69, 0.22, 0.9)
            border = Line(rounded_rectangle=(box.x, box.y, box.width, box.height, dp(16)), width=1.2)
        box.bind(
            pos=lambda inst, _: (
                setattr(rect, "pos", inst.pos),
                setattr(border, "rounded_rectangle", (inst.x, inst.y, inst.width, inst.height, dp(16))),
            ),
            size=lambda inst, _: (
                setattr(rect, "size", inst.size),
                setattr(border, "rounded_rectangle", (inst.x, inst.y, inst.width, inst.height, dp(16))),
            ),
        )

        title = Label(text=STRINGS[self.app_ref.lang]["settings_title"], font_size=dp(18), bold=True)
        if self.app_ref.ui_font:
            title.font_name = self.app_ref.ui_font

        en_btn = PillButton(text="English", fill_color=(0.14, 0.44, 0.84, 1), size_hint_y=None, height=dp(48))
        ar_btn = PillButton(
            text="العربية",
            fill_color=(0.83, 0.69, 0.22, 1),
            color=(0.04, 0.06, 0.12, 1),
            font_name=self.app_ref.ui_font,
            size_hint_y=None,
            height=dp(48),
        )
        en_btn.bind(on_release=lambda *_: (self.app_ref.set_language("en"), view.dismiss()))
        ar_btn.bind(on_release=lambda *_: (self.app_ref.set_language("ar"), view.dismiss()))

        box.add_widget(title)
        box.add_widget(en_btn)
        box.add_widget(ar_btn)
        view.add_widget(box)
        view.open()

    def apply_language(self, lang: str, remaining_sec: int):
        s = STRINGS[lang]
        font = self.app_ref.ui_font
        for lbl in (
            self.act_hint_label,
            self.welcome_label,
            self.game_title_label,
            self.game_sub_label,
            self.status_label,
        ):
            if font:
                lbl.font_name = font
        for btn in (self.toggle_btn, self.launch_btn, self.files_btn):
            if font:
                btn.font_name = font

        self.act_hint_label.text = s["act_hint"]
        self.welcome_label.text = s["welcome"]
        self.game_title_label.text = s["pubg_title"]
        self.game_sub_label.text = s["pubg_sub"]
        self.launch_btn.text = s["launch_game"]
        self.files_btn.text = s["download_files"]
        self.apply_activation_style(self.app_ref.activation_enabled)

        if remaining_sec > 0:
            mm, ss = divmod(remaining_sec, 60)
            self.timer_box.label.text = s["timer_active"].format(mm=mm, ss=ss)
        else:
            self.timer_box.label.text = s["timer_idle"]


class GiloVipApp(App):
    lang = StringProperty("en")
    activation_enabled = BooleanProperty(False)

    def build(self):
        self.title = "GILO VIP"
        self.ui_font = resolve_arabic_font()
        self.failed_attempts = 0
        self.lockout_cycle = 0
        self.lockout_until_wall = 0.0
        self._tick_ev = None

        self._load_lang_state()

        self.sm = ScreenManager(transition=FadeTransition(duration=0.22))
        self.login_screen = LoginScreen(self, name="login")
        self.main_screen = MainVipScreen(self, name="main")
        self.sm.add_widget(self.login_screen)
        self.sm.add_widget(self.main_screen)

        self._restore_lockout_state()
        self._sync_ui_texts()
        self._tick_ev = Clock.schedule_interval(self._on_tick, 1.0)
        return self.sm

    def tr(self, key: str) -> str:
        return STRINGS[self.lang][key]

    def _state_path(self, filename: str) -> Path | None:
        try:
            if self.user_data_dir:
                p = Path(self.user_data_dir)
                p.mkdir(parents=True, exist_ok=True)
                return p / filename
        except Exception:
            pass
        return None

    def _load_lang_state(self):
        p = self._state_path(LANG_STATE_FILENAME)
        if p and p.exists():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                if data.get("lang") in ("en", "ar"):
                    self.lang = data["lang"]
            except Exception:
                pass

    def set_language(self, lang: str):
        if lang not in ("en", "ar"):
            return
        self.lang = lang
        p = self._state_path(LANG_STATE_FILENAME)
        if p:
            try:
                p.write_text(json.dumps({"lang": lang}), encoding="utf-8")
            except Exception:
                pass
        self._sync_ui_texts()

    def remaining_lockout_seconds(self) -> int:
        rem = int(self.lockout_until_wall - time.time())
        return rem if rem > 0 else 0

    def _save_lockout_state(self):
        p = self._state_path(LOCKOUT_STATE_FILENAME)
        if p:
            try:
                p.write_text(
                    json.dumps(
                        {
                            "failed_attempts": self.failed_attempts,
                            "lockout_cycle": self.lockout_cycle,
                            "lockout_until_wall": self.lockout_until_wall,
                        }
                    ),
                    encoding="utf-8",
                )
            except Exception:
                pass

    def _restore_lockout_state(self):
        p = self._state_path(LOCKOUT_STATE_FILENAME)
        if p and p.exists():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                self.failed_attempts = int(data.get("failed_attempts", 0))
                self.lockout_cycle = int(data.get("lockout_cycle", 0))
                self.lockout_until_wall = float(data.get("lockout_until_wall", 0.0))
            except Exception:
                pass
        if self.remaining_lockout_seconds() <= 0:
            self.lockout_until_wall = 0.0
            self._save_lockout_state()

    def reset_lockout_state(self):
        self.failed_attempts = 0
        self.lockout_cycle = 0
        self.lockout_until_wall = 0.0
        self._save_lockout_state()
        self.login_screen.set_locked_ui(False)

    def register_failed_attempt(self, feedback_label):
        self.failed_attempts += 1
        left = MAX_FAILED_ATTEMPTS - self.failed_attempts
        if left > 0:
            self._save_lockout_state()
            feedback_label.text = self.tr("wrong_password").format(left=left)
        else:
            self.lockout_cycle += 1
            duration = min(BASE_LOCKOUT_SECONDS * (2 ** (self.lockout_cycle - 1)), MAX_LOCKOUT_SECONDS)
            self.lockout_until_wall = time.time() + duration
            self.failed_attempts = 0
            self._save_lockout_state()
            self.login_screen.set_locked_ui(True)
            feedback_label.text = self.tr("locked_msg")
            self._sync_ui_texts()

    def toggle_activation_hook(self) -> bool:
        """نقطة الربط المستقبلية مع ملف التفعيل."""
        self.activation_enabled = not self.activation_enabled
        # TODO: Connect self.activation_enabled to your activation file check/apply logic.
        return self.activation_enabled

    def go_to_main_screen(self):
        self.sm.current = "main"
        self._sync_ui_texts()

    def _on_tick(self, _dt):
        rem = self.remaining_lockout_seconds()
        if rem <= 0 and self.lockout_until_wall > 0:
            self.lockout_until_wall = 0.0
            self._save_lockout_state()
        self._sync_ui_texts()

    def _sync_ui_texts(self):
        rem = self.remaining_lockout_seconds()
        self.login_screen.set_locked_ui(rem > 0)
        self.login_screen.apply_language(self.lang, rem)
        self.main_screen.apply_language(self.lang, rem)


if __name__ == "__main__":
    if os.environ.get("KIVY_NO_CONSOLELOG") is None:
        os.environ["KIVY_NO_CONSOLELOG"] = "0"
    Window.softinput_mode = "below_target"
    GiloVipApp().run()
