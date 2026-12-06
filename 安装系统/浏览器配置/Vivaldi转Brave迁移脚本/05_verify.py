# -*- coding: utf-8 -*-
"""第 5 步：校验迁移结果（只读，可在 Brave 运行时执行）。

用法：python 05_verify.py
"""
import base64
import json
import os
import shutil
import sqlite3
import tempfile

import win32crypt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import config


def load_key(user_data):
    state = os.path.join(user_data, 'Local State')
    data = json.loads(open(state, encoding='utf-8', errors='replace').read())
    blob = base64.b64decode(data['os_crypt']['encrypted_key'])
    if blob[:5] == b'DPAPI':
        blob = blob[5:]
    return win32crypt.CryptUnprotectData(blob, None, None, None, 0)[1]


def can_decrypt(blob, key):
    if not blob:
        return True
    if blob[:3] != b'v10':
        return True
    try:
        AESGCM(key).decrypt(blob[3:15], blob[15:], None)
        return True
    except Exception:
        return False


def snapshot(db):
    tmp = os.path.join(tempfile.mkdtemp(), os.path.basename(db))
    try:
        shutil.copy2(db, tmp)
    except PermissionError:
        raise RuntimeError('数据库被占用（浏览器可能正在运行），关闭后可读取')
    return tmp


def count_urls(db):
    try:
        con = sqlite3.connect(snapshot(db))
        n = con.execute('select count(*) from urls').fetchone()[0]
        con.close()
        return n
    except Exception as e:
        return 'ERR:%s' % e


def cookie_stats(db, key):
    try:
        con = sqlite3.connect(snapshot(db))
        total = con.execute('select count(*) from cookies').fetchone()[0]
        hosts = con.execute('select count(distinct host_key) from cookies').fetchone()[0]
        good = sum(1 for (v,) in con.execute('select encrypted_value from cookies')
                   if can_decrypt(v, key))
        con.close()
        return total, hosts, good
    except Exception as e:
        raise RuntimeError(e)


def main():
    src_user = config.expand(config.SOURCE_USER_DATA)
    dst_user = config.target_user_data()
    src = os.path.join(src_user, 'Default')
    dst = os.path.join(dst_user, 'Default')

    print('== 历史记录 ==')
    print('  源:', count_urls(os.path.join(src, 'History')))
    print('  目标:', count_urls(os.path.join(dst, 'History')))

    print('== Cookie ==')
    for label, user, base in (('源', src_user, src), ('目标', dst_user, dst)):
        try:
            total, hosts, good = cookie_stats(os.path.join(base, 'Network', 'Cookies'), load_key(user))
            print('  %s: 总数=%d 站点=%d 可解密=%d' % (label, total, hosts, good))
        except Exception as e:
            print('  %s: 无法读取（%s）' % (label, e))

    print('== 扩展 ==')
    for label, base in (('源', src), ('目标', dst)):
        root = os.path.join(base, 'Extensions')
        n = len([x for x in os.listdir(root) if os.path.isdir(os.path.join(root, x))]) if os.path.isdir(root) else 0
        print('  %s Extensions 目录: %d 个' % (label, n))
    try:
        data = json.loads(open(os.path.join(dst, 'Secure Preferences'), encoding='utf-8', errors='replace').read())
        settings = data.get('extensions', {}).get('settings', {})
        unpacked = [k for k, v in settings.items() if v.get('location') == 4]
        print('  目标已登记扩展: %d 个（其中解压加载 %d 个）' % (len(settings), len(unpacked)))
    except Exception as e:
        print('  目标 Secure Preferences 读取失败:', e)
    staging = config.expand(config.EXTENSION_STAGING_DIR)
    n = len([x for x in os.listdir(staging) if os.path.isdir(os.path.join(staging, x))]) if os.path.isdir(staging) else 0
    print('  暂存目录: %d 个 (%s)' % (n, staging))


if __name__ == '__main__':
    main()
