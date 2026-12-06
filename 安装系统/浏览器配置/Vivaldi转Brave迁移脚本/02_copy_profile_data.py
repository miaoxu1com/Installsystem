# -*- coding: utf-8 -*-
"""第 2 步：迁移历史记录、图标、Local Storage、扩展数据。

用法：关闭 Brave 后执行 python 02_copy_profile_data.py
说明：Cookie 不在这里处理（要按目标浏览器的密钥重新加密），见 03_migrate_cookies.py。
"""
import os
import shutil
import sqlite3
from pathlib import Path

import config

# 直接覆盖的文件
PLAIN_FILES = ['History', 'Favicons', 'Visited Links']

# 需要按扩展 ID 迁移的数据目录
EXT_DATA_DIRS = ['Local Extension Settings', 'Sync Extension Settings']


def favicon_version(db):
    try:
        con = sqlite3.connect(Path(db).as_uri() + '?mode=ro&immutable=1', uri=True)
        row = con.execute("select value from meta where key='version'").fetchone()
        con.close()
        return row[0] if row else None
    except Exception:
        return None


def main():
    config.require_target_closed()
    src = config.source_profile()
    dst = config.target_profile()
    if not os.path.isdir(src):
        raise SystemExit('源配置目录不存在: ' + src)
    os.makedirs(dst, exist_ok=True)

    print('== 覆盖数据库文件 ==')
    for name in PLAIN_FILES:
        s, d = os.path.join(src, name), os.path.join(dst, name)
        if not os.path.exists(s):
            print('  [缺失]', name)
            continue
        for suffix in ('', '-wal', '-shm', '-journal'):
            if os.path.exists(d + suffix):
                os.remove(d + suffix)
        shutil.copy2(s, d)
        print('  [已复制]', name)

    sv, dv = favicon_version(os.path.join(src, 'Favicons')), favicon_version(os.path.join(dst, 'Favicons'))
    if sv and dv and sv != dv:
        print('  [注意] Favicons schema 版本不一致: 源=%s 目标=%s，图标可能不显示' % (sv, dv))

    print('== Local Storage ==')
    s = os.path.join(src, 'Local Storage')
    d = os.path.join(dst, 'Local Storage')
    if os.path.isdir(s):
        n = config.merge_copy_dir(s, d)
        print('  [已复制] %d 个文件' % n)
    else:
        print('  [缺失] Local Storage')

    print('== 扩展数据（按扩展 ID） ==')
    ext_root = os.path.join(src, 'Extensions')
    ids = [x for x in os.listdir(ext_root)] if os.path.isdir(ext_root) else []
    copied = 0
    for eid in ids:
        for dirname in EXT_DATA_DIRS:
            s = os.path.join(src, dirname, eid)
            d = os.path.join(dst, dirname, eid)
            if os.path.isdir(s):
                copied += config.merge_copy_dir(s, d)
        # IndexedDB: chrome-extension_<id>_0.indexeddb.leveldb / .blob
        idb_src = os.path.join(src, 'IndexedDB')
        idb_dst = os.path.join(dst, 'IndexedDB')
        prefix = 'chrome-extension_%s_0' % eid
        if os.path.isdir(idb_src):
            for name in os.listdir(idb_src):
                if name.startswith(prefix):
                    copied += config.merge_copy_dir(
                        os.path.join(idb_src, name), os.path.join(idb_dst, name))
    print('  [已复制] 扩展数据文件 %d 个，扩展共 %d 个' % (copied, len(ids)))

    print('完成。扩展源码请用 04_stage_extensions.py 暂存后再手动加载。')


if __name__ == '__main__':
    main()
