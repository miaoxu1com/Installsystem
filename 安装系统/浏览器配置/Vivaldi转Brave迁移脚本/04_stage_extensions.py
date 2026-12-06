# -*- coding: utf-8 -*-
"""第 4 步：把源浏览器的扩展源码暂存成可读文件夹，便于手动“加载已解压的扩展程序”。

用法：python 04_stage_extensions.py
输出：config.EXTENSION_STAGING_DIR\\01-扩展名、02-扩展名 ……
说明：扩展 manifest.json 里带原始 key，所以加载后扩展 ID 与源浏览器一致，
      已迁移的扩展数据（Local Extension Settings 等）可以直接接上。
"""
import json
import os
import re
import shutil

import config


def resolve_name(manifest, ext_dir):
    name = manifest.get('name', '')
    m = re.match(r'^__MSG_(.+)__$', name)
    if not m:
        return name or 'unknown'
    msg_key = m.group(1)
    locale = manifest.get('default_locale', 'en')
    msg_file = os.path.join(ext_dir, '_locales', locale, 'messages.json')
    try:
        messages = json.loads(open(msg_file, encoding='utf-8-sig').read())
        for key, val in messages.items():
            if key.lower() == msg_key.lower():
                return val.get('message', msg_key)
    except Exception:
        pass
    return msg_key


def safe(name):
    return re.sub(r'[<>:"/\\|?*]', '_', name).strip() or 'unknown'


def load_enabled_ids():
    """从源浏览器的 Secure Preferences 读取已启用扩展 ID；读不到则返回空集合。"""
    path = os.path.join(config.source_profile(), 'Secure Preferences')
    try:
        data = json.loads(open(path, encoding='utf-8', errors='replace').read())
        settings = data.get('extensions', {}).get('settings', {})
        return {eid for eid, v in settings.items() if not v.get('disable_reasons')}
    except Exception:
        return None


def main():
    src_root = os.path.join(config.source_profile(), 'Extensions')
    out_root = config.expand(config.EXTENSION_STAGING_DIR)
    if not os.path.isdir(src_root):
        raise SystemExit('源扩展目录不存在: ' + src_root)
    os.makedirs(out_root, exist_ok=True)

    enabled = load_enabled_ids()
    skipped = []
    exts = []
    for eid in sorted(os.listdir(src_root)):
        ext_dir = os.path.join(src_root, eid)
        if not os.path.isdir(ext_dir):
            continue
        if enabled is not None and eid not in enabled:
            skipped.append(eid)
            continue
        versions = [v for v in os.listdir(ext_dir) if os.path.isdir(os.path.join(ext_dir, v))]
        if not versions:
            continue
        ver = sorted(versions)[-1]
        src = os.path.join(ext_dir, ver)
        try:
            manifest = json.loads(open(os.path.join(src, 'manifest.json'), encoding='utf-8-sig').read())
        except Exception as e:
            print('[跳过] %s: %s' % (eid, e))
            continue
        exts.append((eid, ver, resolve_name(manifest, src), src, 'key' in manifest))

    for i, (eid, ver, name, src, has_key) in enumerate(exts, 1):
        dst = os.path.join(out_root, '%02d-%s' % (i, safe(name)))
        shutil.copytree(src, dst, dirs_exist_ok=True)
        print('%02d  %-28s  ID=%s  v%s  key=%s' % (i, name, eid, ver, '有' if has_key else '无'))

    print('\n共 %d 个扩展，已暂存到: %s' % (len(exts), out_root))
    if skipped:
        print('跳过 %d 个未启用扩展: %s' % (len(skipped), ', '.join(skipped)))
    print('打开 brave://extensions -> 开发者模式 -> 加载已解压的扩展程序，逐个选择上面的文件夹。')


if __name__ == '__main__':
    main()
