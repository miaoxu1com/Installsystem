# Vivaldi 便携版：超链接调用修复包

- 生成时间：2026-12-06
- 适用系统：Windows 10 / 11
- 权限要求：当前用户（HKEY_CURRENT_USER），无需管理员
- 性质：这是一个修复工具包，不是浏览器本体

---

## 一、它解决什么问题

聊天软件（钉钉、微信、QQ 等）里点击 http/https 链接时，Windows 会按注册表里的"默认浏览器关联"去启动浏览器，链路是：

```
点击链接 → UserChoice（ProgId）→ 该 ProgId 的 shell\open\command → 启动 vivaldi.exe
```

如果你的 Vivaldi 使用独立的配置目录启动（`--user-data-dir="...\User Data"`），而这个参数没有被写进关联命令，系统拉起的 Vivaldi 就会退回到默认配置目录 `%LOCALAPPDATA%\Vivaldi\User Data`。它和已经在运行的实例不是同一个 profile，Chromium 的单例锁不命中，于是另起一个浏览器窗口/进程。

本包的作用：把 `--user-data-dir` 补进所有实际生效的关联命令里。

---

## 二、文件说明

- `run-fix-vivaldi-links.bat`
  双击运行（推荐）。内部调用下面的 ps1。

- `fix-vivaldi-links-dynamic.ps1`
  实际执行脚本。自动读取当前电脑的 ProgId、自动定位 exe 和 User Data，不需要改任何路径。

- `fix-vivaldi-user-data-dir.reg`
  **只适用于导出它的那台电脑**（ProgId 后缀 `PUK5654O77IMHDNSZZWMZSHXVU`、固定 E 盘路径）。
  新电脑不要导入，原因见第五节。它留在这里是作为本机备份。

---

## 三、新电脑上的正确流程

### 第 1 步：复制整个 Vivaldi 文件夹

复制 `Vivaldi` 这一层，而不是只复制 `Application`：

```
Vivaldi\
├─ Application\        ← 程序本体，vivaldi.exe 在这里
└─ User Data\          ← 你的配置、书签、扩展
```

目标路径随意，例如 `D:\Vivaldi\`。不要放进 `C:\Program Files`（普通权限写不进去）。

只复制 `Application` 的话，书签和配置不会跟着走，新电脑会重新生成一套空配置。

### 第 2 步：让 Vivaldi 注册为默认浏览器

在目标电脑上运行：

```
D:\Vivaldi\Application\vivaldi.exe --make-default-browser
```

这一步会为该电脑生成新的 ProgId，并写入 UserChoice 和完整的类注册。

如果它没有自动设置成功，手动操作：
设置 → 应用 → 默认应用 → Web 浏览器 → 选择 Vivaldi

> 必须先完成这一步。脚本只负责给已有的关联命令补参数，不会替你创建关联。

### 第 3 步：运行修复脚本

把 `run-fix-vivaldi-links.bat` 和 `fix-vivaldi-links-dynamic.ps1` 复制到 Vivaldi 根目录（与 `Application` 同级），双击 bat。

脚本会自动：

1. 定位 `Application\vivaldi.exe`
2. 定位同级的 `User Data`
3. 从 UserChoice 读取当前电脑的 ProgId
4. 给所有含 `vivaldi.exe` 的打开命令补上 `--user-data-dir`
5. 校验 UserChoice 的 Hash 有没有被破坏

看到"共更新 N 处命令""UserChoice Hash 未变"就成功了。

### 第 4 步：重启聊天软件

完全退出聊天软件（托盘图标右键退出，不是只关窗口），再重新打开，然后点一个链接测试。

预期结果：在已有的 Vivaldi 窗口里打开新标签页，不再弹出另一个浏览器实例。

---

## 四、使用方法与参数

### 方式一：双击（推荐）

双击 `run-fix-vivaldi-links.bat`，看完输出后按任意键关闭。

### 方式二：手动运行 PowerShell

在 Vivaldi 根目录打开 PowerShell，执行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\fix-vivaldi-links-dynamic.ps1
```

### 方式三：路径特殊时手动指定

脚本找不到程序或配置目录时，用参数指定：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\fix-vivaldi-links-dynamic.ps1 -VivaldiExe "D:\Vivaldi\Application\vivaldi.exe" -UserDataDir "D:\Vivaldi\User Data"
```

补充说明：

- 只写 `HKEY_CURRENT_USER`，不需要管理员权限
- 可以重复运行；已经正确时显示"共更新 0 处命令"，不会重复叠加参数
- 只处理当前用户。如果目标机是"为所有用户安装"（关联写在 HKLM），需要用管理员身份并另行处理

---

## 五、为什么旧的 .reg 不能直接在新电脑用

`fix-vivaldi-user-data-dir.reg` 是那台电脑的"快照"，有三个硬伤：

1. **ProgId 是固定的**：`VivaldiHTM.PUK5654O77IMHDNSZZWMZSHXVU`。新电脑注册时会生成不同的后缀，导入后键名对不上。
2. **路径是固定的**：`E:\浏览器\Application\Vivaldi\...`。新电脑路径不同，命令直接失效。
3. **内容不全**：它只有 6 个 `shell\open\command` 的默认值，不包含 ProgId 类定义、UserChoice（决定默认浏览器）、Capabilities、StartMenuInternet、App Paths。没有这些，http 关联不会指向它。

所以：新电脑用 ps1 + bat；旧 .reg 只留作本机备份（Vivaldi 升级覆盖后再导入）。

---

## 六、常见问题

**1）提示"找不到 vivaldi.exe"**
把脚本放到 Vivaldi 文件夹根目录（与 `Application` 同级），或用 `-VivaldiExe` 指定完整路径。

**2）提示"当前没有 http 默认浏览器关联"**
说明这台电脑还没把 Vivaldi 设为默认浏览器。先做第 2 步，再运行脚本。

**3）提示"跳过（无权限）"**
该键不在当前用户下（可能装成了所有用户）。用管理员身份运行 PowerShell 再试，或检查 `HKLM\SOFTWARE\Classes` 下是否有 Vivaldi 的注册。

**4）Vivaldi 升级后又变成新窗口**
升级会重写这些命令。重新双击一次 bat 即可，建议把 bat 留在 Vivaldi 目录或建个快捷方式备用。

**5）点链接还是新开窗口**
- 确认聊天软件是"完全退出"后重启的
- 确认脚本输出的 ProgId 与实际默认浏览器一致
- 在 Vivaldi 里打开 `vivaldi://about`，看"配置文件路径"是否指向 `...\Vivaldi\User Data`

**6）扩展、保存的密码要重新登录**
这些数据用与 Windows 用户绑定的密钥加密，换电脑后属于正常现象，需要重新登录或恢复。

---

## 七、脚本做了什么（技术细节）

对当前用户下所有打开命令（`HKCU\Software\Classes` 递归 + `HKCU\SOFTWARE\Clients\StartMenuInternet\*` 的 `shell\open\command`）：

1. 只挑值里含 `vivaldi.exe` 的键
2. 保留原有参数（`--single-argument %1`、`"%1"` 等），只插入或替换 `--user-data-dir="..."`
3. 不修改 UserChoice 的 ProgId 和 Hash（所以默认浏览器设置不会被 Windows 重置）
4. 不修改 App Paths（那里只能放 exe 路径，加参数会导致启动失败）
5. 结束后再扫一遍，报告仍缺参数的键

写入值类型保持 `REG_SZ`。
