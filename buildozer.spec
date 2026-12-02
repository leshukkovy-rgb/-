[app]
# Название приложения и его упаковка
title = Калькулятор гибки
package.name = bendingcalc
package.domain = org.bendingcalc

# Версия — меняйте при каждом обновлении (1.0, 1.1, 2.0...)
version = 1.0

# Файлы, попадающие в APK: главный скрипт обязателен
source.include_exts = py,png,jpg,kv,atlas,json
source.main = main.py

# Библиотеки Python, которые нужно упаковать
requirements = python3,kivy

# Android-настройки (оставлено по умолчанию, при желании правится)
android.api = 31
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a,armeabi-v7a
android.allow_backup = True

# Ориентация: portrait — вертикальный экран
orientation = portrait

# Полноэкранный режим
fullscreen = 0

# Явный список разрешений не нужен: приложение работает офлайн,
# ничего на телефоне не читает и никуда не ходит

#
# Строки ниже — стандартные секции buildozer; менять не требуется
#

[buildozer]
log_level = 2
warn_on_root = 1

[pluggable]

# EOF
