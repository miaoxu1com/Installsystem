# Vivaldi → Brave Origin 迁移脚本（Agent 使用说明）

本目录用于把**源 Chromium 浏览器**（当前配置为 Vivaldi）的历史记录、网站图标、Cookie、
Local Storage、扩展数据与扩展源码迁移到**目标 Chromium 浏览器**（当前配置为 Brave Origin）。
脚本已在 2026-12-06 的一次真实迁移中验证。

> Agent 执行前先读「关键事实」，不要尝试绕开 Cookie 重加密步骤。

## 1. 前置条件

- Windows 10/11，Python 3.8+
- 依赖：`pywin32`、`cryptography`（已安装可用 `python -c "import win32crypt, cryptography"` 检查）
- 磁盘空间：目标扩展源码约 130 MB + 备份约 65 MB
- **目标浏览器必须完全退出**（含后台驻留），执行 01/02/03 前必须满足：
  ```
  tasklist /FI "IMAGENAME eq brave.exe"
  ```
  有输出就退出浏览器后重试（进程名以 `config.py` 的 `TARGET_PROCESS_NAME` 为准）。脚本会自动检查并中止。
- 源浏览器建议也退出（避免数据库 WAL 未落盘）。

## 2. 执行顺序

在本目录下依次执行：

```powershell
cd C:\Users\mx\Desktop\Vivaldi转Brave迁移脚本
python 01_backup_target.py
python 02_copy_profile_data.py
python 03_migrate_cookies.py
python 04_stage_extensions.py
python 05_verify.py
```

各步骤作用与预期输出：

| 步骤 | 作用 | 成功标志 |
|---|---|---|
| 01 | 备份目标 `Local State`、`Cookies`、`History`、`Preferences` | 输出「完成」，生成 `Brave-Origin-Backup-<时间戳>` |
| 02 | 覆盖 History/Favicons/Visited Links，合并 Local Storage 与扩展数据 | 输出各文件「已复制」 |
| 03 | 解密源 Cookie → 用目标密钥重加密 → 写入目标库 | 打印 `过期跳过`、`解不开=0`，且 `可用` 接近 `总数` |
| 04 | 把**已启用**扩展源码复制成 `01-名称` 文件夹 | 列出 11 个左右扩展及 ID，并提示跳过的禁用扩展 |
| 05 | 只读校验 | 历史/ Cookie / 扩展数量，目标 Cookie `可解密` = `总数` |

## 3. 配置

只修改 [config.py](config.py) 顶部的两个名字：

```python
SOURCE = 'vivaldi-portable'   # 源浏览器
TARGET = 'brave-origin'       # 目标浏览器
```

内置预设：

| 预设名 | User Data 路径 | 进程名 |
|---|---|---|
| `vivaldi-portable` | `E:\浏览器\Application\Vivaldi\User Data` | `vivaldi.exe` |
| `vivaldi` | `%LOCALAPPDATA%\Vivaldi\User Data` | `vivaldi.exe` |
| `brave-origin` | `%LOCALAPPDATA%\BraveSoftware\Brave-Origin\User Data` | `brave.exe` |
| `brave` | `%LOCALAPPDATA%\BraveSoftware\Brave-Browser\User Data` | `brave.exe` |
| `chrome` | `%LOCALAPPDATA%\Google\Chrome\User Data` | `chrome.exe` |
| `edge` | `%LOCALAPPDATA%\Microsoft\Edge\User Data` | `msedge.exe` |
| `chromium` | `%LOCALAPPDATA%\Chromium\User Data` | `chromium.exe` |

其它可覆盖项（取消注释即可）：

- `SOURCE_USER_DATA` / `TARGET_USER_DATA`：完全自定义路径
- `TARGET_PROCESS_NAME`：检查是否退出的进程名
- `EXTENSION_STAGING_DIR`：扩展源码暂存目录，默认 `E:\浏览器\<目标名>-ext`

所有脚本都从 `config.py` 取路径，不要在各脚本里硬编码。

## 4. 关键事实（务必遵守）

1. **Cookie 不能直接复制 `Network\Cookies` 文件。**
   Chromium 每个浏览器配置用自己 `Local State` 中的密钥（Windows DPAPI 保护）加密 Cookie。
   直接复制后目标浏览器解不开，且**启动时会把这些行直接删除**。必须用 `03` 重新加密。
2. `03` 只支持 `v10` 格式；遇到 `v20`（App-Bound 加密）会跳过并计入 `解不开`。
3. `03` 会覆盖目标库中同名 Cookie（`host_key + top_frame_site_key + has_cross_site_ancestor + name + path + source_scheme + source_port`），
   保留目标浏览器独有的 Cookie；写入前自动备份到 `Brave-Origin-Cookies-Backup-<时间戳>`。
4. **不要修改目标的 `Secure Preferences`**：扩展设置受 MAC 保护，手改会被重置。扩展安装交给浏览器自己做。
5. 扩展源码目录里的 `manifest.json` 自带原始 `key`，所以“加载已解压”后扩展 ID 与源浏览器一致，
   已迁移的 `Local Extension Settings` / `IndexedDB` 能直接接上。不要删除/移动 `EXTENSION_STAGING_DIR`。
6. `04` 只复制源 `Secure Preferences` 中 `disable_reasons` 为空的扩展；读不到该文件时复制全部。
7. 扩展安装是**手动步骤**：`brave://extensions` → 开启开发者模式 → 加载已解压的扩展程序 → 逐个选择暂存目录下的文件夹。
   不要尝试用注册表 `update_url` 自动安装（依赖 Google 商店，国内不可达）。
8. 历史记录、Local Storage、扩展数据是明文/普通文件，可直接复制；**密码不迁移**（源浏览器密钥不同，需用浏览器自带导入或 CSV）。
9. 回滚：把 `Brave-Origin-Backup-<时间戳>` 或 `Brave-Origin-Cookies-Backup-<时间戳>` 覆盖回目标 User Data 对应位置。

## 5. 常见失败处理

- **脚本提示 `[中止] brave.exe 正在运行`**：完全退出浏览器后重跑。
- **`03` 输出 `解不开=N` 且 N>0**：源 Cookie 可能是 `v20` 或源 `Local State` 不匹配，先确认 `SOURCE_USER_DATA` 是否指向正确配置。
- **`05` 提示 Cookie 数据库被占用**：目标浏览器在运行，关闭后再跑（其他检查不受影响）。
- **`02` 提示 Favicons schema 版本不一致**：两边 Chromium 版本差距过大，图标可能显示异常，其余数据仍可迁移。
- **迁移后站点仍显示未登录**：先确认 `05` 中目标 Cookie `可解密=总数`；若正常，说明该站点 Cookie 已在服务端失效，需重新登录。

## 6. Agent 检查清单

- [ ] 目标浏览器已退出（`tasklist` 无 `brave.exe`）
- [ ] 01 备份完成
- [ ] 02 输出历史/图标/LocalStorage/扩展数据复制结果
- [ ] 03 输出 `解不开=0`，目标 `可用` 与 `总数` 接近
- [ ] 04 输出扩展清单，确认 ID 与源一致
- [ ] 05 输出目标 Cookie `可解密=总数`
- [ ] 提醒用户手动加载扩展，并保留暂存目录
