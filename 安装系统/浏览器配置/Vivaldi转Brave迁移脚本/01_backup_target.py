# -*- coding: utf-8 -*-
"""第 1 步：备份 Brave 的现有数据（迁移前先跑）。

用法：关闭 Brave 后双击，或 python 01_backup_target.py
备份位置：%LOCALAPPDATA%\\BraveSoftware\\Brave-Origin-Backup-<时间戳>\\
"""
import os
import shutil
import time

import config

FILES = [
    ('Local State', config.target_user_data()),
    (os.path.join('Default', 'Network', 'Cookies'), config.target_user_data()),
    (os.path.join('Default', 'History'), config.target_user_data()),
    (os.path.join('Default', 'Preferences'), config.target_user_data()),
    (os.path.join('Default', 'Secure Preferences'), config.target_user_data()),
]


def main():
    config.require_target_closed()
    stamp = time.strftime('%Y%m%d-%H%M%S')
    dest = os.path.join(
        os.path.dirname(config.target_user_data()),
        'Brave-Origin-Backup-' + stamp)
    print('备份到:', dest)

    for rel, base in FILES:
        src = os.path.join(base, rel)
        out = os.path.join(dest, rel)
        if not os.path.exists(src):
            print('  [缺失]', rel)
            continue
        os.makedirs(os.path.dirname(out), exist_ok=True)
        shutil.copy2(src, out)
        for suffix in ('-wal', '-shm'):
            extra = src + suffix
            if os.path.exists(extra):
                shutil.copy2(extra, out + suffix)
        print('  [已备份]', rel)

    print('完成。回滚时把备份目录覆盖回 User Data 即可。')


if __name__ == '__main__':
    main()
