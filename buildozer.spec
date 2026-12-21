[app]
title = GILO VIP
package.name = gilovip
package.domain = org.gilovip138
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,ttf
icon.filename = %(source.dir)s/assets/app_icon.png
presplash.filename = %(source.dir)s/assets/space_bg.jpg
presplash.color = #040a16
android.queries_packages = com.tencent.ig
version = 0.2
requirements = python3,kivy
orientation = portrait
fullscreen = 0
android.permissions = INTERNET
android.api = 34
android.minapi = 21
android.sdk = 34
android.ndk = 25b
android.buildtools_version = 34.0.0
android.accept_sdk_license = True
android.archs = arm64-v8a

[buildozer]
log_level = 2
warn_on_root = 1
