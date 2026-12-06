# -*- coding: utf-8 -*-
"""Vivaldi -> Brave Origin 迁移：公共路径与工具。

换浏览器只改「SOURCE / TARGET」两个名字即可，其余脚本不用动。
运行环境：Windows + Python 3.8+，需要 pywin32、cryptography。
"""
import os
import subprocess
import sys

# 常用浏览器的 User Data 路径与进程名预设
PRESETS = {
    'vivaldi-portable': {
        # 便携版：路径取决于安装位置，换目录时改这里
        'user_data': r'E:\浏览器\Application\Vivaldi\User Data',
        'process': 'vivaldi.exe',
    },
    'vivaldi': {
        'user_data': r'%LOCALAPPDATA%\Vivaldi\User Data',
        'process': 'vivaldi.exe',
    },
    'brave-origin': {
        'user_data': r'%LOCALAPPDATA%\BraveSoftware\Brave-Origin\User Data',
        'process': 'brave.exe',
    },
    'brave': {
        'user_data': r'%LOCALAPPDATA%\BraveSoftware\Brave-Browser\User Data',
        'process': 'brave.exe',
    },
    'chrome': {
        'user_data': r'%LOCALAPPDATA%\Google\Chrome\User Data',
        'process': 'chrome.exe',
    },
    'edge': {
        'user_data': r'%LOCALAPPDATA%\Microsoft\Edge\User Data',
        'process': 'msedge.exe',
    },
    'chromium': {
        'user_data': r'%LOCALAPPDATA%\Chromium\User Data',
        'process': 'chromium.exe',
    },
}

# ==== 迁移方向：只改这两行 ====
SOURCE = 'vivaldi-portable'
TARGET = 'brave-origin'

SOURCE_USER_DATA = PRESETS[SOURCE]['user_data']
TARGET_USER_DATA = PRESETS[TARGET]['user_data']
TARGET_PROCESS_NAME = PRESETS[TARGET]['process']

# 扩展源码暂存目录（默认为目标浏览器名-ext，可自行修改）
EXTENSION_STAGING_DIR = r'E:\浏览器\%s-ext' % TARGET

# ==== 如需完全手动指定，取消注释并修改下面几行（会覆盖上面的预设）====
# SOURCE_USER_DATA = r'E:\浏览器\Application\Vivaldi\User Data'
# TARGET_USER_DATA = r'%LOCALAPPDATA%\BraveSoftware\Brave-Origin\User Data'
# TARGET_PROCESS_NAME = 'brave.exe'
# EXTENSION_STAGING_DIR = r'E:\浏览器\brave-origin-ext'


def expand(path):
    return os.path.expandvars(path)


def source_profile():
    return os.path.join(expand(SOURCE_USER_DATA), 'Default')


def target_profile():
    return os.path.join(expand(TARGET_USER_DATA), 'Default')


def target_user_data():
    return expand(TARGET_USER_DATA)


def target_running():
    try:
        out = subprocess.run(
            ['tasklist', '/FI', 'IMAGENAME eq %s' % TARGET_PROCESS_NAME],
            capture_output=True, text=True, errors='ignore')
        return TARGET_PROCESS_NAME.lower() in (out.stdout or '').lower()
    except Exception:
        return False


def require_target_closed():
    if target_running():
        print('[中止] %s 正在运行，请完全退出（含后台驻留）后再执行。' % TARGET_PROCESS_NAME)
        sys.exit(1)


def merge_copy_dir(src, dst):
    """把 src 目录内容合并复制到 dst，已存在的同名文件覆盖。"""
    import shutil
    os.makedirs(dst, exist_ok=True)
    n = 0
    for root, dirs, files in os.walk(src):
        rel = os.path.relpath(root, src)
        out = dst if rel == '.' else os.path.join(dst, rel)
        os.makedirs(out, exist_ok=True)
        for f in files:
            s = os.path.join(root, f)
            d = os.path.join(out, f)
            try:
                shutil.copy2(s, d)
                n += 1
            except Exception as e:
                print('  [跳过] %s: %s' % (s, e))
    return n
