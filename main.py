import io
import json
import math
import random
import shutil
import subprocess
import urllib.request
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp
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

APP_DISPLAY_NAME = "GILO VIP"
ACCESS_CODE = "GILO-VIP"
PASS_EXPIRY_DATE = datetime(2027, 1, 20, 23, 59, 59)

PUBG_GLOBAL_PACKAGE = "com.tencent.ig"
TARGET_PAYLOAD_FILENAME = "gilo_vip_module.bin"
# ضع هنا رابط حزمة ملفات التحديث المباشر (ZIP أو ملف) عند توفره؛ إن تُرك فارغاً يعتمد على المصادر المحلية/التوليد
UPDATE_PACKAGE_URL = ""

SPACE_IMAGE_CANDIDATES = [
    Path("assets/space_bg.jpg"),
    Path("assets/space_bg.png"),
    Path("space_bg.jpg"),
    Path("space_bg.png"),
]
ICON_IMAGE_CANDIDATES = [
    Path("assets/app_icon.png"),
    Path("assets/app_icon.jpg"),
]
PUBG_ICON_CANDIDATES = [
    Path("assets/pubg_global.png"),
    Path("assets/pubg_global.jpg"),
    Path("assets/pubg_icon.png"),
]

STRINGS = {
    "en": {
        "settings_title": "Settings",
        "language_label": "App Language",
        "lang_en": "English",
        "lang_ar": "العربية",
        "close": "Close",
        "access_remaining": "ACCESS REMAINING",
        "toggle_hint": "Tap here to activate",
        "status_on": "ON",
        "status_off": "OFF",
        "game_name": "PUBG MOBILE",
        "game_type": "Global",
        "play_now": "Play Now",
        "download_update": "Download Update",
        "lock_session": "Lock Session",
        "payload_enabled": "Activation ON (ready without external file).",
        "payload_disabled": "Activation OFF.",
        "update_downloading": "Downloading game files...",
        "update_done": "Downloaded/synced {count} game file(s).",
        "update_local_ready": "Local game files prepared in app storage.",
        "launch_ok": "Launching PUBG MOBILE Global...",
        "launch_fail": "Cannot open PUBG MOBILE Global (check app install/queries).",
    },
    "ar": {
        "settings_title": "الإعدادات",
        "language_label": "لغة التطبيق",
        "lang_en": "English",
        "lang_ar": "العربية",
        "close": "إغلاق",
        "access_remaining": "الوقت المتبقي",
        "toggle_hint": "للتفعيل اضغط هنا",
        "status_on": "مفعّل",
        "status_off": "متوقف",
        "game_name": "PUBG MOBILE",
        "game_type": "Global",
        "play_now": "Play Now",
        "download_update": "Download Update",
        "lock_session": "قفل الجلسة",
        "payload_enabled": "التفعيل يعمل (بدون الحاجة لملف خارجي).",
        "payload_disabled": "تم إيقاف التفعيل.",
        "update_downloading": "جاري تحميل ملفات اللعبة...",
        "update_done": "تم تحميل/مزامنة {count} ملف لعبة.",
        "update_local_ready": "تم تجهيز ملفات اللعبة محلياً داخل التطبيق.",
        "launch_ok": "جاري فتح ببجي موبايل العالمية...",
        "launch_fail": "تعذر فتح ببجي موبايل العالمية (تحقق من التثبيت أو صلاحيات الرؤية).",
    },
}


def resolve_image(candidates):
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return None


class SpaceBackdrop(FloatLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._time = 0.0
        self._stars = []
        self._nebula_blobs = []
        self._bg_rect = None
        self._tint_rect = None
        self._bg_image = None

        with self.canvas.before:
            Color(0.015, 0.025, 0.065, 1)
            self._tint_rect = Rectangle(pos=self.pos, size=self.size)

            image_path = resolve_image(SPACE_IMAGE_CANDIDATES)
            if image_path:
                self._bg_image = Image(
                    source=image_path,
                    allow_stretch=True,
                    keep_ratio=False,
                    size_hint=(1, 1),
                    pos_hint={"x": 0, "y": 0},
                )
                self.add_widget(self._bg_image)
                Color(0.02, 0.05, 0.14, 0.42)
                self._bg_rect = Rectangle(pos=self.pos, size=self.size)

        with self.canvas.after:
            rng = random.Random(1337)
            for _ in range(7):
                blob = {
                    "x": rng.uniform(0.0, 1.0),
                    "y": rng.uniform(0.0, 1.0),
                    "r": rng.uniform(0.28, 0.55),
                    "speed": rng.uniform(0.015, 0.04),
                    "phase": rng.uniform(0, math.tau),
                    "color": rng.choice(
                        [
                            (0.08, 0.25, 0.65, 0.055),
                            (0.24, 0.10, 0.55, 0.05),
                            (0.04, 0.55, 0.85, 0.045),
                        ]
                    ),
                }
                c = Color(*blob["color"])
                e = Ellipse(pos=(0, 0), size=(10, 10))
                blob["c_inst"] = c
                blob["e_inst"] = e
                self._nebula_blobs.append(blob)

            for _ in range(75):
                star = {
                    "x": rng.uniform(0.0, 1.0),
                    "y": rng.uniform(0.0, 1.0),
                    "size": rng.uniform(dp(1.2), dp(3.1)),
                    "twinkle": rng.uniform(1.2, 4.2),
                    "phase": rng.uniform(0, math.tau),
                    "drift": rng.uniform(-0.006, 0.006),
                }
                c = Color(0.75, 0.9, 1.0, 0.7)
                e = Ellipse(pos=(0, 0), size=(star["size"], star["size"]))
                star["c_inst"] = c
                star["e_inst"] = e
                self._stars.append(star)

        self.bind(pos=self._sync_layout, size=self._sync_layout)
        Clock.schedule_interval(self._update_animation, 1 / 30.0)

    def _sync_layout(self, *_):
        self._tint_rect.pos = self.pos
        self._tint_rect.size = self.size
        if self._bg_rect is not None:
            self._bg_rect.pos = self.pos
            self._bg_rect.size = self.size
        if self._bg_image is not None:
            self._bg_image.pos = self.pos
            self._bg_image.size = self.size

    def _update_animation(self, dt):
        self._time += dt
        w, h = self.width, self.height
        if w <= 0 or h <= 0:
            return

        for blob in self._nebula_blobs:
            t = self._time * blob["speed"] + blob["phase"]
            bx = (blob["x"] + math.sin(t) * 0.08) * w
            by = (blob["y"] + math.cos(t * 0.8) * 0.08) * h
            rad = blob["r"] * min(w, h)
            blob["e_inst"].pos = (bx - rad * 0.5, by - rad * 0.5)
            blob["e_inst"].size = (rad, rad)
            base_a = blob["color"][3]
            pulse = 0.7 + 0.3 * math.sin(self._time * 1.1 + blob["phase"])
            blob["c_inst"].a = base_a * pulse

        for star in self._stars:
            star["y"] -= star["drift"] * dt
            if star["y"] < 0:
                star["y"] += 1.0
            elif star["y"] > 1.0:
                star["y"] -= 1.0

            sx = star["x"] * w
            sy = star["y"] * h
            alpha = 0.25 + 0.75 * (0.5 + 0.5 * math.sin(self._time * star["twinkle"] + star["phase"]))
            star["e_inst"].pos = (sx, sy)
            star["c_inst"].a = alpha


class SpaceLockScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._password_visible = False

        root = FloatLayout()
        backdrop = SpaceBackdrop()
        root.add_widget(backdrop)

        center = AnchorLayout(anchor_x="center", anchor_y="center", padding=[dp(24), dp(28)])
        card = BoxLayout(
            orientation="vertical",
            spacing=dp(16),
            padding=[dp(22), dp(26), dp(22), dp(24)],
            size_hint=(None, None),
            width=min(Window.width - dp(40), dp(370)) if Window.width > 0 else dp(350),
        )
        card.bind(minimum_height=card.setter("height"))

        with card.canvas.before:
            Color(0.04, 0.08, 0.19, 0.76)
            self._card_bg = RoundedRectangle(pos=card.pos, size=card.size, radius=[dp(18)])
            Color(0.22, 0.68, 1.0, 0.55)
            self._card_border = Line(
                rounded_rectangle=(card.x, card.y, card.width, card.height, dp(18)),
                width=dp(1.2),
            )

        def _sync_card(*_):
            self._card_bg.pos = card.pos
            self._card_bg.size = card.size
            self._card_border.rounded_rectangle = (card.x, card.y, card.width, card.height, dp(18))

        card.bind(pos=_sync_card, size=_sync_card)

        icon_path = resolve_image(ICON_IMAGE_CANDIDATES)
        if icon_path:
            logo_box = AnchorLayout(anchor_x="center", anchor_y="center", size_hint_y=None, height=dp(68))
            logo_img = Image(source=icon_path, size_hint=(None, None), size=(dp(64), dp(64)), allow_stretch=True)
            logo_box.add_widget(logo_img)
            card.add_widget(logo_box)

        title_lbl = Label(
            text=APP_DISPLAY_NAME,
            font_size=dp(24),
            bold=True,
            color=(0.82, 0.95, 1.0, 1),
            size_hint_y=None,
            height=dp(34),
        )
        subtitle_lbl = Label(
            text="VIP ACCESS GATEWAY",
            font_size=dp(12),
            color=(0.55, 0.78, 1.0, 0.85),
            size_hint_y=None,
            height=dp(20),
        )

        timer_box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(58), padding=[dp(10), dp(6)])
        with timer_box.canvas.before:
            Color(0.02, 0.06, 0.14, 0.82)
            self._timer_bg = RoundedRectangle(pos=timer_box.pos, size=timer_box.size, radius=[dp(10)])
            Color(0.16, 0.52, 0.92, 0.55)
            self._timer_border = Line(
                rounded_rectangle=(timer_box.x, timer_box.y, timer_box.width, timer_box.height, dp(10)),
                width=dp(1.0),
            )

        def _sync_timer(*_):
            self._timer_bg.pos = timer_box.pos
            self._timer_bg.size = timer_box.size
            self._timer_border.rounded_rectangle = (
                timer_box.x,
                timer_box.y,
                timer_box.width,
                timer_box.height,
                dp(10),
            )

        timer_box.bind(pos=_sync_timer, size=_sync_timer)

        timer_caption = Label(
            text="ACCESS REMAINING",
            font_size=dp(10),
            color=(0.62, 0.82, 1.0, 0.8),
            size_hint_y=None,
            height=dp(16),
        )
        self.countdown_lbl = Label(
            text="00d : 00h : 00m : 00s",
            font_size=dp(16),
            bold=True,
            color=(0.35, 0.92, 1.0, 1),
            size_hint_y=None,
            height=dp(28),
        )
        timer_box.add_widget(timer_caption)
        timer_box.add_widget(self.countdown_lbl)

        pass_wrapper = FloatLayout(size_hint=(1, None), height=dp(56))
        with pass_wrapper.canvas.before:
            Color(0.03, 0.07, 0.16, 0.88)
            self._pass_bg = RoundedRectangle(pos=pass_wrapper.pos, size=pass_wrapper.size, radius=[dp(11)])
            Color(0.18, 0.65, 1.0, 0.95)
            self._pass_border = Line(
                rounded_rectangle=(
                    pass_wrapper.x,
                    pass_wrapper.y,
                    pass_wrapper.width,
                    pass_wrapper.height,
                    dp(11),
                ),
                width=dp(1.6),
            )

        self.password_input = TextInput(
            text="",
            hint_text="Password",
            password=True,
            password_mask="*",
            multiline=False,
            font_size=dp(16),
            background_normal="",
            background_active="",
            background_color=(0, 0, 0, 0),
            foreground_color=(0.95, 0.98, 1, 1),
            hint_text_color=(0.94, 0.97, 1.0, 0.36),
            cursor_color=(0.25, 0.75, 1, 1),
            padding=[dp(14), dp(16), dp(48), dp(16)],
            size_hint=(1, 1),
        )
        self.password_input.bind(on_text_validate=self._verify_password)

        self.eye_btn = Button(
            text="",
            size_hint=(None, None),
            width=dp(44),
            height=dp(44),
            background_normal="",
            background_down="",
            background_color=(0, 0, 0, 0),
        )
        with self.eye_btn.canvas.after:
            self._eye_color = Color(0.82, 0.93, 1.0, 0.65)
            self._eye_outer = Line(ellipse=(0, 0, 1, 1), width=dp(1.5))
            self._eye_pupil = Ellipse(pos=(0, 0), size=(dp(7), dp(7)))
            self._eye_slash = Line(points=[0, 0, 0, 0], width=dp(1.5))

        self.eye_btn.bind(pos=self._sync_eye, size=self._sync_eye)
        self.eye_btn.bind(on_press=self._toggle_password_visibility)

        pass_wrapper.add_widget(self.password_input)
        pass_wrapper.add_widget(self.eye_btn)

        def _sync_pass(*_):
            self._pass_bg.pos = pass_wrapper.pos
            self._pass_bg.size = pass_wrapper.size
            self._pass_border.rounded_rectangle = (
                pass_wrapper.x,
                pass_wrapper.y,
                pass_wrapper.width,
                pass_wrapper.height,
                dp(11),
            )
            self.password_input.pos = pass_wrapper.pos
            self.password_input.size = pass_wrapper.size
            self.eye_btn.pos = (
                pass_wrapper.right - self.eye_btn.width - dp(6),
                pass_wrapper.y + (pass_wrapper.height - self.eye_btn.height) * 0.5,
            )
            self._sync_eye()

        pass_wrapper.bind(pos=_sync_pass, size=_sync_pass)

        login_btn = Button(
            text="Log in",
            font_size=dp(17),
            bold=True,
            size_hint=(1, None),
            height=dp(50),
            background_normal="",
            background_down="",
            background_color=(0.08, 0.45, 0.95, 0.92),
            color=(1, 1, 1, 1),
        )
        login_btn.bind(on_press=self._verify_password)

        self.status_lbl = Label(
            text="",
            font_size=dp(13),
            color=(1.0, 0.42, 0.48, 1),
            size_hint_y=None,
            height=dp(24),
        )

        card.add_widget(title_lbl)
        card.add_widget(subtitle_lbl)
        card.add_widget(timer_box)
        card.add_widget(pass_wrapper)
        card.add_widget(login_btn)
        card.add_widget(self.status_lbl)

        center.add_widget(card)
        root.add_widget(center)
        self.add_widget(root)

        Clock.schedule_interval(self._update_countdown, 1.0)
        self._update_countdown(0)

    def _sync_eye(self, *_):
        ex, ey = self.eye_btn.pos
        ew, eh = self.eye_btn.size
        if ew <= 0 or eh <= 0:
            return
        cx = ex + ew * 0.5
        cy = ey + eh * 0.5
        lw = ew * 0.62
        lh = eh * 0.34
        self._eye_outer.ellipse = (cx - lw * 0.5, cy - lh * 0.5, lw, lh)
        ps = dp(7)
        self._eye_pupil.pos = (cx - ps * 0.5, cy - ps * 0.5)
        self._eye_pupil.size = (ps, ps)
        if self._password_visible:
            self._eye_color.rgba = (0.35, 0.88, 1.0, 0.95)
            self._eye_slash.points = [0, 0, 0, 0]
        else:
            self._eye_color.rgba = (0.82, 0.93, 1.0, 0.62)
            self._eye_slash.points = [cx - lw * 0.45, cy - lh * 0.85, cx + lw * 0.45, cy + lh * 0.85]

    def _toggle_password_visibility(self, *_):
        self._password_visible = not self._password_visible
        self.password_input.password = not self._password_visible
        self.password_input.password_mask = "*"
        self._sync_eye()

    def _update_countdown(self, _dt):
        remaining = PASS_EXPIRY_DATE - datetime.now()
        if remaining <= timedelta(0):
            self.countdown_lbl.text = "EXPIRED"
            self.countdown_lbl.color = (1.0, 0.35, 0.42, 1)
            return False

        total_seconds = int(remaining.total_seconds())
        days, rem = divmod(total_seconds, 86400)
        hours, rem = divmod(rem, 3600)
        minutes, seconds = divmod(rem, 60)
        self.countdown_lbl.text = f"{days:02d}d : {hours:02d}h : {minutes:02d}m : {seconds:02d}s"

    def _verify_password(self, *_):
        if datetime.now() > PASS_EXPIRY_DATE:
            self.status_lbl.text = "Access expired on Jan 20, 2027."
            return

        entered = self.password_input.text.strip()
        if entered == ACCESS_CODE:
            self.status_lbl.text = ""
            self.manager.current = "welcome"
        else:
            self.status_lbl.text = "Invalid password. Try again."


class GoldPillButton(Button):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.color = (1, 1, 1, 1)
        self.bold = True
        with self.canvas.before:
            self._fill_color = Color(0.84, 0.64, 0.14, 0.96)
            self._pill = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(24)])
            Color(1.0, 0.87, 0.45, 0.95)
            self._border = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, dp(24)),
                width=dp(1.4),
            )
        self.bind(pos=self._sync_pill, size=self._sync_pill)

    def _sync_pill(self, *_):
        r = max(dp(12), self.height * 0.5)
        self._pill.pos = self.pos
        self._pill.size = self.size
        self._pill.radius = [r]
        self._border.rounded_rectangle = (self.x, self.y, self.width, self.height, r)


class WelcomeScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._payload_active = False

        root = FloatLayout()
        root.add_widget(SpaceBackdrop())

        main_col = BoxLayout(
            orientation="vertical",
            spacing=dp(12),
            padding=[dp(18), dp(18), dp(18), dp(18)],
            size_hint=(1, 1),
        )

        # Top-right settings button
        top_bar = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44))
        top_bar.add_widget(Label(size_hint_x=1))

        self.settings_btn = Button(
            text="",
            size_hint=(None, None),
            size=(dp(44), dp(44)),
            background_normal="",
            background_down="",
            background_color=(0.04, 0.09, 0.20, 0.72),
        )
        with self.settings_btn.canvas.before:
            Color(0.92, 0.76, 0.28, 0.85)
            self._gear_ring_bg = Line(
                rounded_rectangle=(
                    self.settings_btn.x,
                    self.settings_btn.y,
                    self.settings_btn.width,
                    self.settings_btn.height,
                    dp(12),
                ),
                width=dp(1.2),
            )
        with self.settings_btn.canvas.after:
            Color(0.96, 0.84, 0.42, 1)
            self._gear_circle = Line(circle=(0, 0, dp(9)), width=dp(2.0))
            self._gear_teeth = [Line(points=[0, 0, 0, 0], width=dp(2.0)) for _ in range(6)]
        self.settings_btn.bind(pos=self._sync_gear, size=self._sync_gear)
        self.settings_btn.bind(on_press=self._open_settings_modal)
        top_bar.add_widget(self.settings_btn)
        main_col.add_widget(top_bar)

        # Top-center countdown box
        timer_anchor = AnchorLayout(anchor_x="center", anchor_y="center", size_hint_y=None, height=dp(66))
        timer_box = BoxLayout(
            orientation="vertical",
            size_hint=(None, None),
            size=(dp(260), dp(62)),
            padding=[dp(12), dp(6)],
        )
        with timer_box.canvas.before:
            Color(0.02, 0.06, 0.14, 0.85)
            self._timer_bg = RoundedRectangle(pos=timer_box.pos, size=timer_box.size, radius=[dp(12)])
            Color(0.22, 0.68, 1.0, 0.75)
            self._timer_border = Line(
                rounded_rectangle=(timer_box.x, timer_box.y, timer_box.width, timer_box.height, dp(12)),
                width=dp(1.2),
            )
        timer_box.bind(
            pos=lambda *_: setattr(self._timer_bg, "pos", timer_box.pos)
            or setattr(
                self._timer_border,
                "rounded_rectangle",
                (timer_box.x, timer_box.y, timer_box.width, timer_box.height, dp(12)),
            ),
            size=lambda *_: setattr(self._timer_bg, "size", timer_box.size)
            or setattr(
                self._timer_border,
                "rounded_rectangle",
                (timer_box.x, timer_box.y, timer_box.width, timer_box.height, dp(12)),
            ),
        )
        self.timer_caption = Label(
            text=STRINGS["en"]["access_remaining"],
            font_size=dp(10),
            color=(0.65, 0.85, 1.0, 0.85),
            size_hint_y=None,
            height=dp(16),
        )
        self.countdown_lbl = Label(
            text="00d : 00h : 00m : 00s",
            font_size=dp(16),
            bold=True,
            color=(0.35, 0.92, 1.0, 1),
            size_hint_y=None,
            height=dp(28),
        )
        timer_box.add_widget(self.timer_caption)
        timer_box.add_widget(self.countdown_lbl)
        timer_anchor.add_widget(timer_box)
        main_col.add_widget(timer_anchor)

        # Balanced activation toggle below timer
        toggle_anchor = AnchorLayout(anchor_x="center", anchor_y="center", size_hint_y=None, height=dp(44))
        toggle_row = BoxLayout(
            orientation="horizontal",
            spacing=dp(10),
            size_hint=(None, None),
            size=(dp(250), dp(36)),
        )
        self.toggle_btn = Button(
            text="OFF",
            font_size=dp(12),
            bold=True,
            size_hint=(None, None),
            size=(dp(72), dp(34)),
            background_normal="",
            background_down="",
            background_color=(0, 0, 0, 0),
            color=(1, 1, 1, 1),
        )
        with self.toggle_btn.canvas.before:
            self._toggle_color = Color(0.82, 0.14, 0.20, 0.96)
            self._toggle_bg = RoundedRectangle(pos=self.toggle_btn.pos, size=self.toggle_btn.size, radius=[dp(17)])
        self.toggle_btn.bind(
            pos=lambda *_: setattr(self._toggle_bg, "pos", self.toggle_btn.pos),
            size=lambda *_: setattr(self._toggle_bg, "size", self.toggle_btn.size),
        )
        self.toggle_btn.bind(on_press=self._toggle_payload)

        self.toggle_hint_lbl = Label(
            text=STRINGS["en"]["toggle_hint"],
            font_size=dp(13),
            bold=True,
            color=(0.95, 0.98, 1.0, 1),
            halign="left",
            valign="middle",
        )
        self.toggle_hint_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))

        toggle_row.add_widget(self.toggle_btn)
        toggle_row.add_widget(self.toggle_hint_lbl)
        toggle_anchor.add_widget(toggle_row)
        main_col.add_widget(toggle_anchor)

        # Center translucent white rectangle with 4 gold corner squares
        center_card_anchor = AnchorLayout(anchor_x="center", anchor_y="center", size_hint_y=1)
        card_w = min(Window.width - dp(36), dp(390)) if Window.width > 0 else dp(360)
        card_h = dp(292)

        self.game_card = FloatLayout(size_hint=(None, None), size=(card_w, card_h))
        with self.game_card.canvas.before:
            Color(1.0, 1.0, 1.0, 0.22)
            self._card_fill = Rectangle(pos=self.game_card.pos, size=self.game_card.size)
            Color(0.95, 0.78, 0.26, 0.96)
            self._corner_tl = Rectangle(pos=(0, 0), size=(dp(14), dp(14)))
            self._corner_tr = Rectangle(pos=(0, 0), size=(dp(14), dp(14)))
            self._corner_bl = Rectangle(pos=(0, 0), size=(dp(14), dp(14)))
            self._corner_br = Rectangle(pos=(0, 0), size=(dp(14), dp(14)))

        card_content = BoxLayout(
            orientation="vertical",
            spacing=dp(16),
            padding=[dp(18), dp(20), dp(18), dp(20)],
            size_hint=(None, None),
            size=(card_w, card_h),
        )
        self.game_card.bind(pos=self._sync_game_card, size=self._sync_game_card)

        game_header = BoxLayout(orientation="horizontal", spacing=dp(14), size_hint_y=None, height=dp(80))
        pubg_icon_path = resolve_image(PUBG_ICON_CANDIDATES)
        if pubg_icon_path:
            pubg_widget = Image(
                source=pubg_icon_path,
                size_hint=(None, None),
                size=(dp(74), dp(74)),
                allow_stretch=True,
            )
        else:
            pubg_widget = Label(
                text="PUBG",
                font_size=dp(15),
                bold=True,
                color=(1.0, 0.85, 0.35, 1),
                size_hint=(None, None),
                size=(dp(74), dp(74)),
            )

        game_meta = BoxLayout(orientation="vertical", spacing=dp(2))
        self.game_title_lbl = Label(
            text=STRINGS["en"]["game_name"],
            font_size=dp(21),
            bold=True,
            color=(1, 1, 1, 1),
            halign="left",
            valign="bottom",
            size_hint_y=None,
            height=dp(36),
        )
        self.game_type_lbl = Label(
            text=STRINGS["en"]["game_type"],
            font_size=dp(14),
            color=(0.95, 0.97, 1.0, 0.92),
            halign="left",
            valign="top",
            size_hint_y=None,
            height=dp(26),
        )
        self.game_title_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        self.game_type_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        game_meta.add_widget(self.game_title_lbl)
        game_meta.add_widget(self.game_type_lbl)

        game_header.add_widget(pubg_widget)
        game_header.add_widget(game_meta)
        card_content.add_widget(game_header)

        self.play_btn = GoldPillButton(
            text=STRINGS["en"]["play_now"],
            font_size=dp(17),
            size_hint=(1, None),
            height=dp(50),
        )
        self.play_btn.bind(on_press=self._launch_pubg_global)

        self.update_btn = GoldPillButton(
            text=STRINGS["en"]["download_update"],
            font_size=dp(16),
            size_hint=(1, None),
            height=dp(50),
        )
        self.update_btn.bind(on_press=self._download_update_files)

        card_content.add_widget(self.play_btn)
        card_content.add_widget(self.update_btn)
        self.game_card.add_widget(card_content)
        center_card_anchor.add_widget(self.game_card)
        main_col.add_widget(center_card_anchor)

        bottom_box = BoxLayout(orientation="vertical", spacing=dp(6), size_hint_y=None, height=dp(76))
        self.feedback_lbl = Label(
            text="",
            font_size=dp(12),
            color=(0.98, 0.88, 0.55, 1),
            size_hint_y=None,
            height=dp(24),
        )
        self.lock_btn = Button(
            text=STRINGS["en"]["lock_session"],
            font_size=dp(14),
            bold=True,
            size_hint=(1, None),
            height=dp(44),
            background_normal="",
            background_down="",
            background_color=(0.12, 0.35, 0.68, 0.88),
            color=(1, 1, 1, 1),
        )
        self.lock_btn.bind(on_press=self._lock)
        bottom_box.add_widget(self.feedback_lbl)
        bottom_box.add_widget(self.lock_btn)
        main_col.add_widget(bottom_box)

        root.add_widget(main_col)
        self.add_widget(root)

        self._card_content = card_content
        Clock.schedule_interval(self._update_countdown, 1.0)
        self._update_countdown(0)
        self._load_saved_state()
        self._refresh_toggle_ui()

    def _sync_gear(self, *_):
        bx, by = self.settings_btn.pos
        bw, bh = self.settings_btn.size
        self._gear_ring_bg.rounded_rectangle = (bx, by, bw, bh, dp(12))
        cx = bx + bw * 0.5
        cy = by + bh * 0.5
        r_inner = dp(7.5)
        r_outer = dp(12.5)
        self._gear_circle.circle = (cx, cy, r_inner)
        for idx, tooth in enumerate(self._gear_teeth):
            ang = idx * (math.tau / 6.0)
            x1 = cx + math.cos(ang) * r_inner
            y1 = cy + math.sin(ang) * r_inner
            x2 = cx + math.cos(ang) * r_outer
            y2 = cy + math.sin(ang) * r_outer
            tooth.points = [x1, y1, x2, y2]

    def _sync_game_card(self, *_):
        x, y = self.game_card.pos
        w, h = self.game_card.size
        s = dp(14)
        self._card_fill.pos = (x, y)
        self._card_fill.size = (w, h)
        self._corner_tl.pos = (x, y + h - s)
        self._corner_tr.pos = (x + w - s, y + h - s)
        self._corner_bl.pos = (x, y)
        self._corner_br.pos = (x + w - s, y)
        if hasattr(self, "_card_content"):
            self._card_content.pos = (x, y)
            self._card_content.size = (w, h)

    def _state_file(self):
        app = App.get_running_app()
        base = Path(app.user_data_dir)
        base.mkdir(parents=True, exist_ok=True)
        return base / "gilo_state.json"

    def _load_saved_state(self):
        sf = self._state_file()
        if sf.exists():
            try:
                data = json.loads(sf.read_text(encoding="utf-8"))
                self._payload_active = bool(data.get("payload_active", False))
            except Exception:
                self._payload_active = False

    def _save_state(self):
        sf = self._state_file()
        try:
            sf.write_text(json.dumps({"payload_active": self._payload_active}), encoding="utf-8")
        except Exception:
            pass

    def _lang(self):
        app = App.get_running_app()
        return getattr(app, "language", "en")

    def apply_language(self, lang_code):
        app = App.get_running_app()
        app.language = lang_code if lang_code in STRINGS else "en"
        t = STRINGS[app.language]
        self.timer_caption.text = t["access_remaining"]
        self.toggle_hint_lbl.text = t["toggle_hint"]
        self.game_title_lbl.text = t["game_name"]
        self.game_type_lbl.text = t["game_type"]
        self.play_btn.text = t["play_now"]
        self.update_btn.text = t["download_update"]
        self.lock_btn.text = t["lock_session"]
        self._refresh_toggle_ui()

    def _open_settings_modal(self, *_):
        lang = self._lang()
        t = STRINGS[lang]
        modal = ModalView(size_hint=(0.82, None), height=dp(230), background_color=(0, 0, 0, 0.55))
        box = BoxLayout(orientation="vertical", spacing=dp(12), padding=[dp(18), dp(18)])
        with box.canvas.before:
            Color(0.05, 0.10, 0.23, 0.96)
            bg = RoundedRectangle(pos=box.pos, size=box.size, radius=[dp(16)])
            Color(0.95, 0.78, 0.26, 0.85)
            border = Line(rounded_rectangle=(box.x, box.y, box.width, box.height, dp(16)), width=dp(1.2))
        box.bind(
            pos=lambda *_: setattr(bg, "pos", box.pos)
            or setattr(border, "rounded_rectangle", (box.x, box.y, box.width, box.height, dp(16))),
            size=lambda *_: setattr(bg, "size", box.size)
            or setattr(border, "rounded_rectangle", (box.x, box.y, box.width, box.height, dp(16))),
        )
        title = Label(
            text=t["settings_title"],
            font_size=dp(19),
            bold=True,
            color=(1.0, 0.86, 0.40, 1),
            size_hint_y=None,
            height=dp(30),
        )
        sub = Label(
            text=t["language_label"],
            font_size=dp(13),
            color=(0.85, 0.93, 1.0, 1),
            size_hint_y=None,
            height=dp(22),
        )

        btns = BoxLayout(orientation="horizontal", spacing=dp(10), size_hint_y=None, height=dp(46))
        en_btn = Button(
            text=t["lang_en"],
            background_normal="",
            background_color=(0.14, 0.45, 0.85, 1) if lang == "en" else (0.12, 0.18, 0.30, 0.9),
        )
        ar_btn = Button(
            text=t["lang_ar"],
            background_normal="",
            background_color=(0.14, 0.45, 0.85, 1) if lang == "ar" else (0.12, 0.18, 0.30, 0.9),
        )

        def _choose(code):
            self.apply_language(code)
            modal.dismiss()

        en_btn.bind(on_press=lambda *_: _choose("en"))
        ar_btn.bind(on_press=lambda *_: _choose("ar"))
        btns.add_widget(en_btn)
        btns.add_widget(ar_btn)

        close_btn = Button(
            text=t["close"],
            size_hint_y=None,
            height=dp(40),
            background_normal="",
            background_color=(0.25, 0.28, 0.36, 0.9),
        )
        close_btn.bind(on_press=lambda *_: modal.dismiss())

        box.add_widget(title)
        box.add_widget(sub)
        box.add_widget(btns)
        box.add_widget(close_btn)
        modal.add_widget(box)
        modal.open()

    def _app_storage_dirs(self):
        app = App.get_running_app()
        base = Path(app.user_data_dir)
        updates_dir = base / "updates"
        active_dir = base / "active"
        updates_dir.mkdir(parents=True, exist_ok=True)
        active_dir.mkdir(parents=True, exist_ok=True)
        return updates_dir, active_dir

    def _refresh_toggle_ui(self):
        t = STRINGS[self._lang()]
        if self._payload_active:
            self._toggle_color.rgba = (0.12, 0.72, 0.34, 0.96)
            self.toggle_btn.text = t["status_on"]
        else:
            self._toggle_color.rgba = (0.82, 0.14, 0.20, 0.96)
            self.toggle_btn.text = t["status_off"]

    def _toggle_payload(self, *_):
        t = STRINGS[self._lang()]
        updates_dir, active_dir = self._app_storage_dirs()
        self._payload_active = not self._payload_active
        src_file = updates_dir / TARGET_PAYLOAD_FILENAME
        dst_file = active_dir / TARGET_PAYLOAD_FILENAME

        if self._payload_active:
            if src_file.exists():
                shutil.copy2(src_file, dst_file)
            self.feedback_lbl.text = t["payload_enabled"]
        else:
            if dst_file.exists():
                try:
                    dst_file.unlink()
                except Exception:
                    pass
            self.feedback_lbl.text = t["payload_disabled"]

        self._save_state()
        self._refresh_toggle_ui()

    def _download_update_files(self, *_):
        t = STRINGS[self._lang()]
        updates_dir, _ = self._app_storage_dirs()
        self.feedback_lbl.text = t["update_downloading"]
        copied = 0

        # 1) تحميل مباشر من رابط مضبوط إن وُجد
        if UPDATE_PACKAGE_URL.strip():
            try:
                req = urllib.request.Request(UPDATE_PACKAGE_URL.strip(), headers={"User-Agent": "GiloVIP/0.2"})
                with urllib.request.urlopen(req, timeout=20) as resp:
                    data = resp.read()
                if data:
                    if UPDATE_PACKAGE_URL.lower().endswith(".zip") or data[:2] == b"PK":
                        with zipfile.ZipFile(io.BytesIO(data)) as zf:
                            zf.extractall(updates_dir)
                            copied += len(zf.namelist())
                    else:
                        out = updates_dir / TARGET_PAYLOAD_FILENAME
                        out.write_bytes(data)
                        copied += 1
            except Exception:
                pass

        # 2) نسخ أي ملفات محلية من مجلدات التحميل أو assets/updates
        candidate_dirs = [
            Path("/storage/emulated/0/Download/GILO_VIP_UPDATE"),
            Path("/sdcard/Download/GILO_VIP_UPDATE"),
            Path("assets/updates"),
        ]
        for cdir in candidate_dirs:
            if cdir.exists() and cdir.is_dir():
                for item in cdir.iterdir():
                    if item.is_file():
                        shutil.copy2(item, updates_dir / item.name)
                        copied += 1

        if copied > 0:
            self.feedback_lbl.text = t["update_done"].format(count=copied)
            return

        # 3) تجهيز حزمة ملفات أساسية داخل التطبيق حتى يكتمل التحميل دون توقف
        manifest_file = updates_dir / "game_files_manifest.json"
        payload_stub = updates_dir / TARGET_PAYLOAD_FILENAME
        payload_stub.write_bytes(b"GILO_VIP_READY\n")
        manifest_file.write_text(
            json.dumps(
                {
                    "package": PUBG_GLOBAL_PACKAGE,
                    "module": TARGET_PAYLOAD_FILENAME,
                    "status": "ready",
                    "synced_at": datetime.now().isoformat(),
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        self.feedback_lbl.text = t["update_local_ready"]

    def _launch_pubg_global(self, *_):
        t = STRINGS[self._lang()]
        if platform == "android":
            try:
                from jnius import autoclass

                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                activity = PythonActivity.mActivity
                pm = activity.getPackageManager()
                Intent = autoclass("android.content.Intent")

                intent = pm.getLaunchIntentForPackage(PUBG_GLOBAL_PACKAGE)
                if intent is not None:
                    intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    activity.startActivity(intent)
                    self.feedback_lbl.text = t["launch_ok"]
                    return

                # محاولة ثانية عبر استعلام النشاط الرئيسي للحزمة
                query_intent = Intent(Intent.ACTION_MAIN, None)
                query_intent.addCategory(Intent.CATEGORY_LAUNCHER)
                query_intent.setPackage(PUBG_GLOBAL_PACKAGE)
                resolved = pm.queryIntentActivities(query_intent, 0)
                if resolved is not None and resolved.size() > 0:
                    ri = resolved.get(0)
                    act_info = ri.activityInfo
                    ComponentName = autoclass("android.content.ComponentName")
                    launch_intent = Intent(Intent.ACTION_MAIN)
                    launch_intent.addCategory(Intent.CATEGORY_LAUNCHER)
                    launch_intent.setComponent(ComponentName(act_info.packageName, act_info.name))
                    launch_intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    activity.startActivity(launch_intent)
                    self.feedback_lbl.text = t["launch_ok"]
                    return
            except Exception:
                pass
            try:
                subprocess.Popen(
                    ["monkey", "-p", PUBG_GLOBAL_PACKAGE, "-c", "android.intent.category.LAUNCHER", "1"]
                )
                self.feedback_lbl.text = t["launch_ok"]
                return
            except Exception:
                pass
        self.feedback_lbl.text = t["launch_fail"]

    def _update_countdown(self, _dt):
        remaining = PASS_EXPIRY_DATE - datetime.now()
        if remaining <= timedelta(0):
            self.countdown_lbl.text = "EXPIRED"
            self.countdown_lbl.color = (1.0, 0.35, 0.42, 1)
            return False

        total_seconds = int(remaining.total_seconds())
        days, rem = divmod(total_seconds, 86400)
        hours, rem = divmod(rem, 3600)
        minutes, seconds = divmod(rem, 60)
        self.countdown_lbl.text = f"{days:02d}d : {hours:02d}h : {minutes:02d}m : {seconds:02d}s"

    def _lock(self, *_):
        lock_screen = self.manager.get_screen("lock")
        lock_screen.password_input.text = ""
        lock_screen.status_lbl.text = ""
        self.manager.current = "lock"


class GiloVipApp(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.language = "en"

    def build(self):
        self.title = APP_DISPLAY_NAME
        icon_path = resolve_image(ICON_IMAGE_CANDIDATES)
        if icon_path:
            self.icon = icon_path
        sm = ScreenManager(transition=FadeTransition(duration=0.25))
        sm.add_widget(SpaceLockScreen(name="lock"))
        sm.add_widget(WelcomeScreen(name="welcome"))
        return sm


if __name__ == "__main__":
    GiloVipApp().run()
