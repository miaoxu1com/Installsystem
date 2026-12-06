# -*- coding: utf-8 -*-
"""第 3 步：迁移 Cookie（关键难点）。

为什么不能直接复制 Network\\Cookies：
  Chromium 每个浏览器配置用自己 Local State 里的密钥（DPAPI 保护）加密 Cookie。
  Vivaldi 的密文到 Brave 里解不开，Brave 启动时会直接把这些 Cookie 删掉。

本脚本做的事：
  1. 用源浏览器密钥解密每一条 Cookie；
  2. 用目标浏览器密钥重新加密；
  3. 写入目标 Cookies 数据库（同键覆盖，保留 Brave 自己新增的 Cookie）；
  4. 跳过已过期条目，并在写入前自动备份目标库。

用法：完全退出 Brave 后执行 python 03_migrate_cookies.py
"""
import base64
import json
import os
import secrets
import shutil
import sqlite3
import time
from pathlib import Path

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


def decrypt(blob, key):
    if not blob:
        return None
    if blob[:3] != b'v10':          # v20 等新格式不在本脚本处理范围
        return None
    try:
        return AESGCM(key).decrypt(blob[3:15], blob[15:], None)
    except Exception:
        return None


def encrypt(plain, key):
    nonce = secrets.token_bytes(12)
    return b'v10' + nonce + AESGCM(key).encrypt(nonce, plain, None)


def main():
    config.require_target_closed()

    src_user = config.expand(config.SOURCE_USER_DATA)
    dst_user = config.target_user_data()
    src_db = os.path.join(src_user, 'Default', 'Network', 'Cookies')
    dst_db = os.path.join(dst_user, 'Default', 'Network', 'Cookies')
    if not os.path.exists(src_db) or not os.path.exists(dst_db):
        raise SystemExit('找不到 Cookies 数据库，请检查 config.py 路径')

    key_src = load_key(src_user)
    key_dst = load_key(dst_user)

    # 写入前备份目标库
    stamp = time.strftime('%Y%m%d-%H%M%S')
    backup = os.path.join(os.path.dirname(dst_user), 'Brave-Origin-Cookies-Backup-' + stamp)
    os.makedirs(backup, exist_ok=True)
    for suffix in ('', '-wal', '-shm'):
        p = dst_db + suffix
        if os.path.exists(p):
            shutil.copy2(p, os.path.join(backup, os.path.basename(p)))
    print('备份目标 Cookies ->', backup)

    dst = sqlite3.connect(dst_db, timeout=10)
    dst.execute('PRAGMA wal_checkpoint(TRUNCATE)')
    cols = [r[1] for r in dst.execute('pragma table_info(cookies)')]
    exists = set(dst.execute(
        'select host_key, top_frame_site_key, has_cross_site_ancestor, name, path, '
        'source_scheme, source_port from cookies').fetchall())

    src = sqlite3.connect(Path(src_db).as_uri() + '?mode=ro&immutable=1', uri=True)
    rows = src.execute('select %s from cookies' % ','.join(cols)).fetchall()
    src.close()

    now = int((time.time() + 11644473600) * 1_000_000)
    out, replaced, expired, bad = [], 0, 0, 0
    for row in rows:
        d = dict(zip(cols, row))
        if d['has_expires'] and d['expires_utc'] and d['expires_utc'] <= now:
            expired += 1
            continue
        if d.get('value'):
            pass                                  # 明文 Cookie，原样写入
        else:
            plain = decrypt(d['encrypted_value'], key_src)
            if plain is None:
                bad += 1
                continue
            d['encrypted_value'] = encrypt(plain, key_dst)
        k = (d['host_key'], d['top_frame_site_key'], d['has_cross_site_ancestor'],
             d['name'], d['path'], d['source_scheme'], d['source_port'])
        if k in exists:
            replaced += 1
        out.append(tuple(d[c] for c in cols))

    dst.executemany(
        'insert or replace into cookies (%s) values (%s)' % (
            ','.join(cols), ','.join('?' * len(cols))), out)
    dst.commit()
    dst.execute('PRAGMA wal_checkpoint(TRUNCATE)')

    total = dst.execute('select count(*) from cookies').fetchone()[0]
    hosts = dst.execute('select count(distinct host_key) from cookies').fetchone()[0]
    ok = sum(1 for (v,) in dst.execute('select encrypted_value from cookies')
             if not v or decrypt(v, key_dst) is not None)
    dst.close()

    print('源 Cookie=%d 导入=%d (覆盖=%d) 过期跳过=%d 解不开=%d'
          % (len(rows), len(out), replaced, expired, bad))
    print('目标库现有 Cookie=%d，站点=%d，可用=%d' % (total, hosts, ok))


if __name__ == '__main__':
    main()
