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
from kivy.uix.textinput import TextInput

ACCESS_CODE = "GILO-VIP"
PASS_EXPIRY_DATE = datetime(2027, 1, 20, 23, 59, 59)

BASE_DIR = Path(__file__).parent
SPACE_IMAGE_PATH = BASE_DIR / "assets" / "space_bg.jpg"


def format_remaining(delta: timedelta) -> str:
    total_seconds = int(delta.total_seconds())
    if total_seconds <= 0:
        return "00d : 00h : 00m : 00s"
    days, rem = divmod(total_seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, seconds = divmod(rem, 60)
    return f"{days:02d}d : {hours:02d}h : {minutes:02d}m : {seconds:02d}s"


class AnimatedSpaceBackground(FloatLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._stars = []
        self._phase = 0.0

        with self.canvas.before:
            Color(0.015, 0.03, 0.075, 1)
            self._base_rect = Rectangle(pos=self.pos, size=self.size)

            Color(0.04, 0.16, 0.36, 0.45)
            self._nebula_1 = Ellipse(pos=self.pos, size=self.size)

            Color(0.02, 0.30, 0.56, 0.25)
            self._nebula_2 = Ellipse(pos=self.pos, size=self.size)

            rng = random.Random(138)
            for _ in range(75):
                rx = rng.random()
                ry = rng.random()
                radius = rng.uniform(1.2, 3.8)
                speed = rng.uniform(0.004, 0.016)
                alpha = rng.uniform(0.25, 0.92)
                col = Color(0.68, 0.88, 1.0, alpha)
                dot = Ellipse(pos=(0, 0), size=(dp(radius), dp(radius)))
                self._stars.append([rx, ry, speed, alpha, col, dot])

        if SPACE_IMAGE_PATH.exists():
            self.bg_image = Image(
                source=str(SPACE_IMAGE_PATH),
                allow_stretch=True,
                keep_ratio=False,
                opacity=0.62,
                size_hint=(1, 1),
            )
            self.add_widget(self.bg_image)
        else:
            self.bg_image = None

        with self.canvas.after:
            Color(0.01, 0.03, 0.08, 0.35)
            self._overlay = Rectangle(pos=self.pos, size=self.size)

        self.bind(pos=self._sync_layout, size=self._sync_layout)
        Clock.schedule_interval(self._animate, 1 / 24)

    def _sync_layout(self, *_):
        x, y = self.pos
        w, h = self.size
        self._base_rect.pos = (x, y)
        self._base_rect.size = (w, h)
        self._overlay.pos = (x, y)
        self._overlay.size = (w, h)

        self._nebula_1.pos = (x - w * 0.15, y + h * 0.42)
        self._nebula_1.size = (w * 0.95, h * 0.65)
        self._nebula_2.pos = (x + w * 0.25, y - h * 0.12)
        self._nebula_2.size = (w * 0.88, h * 0.56)

        if self.bg_image is not None:
            self.bg_image.pos = (x, y)
            self.bg_image.size = (w, h)

    def _animate(self, dt):
        self._phase += dt * 1.4
        x, y = self.pos
        w, h = self.size

        pulse = 0.04 * math.sin(self._phase)
        self._nebula_1.pos = (x - w * (0.15 + pulse), y + h * (0.42 + pulse * 0.5))
        self._nebula_2.pos = (x + w * (0.25 - pulse), y - h * (0.12 + pulse * 0.5))

        for star in self._stars:
            rx, ry, speed, base_alpha, col, dot = star
            rx = (rx + speed * dt) % 1.0
            star[0] = rx
            twinkle = 0.25 * math.sin(self._phase * 2.0 + rx * 25.0)
            col.a = max(0.12, min(0.95, base_alpha + twinkle))
            dot.pos = (x + rx * w, y + ry * h)


class SpaceLockScreen(FloatLayout):
    def __init__(self, on_unlock, **kwargs):
        super().__init__(**kwargs)
        self.on_unlock = on_unlock

        self.add_widget(AnimatedSpaceBackground())

        # Top countdown timer
        top_box = AnchorLayout(anchor_x="center", anchor_y="top", padding=[dp(16), dp(28), dp(16), dp(0)])
        timer_card = BoxLayout(
            orientation="vertical",
            size_hint=(None, None),
            width=dp(290),
            height=dp(62),
            padding=[dp(12), dp(6)],
        )
        with timer_card.canvas.before:
            Color(0.03, 0.08, 0.18, 0.78)
            self._timer_bg = RoundedRectangle(pos=timer_card.pos, size=timer_card.size, radius=[dp(12)])
            Color(0.22, 0.68, 1.0, 0.85)
            self._timer_border = Line(
                rounded_rectangle=(timer_card.x, timer_card.y, timer_card.width, timer_card.height, dp(12)),
                width=dp(1.2),
            )

        def _sync_timer(*_):
            self._timer_bg.pos = timer_card.pos
            self._timer_bg.size = timer_card.size
            self._timer_border.rounded_rectangle = (
                timer_card.x,
                timer_card.y,
                timer_card.width,
                timer_card.height,
                dp(12),
            )

        timer_card.bind(pos=_sync_timer, size=_sync_timer)

        self.timer_title = Label(
            text="PASSWORD EXPIRES IN",
            font_size=dp(10),
            bold=True,
            color=(0.55, 0.82, 1.0, 0.95),
            size_hint_y=None,
            height=dp(18),
        )
        self.timer_value = Label(
            text=format_remaining(PASS_EXPIRY_DATE - datetime.now()),
            font_size=dp(17),
            bold=True,
            color=(1, 1, 1, 1),
            size_hint_y=None,
            height=dp(28),
        )
        timer_card.add_widget(self.timer_title)
        timer_card.add_widget(self.timer_value)
        top_box.add_widget(timer_card)
        self.add_widget(top_box)

        # Center password box & smaller login button
        center = AnchorLayout(anchor_x="center", anchor_y="center")
        card = BoxLayout(
            orientation="vertical",
            spacing=dp(16),
            size_hint=(None, None),
            width=dp(310),
            height=dp(165),
        )

        pass_wrapper = FloatLayout(size_hint=(1, None), height=dp(54))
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
            hint_text="Password",
            password=True,
            multiline=False,
            font_size=dp(16),
            background_normal="",
            background_active="",
            background_color=(0, 0, 0, 0),
            foreground_color=(0.95, 0.98, 1, 1),
            hint_text_color=(0.56, 0.72, 0.90, 0.82),
            cursor_color=(0.25, 0.75, 1, 1),
            padding=[dp(14), dp(15)],
            size_hint=(1, 1),
        )
        self.password_input.bind(on_text_validate=self._verify_password)
        pass_wrapper.add_widget(self.password_input)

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

        pass_wrapper.bind(pos=_sync_pass, size=_sync_pass)

        btn_anchor = AnchorLayout(anchor_x="center", anchor_y="center", size_hint=(1, None), height=dp(46))
        self.login_btn = Button(
            text="Log in",
            font_size=dp(15),
            bold=True,
            size_hint=(None, None),
            width=dp(185),
            height=dp(42),
            background_normal="",
            background_color=(0.04, 0.10, 0.20, 0.92),
            color=(1, 1, 1, 1),
        )
        with self.login_btn.canvas.after:
            Color(0.20, 0.68, 1.0, 1)
            self._btn_border = Line(
                rounded_rectangle=(
                    self.login_btn.x,
                    self.login_btn.y,
                    self.login_btn.width,
                    self.login_btn.height,
                    dp(9),
                ),
                width=dp(1.5),
            )

        def _sync_btn(*_):
            self._btn_border.rounded_rectangle = (
                self.login_btn.x,
                self.login_btn.y,
                self.login_btn.width,
                self.login_btn.height,
                dp(9),
            )

        self.login_btn.bind(pos=_sync_btn, size=_sync_btn, on_press=self._verify_password)
        btn_anchor.add_widget(self.login_btn)

        self.status_label = Label(
            text="",
            font_size=dp(13),
            bold=True,
            color=(0.45, 0.82, 1.0, 1),
            size_hint=(1, None),
            height=dp(24),
        )

        card.add_widget(pass_wrapper)
        card.add_widget(btn_anchor)
        card.add_widget(self.status_label)
        center.add_widget(card)
        self.add_widget(center)

        Clock.schedule_interval(self._update_countdown, 1)

    def _is_password_expired(self) -> bool:
        return datetime.now() >= PASS_EXPIRY_DATE

    def _update_countdown(self, *_):
        remaining = PASS_EXPIRY_DATE - datetime.now()
        if remaining.total_seconds() <= 0:
            self.timer_title.text = "STATUS"
            self.timer_value.text = "EXPIRED"
            self.timer_value.color = (1.0, 0.35, 0.35, 1)
        else:
            self.timer_value.text = format_remaining(remaining)

    def _verify_password(self, *_):
        entered = self.password_input.text.strip()
        if self._is_password_expired():
            self.status_label.color = (1.0, 0.35, 0.35, 1)
            self.status_label.text = "Password disabled"
            self.password_input.text = ""
            return

        if entered == ACCESS_CODE:
            self.status_label.color = (0.35, 0.92, 0.72, 1)
            self.status_label.text = "Access granted"
            Clock.schedule_once(lambda *_: self.on_unlock(), 0.25)
        else:
            self.status_label.color = (1.0, 0.45, 0.45, 1)
            self.status_label.text = "Incorrect password"
            self.password_input.text = ""


class GiloModScreen(FloatLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.add_widget(AnimatedSpaceBackground())

        top_anchor = AnchorLayout(
            anchor_x="center",
            anchor_y="top",
            padding=[dp(20), dp(54), dp(20), dp(0)],
        )
        banner = BoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            height=dp(74),
            padding=[dp(18), dp(12)],
        )
        with banner.canvas.before:
            Color(0.03, 0.09, 0.21, 0.82)
            self._banner_bg = RoundedRectangle(pos=banner.pos, size=banner.size, radius=[dp(16)])
            Color(0.24, 0.72, 1.0, 0.92)
            self._banner_border = Line(
                rounded_rectangle=(banner.x, banner.y, banner.width, banner.height, dp(16)),
                width=dp(1.5),
            )

        def _sync_banner(*_):
            self._banner_bg.pos = banner.pos
            self._banner_bg.size = banner.size
            self._banner_border.rounded_rectangle = (
                banner.x,
                banner.y,
                banner.width,
                banner.height,
                dp(16),
            )

        banner.bind(pos=_sync_banner, size=_sync_banner)

        welcome_label = Label(
            text="Welcome to GILO MOD",
            font_size=dp(22),
            bold=True,
            color=(1, 1, 1, 1),
        )
        banner.add_widget(welcome_label)
        top_anchor.add_widget(banner)
        self.add_widget(top_anchor)


class HackethicsLoaderApp(App):
    def build(self):
        Window.clearcolor = (0.015, 0.03, 0.075, 1)
        self.root_container = FloatLayout()
        self.root_container.add_widget(SpaceLockScreen(on_unlock=self.open_gilo_mod))
        return self.root_container

    def open_gilo_mod(self):
        self.root_container.clear_widgets()
        self.root_container.add_widget(GiloModScreen())


if __name__ == "__main__":
    HackethicsLoaderApp().run()
