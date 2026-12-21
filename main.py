import math
import random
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
from kivy.uix.screenmanager import FadeTransition, Screen, ScreenManager
from kivy.uix.textinput import TextInput

APP_DISPLAY_NAME = "GILO VIP"
ACCESS_CODE = "GILO-VIP"
PASS_EXPIRY_DATE = datetime(2027, 1, 20, 23, 59, 59)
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

        def _sync_eye(*_):
            ex, ey = self.eye_btn.pos
            ew, eh = self.eye_btn.size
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

        self.eye_btn.bind(pos=_sync_eye, size=_sync_eye)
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
            _sync_eye()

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

    def _toggle_password_visibility(self, *_):
        self._password_visible = not self._password_visible
        self.password_input.password = not self._password_visible
        self.password_input.password_mask = "*"
        current = self.password_input.text
        self.password_input.text = ""
        self.password_input.text = current
        self.eye_btn.dispatch("on_size")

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


class WelcomeScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = FloatLayout()
        root.add_widget(SpaceBackdrop())

        center = AnchorLayout(anchor_x="center", anchor_y="center", padding=[dp(24), dp(28)])
        panel = BoxLayout(
            orientation="vertical",
            spacing=dp(14),
            padding=[dp(24), dp(28)],
            size_hint=(None, None),
            width=min(Window.width - dp(40), dp(360)) if Window.width > 0 else dp(340),
            height=dp(230),
        )

        with panel.canvas.before:
            Color(0.04, 0.09, 0.22, 0.82)
            self._bg = RoundedRectangle(pos=panel.pos, size=panel.size, radius=[dp(18)])
            Color(0.25, 0.75, 1.0, 0.65)
            self._border = Line(
                rounded_rectangle=(panel.x, panel.y, panel.width, panel.height, dp(18)),
                width=dp(1.3),
            )

        def _sync(*_):
            self._bg.pos = panel.pos
            self._bg.size = panel.size
            self._border.rounded_rectangle = (panel.x, panel.y, panel.width, panel.height, dp(18))

        panel.bind(pos=_sync, size=_sync)

        welcome_lbl = Label(
            text="GILO MOD",
            font_size=dp(30),
            bold=True,
            color=(0.45, 0.92, 1.0, 1),
            size_hint_y=None,
            height=dp(50),
        )
        info_lbl = Label(
            text="Access Granted — GILO VIP Active",
            font_size=dp(14),
            color=(0.86, 0.95, 1.0, 0.9),
            size_hint_y=None,
            height=dp(30),
        )
        lock_btn = Button(
            text="Lock Session",
            font_size=dp(15),
            bold=True,
            size_hint=(1, None),
            height=dp(46),
            background_normal="",
            background_down="",
            background_color=(0.12, 0.35, 0.68, 0.9),
            color=(1, 1, 1, 1),
        )
        lock_btn.bind(on_press=self._lock)

        panel.add_widget(welcome_lbl)
        panel.add_widget(info_lbl)
        panel.add_widget(lock_btn)
        center.add_widget(panel)
        root.add_widget(center)
        self.add_widget(root)

    def _lock(self, *_):
        lock_screen = self.manager.get_screen("lock")
        lock_screen.password_input.text = ""
        lock_screen.status_lbl.text = ""
        self.manager.current = "lock"


class GiloVipApp(App):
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
