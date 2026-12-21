import os
from pathlib import Path
from kivy.app import App
from kivy.clock import mainthread
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.utils import platform

TARGET_PACKAGE = "com.tencent.ig"
DEFAULT_BG = "#040a16"


def _copy_to_clipboard(text: str) -> None:
    try:
        from kivy.core.clipboard import Clipboard
        Clipboard.copy(text)
    except Exception:
        pass


def _show_toast_or_status(message: str, status_callback=None) -> None:
    @mainthread
    def _update():
        if callable(status_callback):
            status_callback(message)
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

    _update()


def _check_manifest_queries_hint() -> str:
    """معلومة تشخيصية سريعة للمستخدم داخل التطبيق (لا تغني عن فحص aapt2 في APK)."""
    if platform != "android":
        return "وضع المعاينة (غير أندرويد)"
    try:
        from jnius import autoclass

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        activity = PythonActivity.mActivity
        if activity is None:
            return "النشاط غير متاح"
        pm = activity.getPackageManager()
        info = pm.getLaunchIntentForPackage(TARGET_PACKAGE)
        if info is not None:
            return f"الحزمة {TARGET_PACKAGE} مرئية لـ PackageManager"
        return f"الحزمة {TARGET_PACKAGE} غير مرئية (تحقق من <queries> أو التثبيت)"
    except Exception as exc:
        return f"تعذر فحص الرؤية: {exc}"


def launch_pubg_global(
    package_name: str = TARGET_PACKAGE,
    status_callback=None,
    detail_callback=None,
) -> bool:
    if platform != "android":
        msg = "تشغيل اللعبة متاح على أندرويد فقط."
        _show_toast_or_status(msg, status_callback)
        if callable(detail_callback):
            detail_callback("Platform != android")
        return False

    try:
        from jnius import autoclass

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")

        activity = PythonActivity.mActivity
        if activity is None:
            msg = "تعذر الوصول إلى نشاط التطبيق الحالي."
            _show_toast_or_status(msg, status_callback)
            if callable(detail_callback):
                detail_callback("PythonActivity.mActivity is None")
            return False

        pm = activity.getPackageManager()

        # 1) المحاولة الأساسية عبر PackageManager (تعتمد على <queries> في AndroidManifest.xml)
        launch_intent = pm.getLaunchIntentForPackage(package_name)
        if launch_intent is not None:
            launch_intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            activity.startActivity(launch_intent)
            _show_toast_or_status("جاري فتح PUBG Mobile Global...", status_callback)
            if callable(detail_callback):
                detail_callback(f"Launched via getLaunchIntentForPackage({package_name})")
            return True

        # 2) محاولة احتياطية صريحة عبر MAIN / LAUNCHER
        fallback_intent = Intent(Intent.ACTION_MAIN)
        fallback_intent.addCategory(Intent.CATEGORY_LAUNCHER)
        fallback_intent.setPackage(package_name)
        fallback_intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)

        if fallback_intent.resolveActivity(pm) is not None:
            activity.startActivity(fallback_intent)
            _show_toast_or_status("جاري فتح اللعبة...", status_callback)
            if callable(detail_callback):
                detail_callback(f"Launched via MAIN/LAUNCHER fallback({package_name})")
            return True

        # 3) توجيه المستخدم إلى المتجر إذا لم تكن الحزمة ظاهرة أو غير مثبتة
        market_intent = Intent(
            Intent.ACTION_VIEW,
            Uri.parse(f"market://details?id={package_name}"),
        )
        market_intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        activity.startActivity(market_intent)
        _show_toast_or_status(
            "اللعبة غير ظاهرة أو غير مثبتة؛ تم فتح المتجر.",
            status_callback,
        )
        if callable(detail_callback):
            detail_callback(f"Fallback to market://details?id={package_name}")
        return False

    except Exception as exc:
        err_text = f"{type(exc).__name__}: {exc}"
        if "ActivityNotFoundException" in err_text:
            msg = (
                f"ActivityNotFoundException: تعذر العثور على نشاط التشغيل ({package_name}). "
                "تحقق من <queries> في AndroidManifest.xml أو مساحة المستخدم."
            )
        else:
            msg = f"فشل الإطلاق: {exc}"
        _show_toast_or_status(msg, status_callback)
        if callable(detail_callback):
            detail_callback(err_text)
        return False


class GiloVipRoot(BoxLayout):
    status_text = StringProperty("جاهز — اضغط Play Now لتشغيل PUBG Mobile Global")
    detail_text = StringProperty("")

    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=dp(20), spacing=dp(14), **kwargs)
        self._build_background()
        self._build_ui()
        self.refresh_visibility_status()

    def _build_background(self) -> None:
        bg_path = Path("assets/space_bg.jpg")
        with self.canvas.before:
            Color(0.015, 0.04, 0.09, 1)
            self._bg_rect = Rectangle(pos=self.pos, size=self.size)

        self.bind(pos=self._sync_bg, size=self._sync_bg)

        if bg_path.exists():
            bg_img = Image(
                source=str(bg_path),
                allow_stretch=True,
                keep_ratio=False,
                opacity=0.35,
                size_hint=(1, 1),
                pos_hint={"x": 0, "y": 0},
            )
            self.add_widget(bg_img)

    def _sync_bg(self, instance, value) -> None:
        self._bg_rect.pos = instance.pos
        self._bg_rect.size = instance.size

    def _build_ui(self) -> None:
        header = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(68), spacing=dp(12))
        icon_path = Path("assets/app_icon.png")
        if icon_path.exists():
            header.add_widget(Image(source=str(icon_path), size_hint_x=None, width=dp(64)))

        title = Label(
            text="GILO VIP",
            font_size=dp(28),
            bold=True,
            halign="left",
            valign="middle",
        )
        title.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        header.add_widget(title)
        self.add_widget(header)

        self.status_label = Label(
            text=self.status_text,
            font_size=dp(16),
            halign="center",
            valign="middle",
        )
        self.status_label.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        self.add_widget(self.status_label)

        self.detail_label = Label(
            text=self.detail_text,
            font_size=dp(13),
            color=(0.75, 0.85, 1, 1),
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(56),
        )
        self.detail_label.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        self.add_widget(self.detail_label)

        play_btn = Button(
            text="Play Now",
            font_size=dp(20),
            bold=True,
            size_hint_y=None,
            height=dp(60),
        )
        play_btn.bind(on_release=self.on_play_now_pressed)
        self.add_widget(play_btn)

        actions = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(46), spacing=dp(10))
        check_btn = Button(text="فحص الرؤية", font_size=dp(14))
        check_btn.bind(on_release=lambda *_: self.refresh_visibility_status())

        copy_btn = Button(text="نسخ التفاصيل", font_size=dp(14))
        copy_btn.bind(on_release=self.on_copy_details)

        actions.add_widget(check_btn)
        actions.add_widget(copy_btn)
        self.add_widget(actions)

    def on_status_text(self, instance, value: str) -> None:
        if hasattr(self, "status_label"):
            self.status_label.text = value

    def on_detail_text(self, instance, value: str) -> None:
        if hasattr(self, "detail_label"):
            self.detail_label.text = value

    def refresh_visibility_status(self) -> None:
        hint = _check_manifest_queries_hint()
        self.detail_text = hint

    def on_copy_details(self, instance=None) -> None:
        payload = f"{self.status_text}\n{self.detail_text}".strip()
        _copy_to_clipboard(payload)
        _show_toast_or_status("تم نسخ تفاصيل الحالة.", lambda m: setattr(self, "status_text", m))

    def on_play_now_pressed(self, instance=None) -> None:
        launch_pubg_global(
            package_name=TARGET_PACKAGE,
            status_callback=lambda msg: setattr(self, "status_text", msg),
            detail_callback=lambda det: setattr(self, "detail_text", det),
        )


class GiloVipApp(App):
    def build(self):
        self.title = "GILO VIP"
        kv_file = Path("gilovip.kv")
        if kv_file.exists():
            Builder.load_file(str(kv_file))
        return GiloVipRoot()


if __name__ == "__main__":
    if os.environ.get("KIVY_NO_CONSOLELOG") is None:
        os.environ["KIVY_NO_CONSOLELOG"] = "0"
    Window.softinput_mode = "below_target"
    GiloVipApp().run()
