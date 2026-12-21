import hashlib
import json
import time
from pathlib import Path

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput


SESSION_PATH = Path("loader_session.json")
ALLOWED_HASH = hashlib.sha256("TEST-KEY-138".encode("utf-8")).hexdigest()


class LoaderRoot(BoxLayout):
    def __init__(self, **kwargs) -> None:
        super().__init__(orientation="vertical", padding=24, spacing=14, **kwargs)
        self.status = Label(text="Hackethics138 Loader", size_hint_y=None, height=60)
        self.key_input = TextInput(hint_text="أدخل مفتاح الدخول", multiline=False, password=True)
        self.submit_btn = Button(text="تحقق وفتح", size_hint_y=None, height=90)
        self.submit_btn.bind(on_press=self.verify_key)

        self.add_widget(self.status)
        self.add_widget(self.key_input)
        self.add_widget(self.submit_btn)

        if self._has_valid_session():
            self._unlock_ui()

    def _has_valid_session(self) -> bool:
        if not SESSION_PATH.exists():
            return False
        try:
            data = json.loads(SESSION_PATH.read_text(encoding="utf-8"))
            return time.time() < data.get("expires_at", 0)
        except Exception:
            return False

    def verify_key(self, _instance) -> None:
        digest = hashlib.sha256(self.key_input.text.strip().encode("utf-8")).hexdigest()
        if digest != ALLOWED_HASH:
            self.status.text = "مفتاح غير صالح"
            return
        SESSION_PATH.write_text(
            json.dumps({"expires_at": time.time() + 3600}),
            encoding="utf-8",
        )
        self._unlock_ui()

    def _unlock_ui(self) -> None:
        self.clear_widgets()
        self.add_widget(Label(text="الجلسة مفعلة - قائمة الأدوات المحلية"))
        self.add_widget(Button(text="فحص مساحة التخزين (محلي)", on_press=lambda *_: self._show_info()))

    def _show_info(self) -> None:
        self.clear_widgets()
        self.add_widget(Label(text="الوضع المحلي جاهز بدون أي موديولات خارجية"))


class HackethicsLoaderApp(App):
    def build(self):
        return LoaderRoot()


if __name__ == "__main__":
    HackethicsLoaderApp().run()
