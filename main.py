import random
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput

ACCESS_CODE = "1234"  # Change the password as needed


class SpaceLockScreen(FloatLayout):
    def __init__(self, on_unlock, **kwargs):
        super().__init__(**kwargs)
        self.on_unlock = on_unlock
        self._stars = []

        with self.canvas.before:
            # Space background: deep black with dark blue tones
            Color(0.02, 0.04, 0.09, 1)
            self._bg_main = Rectangle(pos=self.pos, size=self.size)

            Color(0.05, 0.14, 0.30, 0.55)
            self._nebula_top = Ellipse(pos=self.pos, size=self.size)

            Color(0.03, 0.24, 0.45, 0.28)
            self._nebula_bottom = Ellipse(pos=self.pos, size=self.size)

            rng = random.Random(42)
            for _ in range(55):
                alpha = rng.uniform(0.25, 0.85)
                size = rng.uniform(1.5, 3.6)
                c = Color(0.75, 0.90, 1.0, alpha)
                e = Ellipse(pos=(0, 0), size=(dp(size), dp(size)))
                self._stars.append((rng.random(), rng.random(), c, e))

        self.bind(pos=self._update_space, size=self._update_space)

        # Center container
        center = AnchorLayout(anchor_x="center", anchor_y="center")
        card = BoxLayout(
            orientation="vertical",
            spacing=dp(16),
            size_hint=(None, None),
            width=dp(300),
            height=dp(160),
        )

        # Medium-sized password box with a blue border
        pass_wrapper = FloatLayout(size_hint=(1, None), height=dp(52))
        with pass_wrapper.canvas.before:
            Color(0.04, 0.08, 0.17, 0.92)
            self._pass_bg = RoundedRectangle(pos=pass_wrapper.pos, size=pass_wrapper.size, radius=[dp(10)])
            Color(0.18, 0.62, 1.0, 0.95)
            self._pass_border = Line(
                rounded_rectangle=(
                    pass_wrapper.x,
                    pass_wrapper.y,
                    pass_wrapper.width,
                    pass_wrapper.height,
                    dp(10),
                ),
                width=dp(1.5),
            )

        self.password_input = TextInput(
            hint_text="Password",
            password=True,
            multiline=False,
            font_size=dp(16),
            background_normal="",
            background_active="",
            background_color=(0, 0, 0, 0),
            foreground_color=(0.94, 0.97, 1, 1),
            hint_text_color=(0.52, 0.68, 0.86, 0.8),
            cursor_color=(0.25, 0.72, 1, 1),
            padding=[dp(14), dp(14)],
            size_hint=(1, 1),
        )
        pass_wrapper.add_widget(self.password_input)

        def _sync_pass(*_):
            self._pass_bg.pos = pass_wrapper.pos
            self._pass_bg.size = pass_wrapper.size
            self._pass_border.rounded_rectangle = (
                pass_wrapper.x,
                pass_wrapper.y,
                pass_wrapper.width,
                pass_wrapper.height,
                dp(10),
            )

        pass_wrapper.bind(pos=_sync_pass, size=_sync_pass)

        # Login button: smaller than password box, white text, blue border
        btn_anchor = AnchorLayout(anchor_x="center", anchor_y="center", size_hint=(1, None), height=dp(44))
        self.login_btn = Button(
            text="Log in",
            font_size=dp(15),
            bold=True,
            size_hint=(None, None),
            width=dp(185),
            height=dp(42),
            background_normal="",
            background_color=(0.05, 0.11, 0.22, 0.95),
            color=(1, 1, 1, 1),
        )
        with self.login_btn.canvas.after:
            Color(0.20, 0.66, 1.0, 1)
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

        self.login_btn.bind(pos=_sync_btn, size=_sync_btn, on_press=self._check_password)
        btn_anchor.add_widget(self.login_btn)

        # Compact status message below the button
        self.status_label = Label(
            text="",
            font_size=dp(12),
            color=(0.45, 0.80, 1.0, 1),
            size_hint=(1, None),
            height=dp(20),
        )

        card.add_widget(pass_wrapper)
        card.add_widget(btn_anchor)
        card.add_widget(self.status_label)
        center.add_widget(card)
        self.add_widget(center)

    def _update_space(self, *_):
        w, h = self.size
        x, y = self.pos
        self._bg_main.pos = (x, y)
        self._bg_main.size = (w, h)
        self._nebula_top.pos = (x - w * 0.15, y + h * 0.45)
        self._nebula_top.size = (w * 0.9, h * 0.65)
        self._nebula_bottom.pos = (x + w * 0.25, y - h * 0.15)
        self._nebula_bottom.size = (w * 0.85, h * 0.55)
        for rx, ry, _, star in self._stars:
            star.pos = (x + rx * w, y + ry * h)

    def _check_password(self, *_):
        if self.password_input.text.strip() == ACCESS_CODE:
            self.status_label.text = "Unlocked"
            Clock.schedule_once(lambda *_: self.on_unlock(), 0.25)
        else:
            self.status_label.text = "Incorrect password"
            self.password_input.text = ""


class MainDashboard(FloatLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(0.03, 0.05, 0.11, 1)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync, size=self._sync)

        box = BoxLayout(orientation="vertical", padding=dp(24), spacing=dp(16))
        title = Label(
            text="HackethicsLoader",
            font_size=dp(24),
            bold=True,
            color=(0.35, 0.78, 1, 1),
        )
        subtitle = Label(
            text="Access granted.",
            font_size=dp(15),
            color=(0.85, 0.92, 1, 1),
        )
        box.add_widget(title)
        box.add_widget(subtitle)
        self.add_widget(box)

    def _sync(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size


class HackethicsLoaderApp(App):
    def build(self):
        Window.clearcolor = (0.02, 0.04, 0.09, 1)
        self.root_container = FloatLayout()
        self.root_container.add_widget(SpaceLockScreen(on_unlock=self.open_dashboard))
        return self.root_container

    def open_dashboard(self):
        self.root_container.clear_widgets()
        self.root_container.add_widget(MainDashboard())


if __name__ == "__main__":
    HackethicsLoaderApp().run()
