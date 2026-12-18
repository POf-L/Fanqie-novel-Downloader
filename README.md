<div align="center">

<img src="docs/images/logo.png" width="88" alt="番茄小说下载器图标">

# 番茄小说下载器

**跨平台番茄小说阅读与离线导出工具**

搜索小说、沉浸式在线阅读，或导出为 **TXT / EPUB** 离线收藏；同时支持漫画、短剧与听书。

<p>
  <a href="https://github.com/POf-L/Fanqie-novel-Downloader/releases/latest">
    <img src="https://img.shields.io/github/v/release/POf-L/Fanqie-novel-Downloader?style=flat-square&color=ff7256&label=Latest%20Release" alt="Latest Release">
  </a>
  <a href="https://github.com/POf-L/Fanqie-novel-Downloader/releases">
    <img src="https://img.shields.io/github/downloads/POf-L/Fanqie-novel-Downloader/total?style=flat-square&color=3b82f6&label=Downloads" alt="Total Downloads">
  </a>
  <a href="https://github.com/POf-L/Fanqie-novel-Downloader/stargazers">
    <img src="https://img.shields.io/github/stars/POf-L/Fanqie-novel-Downloader?style=flat-square&color=f59e0b&label=Stars" alt="GitHub Stars">
  </a>
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux%20%7C%20Android%20%7C%20iOS-2d3748?style=flat-square" alt="Supported Platforms">
</p>

<p>
  <strong><a href="https://github.com/POf-L/Fanqie-novel-Downloader/releases/latest">立即下载最新版</a></strong>
  &nbsp;·&nbsp;
  <a href="#界面预览">界面预览</a>
  &nbsp;·&nbsp;
  <a href="#功能一览">功能一览</a>
  &nbsp;·&nbsp;
  <a href="#下载安装">按平台安装</a>
  &nbsp;·&nbsp;
  <a href="#常见问题">常见问题</a>
  &nbsp;·&nbsp;
  <a href="https://github.com/POf-L/Fanqie-novel-Downloader/issues/new/choose">反馈问题</a>
</p>

<br>

<img src="docs/images/showcase-hero.webp" width="960" alt="番茄小说下载器主视觉：桌面端书城搜索与作品详情，叠放移动端书架界面">

</div>

---

## 功能一览

桌面端与移动端共用一套响应式界面，布局随屏幕宽度自适应调整。

| 场景 | 核心能力 |
| :--- | :--- |
| **找书与导出** | 搜索小说、查看作品详情、目录与章节；支持在线阅读，或将单本作品导出为 **TXT / EPUB** 离线保存。 |
| **沉浸式阅读** | 支持翻页与滚动切换、双页排版、字号与自定义本地字体调节、书签目录与护眼背景；支持导入本地 **TXT / EPUB** 阅读。 |
| **书架与备份** | 集中管理在线书架与本地书库，自动记录阅读进度与历史，支持本地备份/恢复及可选的 **WebDAV** 云端备份。 |
| **漫画与短剧** | 浏览漫画与短剧作品；在线播放、缓存、下载与账号相关能力视具体内容与平台支持而定。 |
| **多方式听书** | 可选有声书、AI 音色或系统朗读，具体取决于作品、账号与设备环境。 |
| **外观与多语言** | 提供浅色、深色、经典与跟随系统模式、6 套主题配色、**墨水屏专属界面优化**，支持中文 / English / Русский。 |

> [!NOTE]
> **下载范围**：一次只支持一本（部）作品。单本小说可选多章，同一部短剧可选多集；不支持跨作品批量下载。请避免高频请求，遵守平台规则。
>
> 小说、漫画和短剧依赖上游服务，网络、账号、地区及接口变化都可能影响内容与功能的可用性。

---

## 界面预览

### 桌面端 · 书架管理与沉浸式阅读

<p align="center">
  <img src="docs/images/showcase-desktop-suite.webp" width="960" alt="桌面端界面展示：左侧为本地书架与导入管理，右侧为沉浸式阅读器正文与控制栏">
</p>

### 移动端 · 书城、书架与阅读三联屏

<p align="center">
  <img src="docs/images/showcase-mobile-suite.webp" width="960" alt="移动端三联屏界面展示：书城搜索与筛选、三列书架与底部导航、移动端沉浸阅读器">
</p>

<details>
<summary><strong>展开查看：浅色外观与个性化设置中心</strong>（多主题配色 / 墨水屏优化 / 设置搜索）</summary>

<br>

<p align="center">
  <img src="docs/images/showcase-settings-light.webp" width="900" alt="浅色模式下的桌面设置中心，包含分类导航、设置搜索、6 套配色与墨水屏界面优化开关">
</p>

</details>

<sub>*以上界面预览均基于本地演示数据在模拟视口中渲染，非原生真机实拍；书名、封面、正文与阅读进度均为示例数据，实际界面以安装的版本为准。*</sub>

---

## 下载安装

前往 [GitHub Releases 最新版发布页](https://github.com/POf-L/Fanqie-novel-Downloader/releases/latest) 展开 **Assets**，按下方对照表选择对应安装包。表中列出的是文件名末尾标识，实际提供的包以对应发布页为准。

| 平台 | 推荐安装包标识 | 安装与使用说明 |
| :--- | :--- | :--- |
| **Windows** | `windows-x64` / `windows-arm64` | Intel / AMD 电脑选 `x64`，ARM64 电脑选 `arm64`。安装版以 `-setup.exe` 结尾，便携版以 `-portable.exe` 结尾。 |
| **macOS** | `darwin-aarch64.dmg` / `darwin-x64.dmg` | Apple 芯片（M 系列）选 `aarch64.dmg`，Intel 芯片选 `x64.dmg`。 |
| **Linux** | `linux-amd64.deb` / `linux-arm64.deb`<br>`amd64.AppImage` / `aarch64.AppImage` | Debian / Ubuntu 可直接安装 `.deb`；使用 AppImage 首次运行前可能需要执行 `chmod +x 文件名.AppImage`。 |
| **Android** | `android-universal.apk`（通用）<br>`arm64-v8a` / `armeabi-v7a` / `x86_64` | 需要 **Android 8.0（API 26）** 或更高版本。不确定设备架构时直接选通用版 `android-universal.apk`。 |
| **iOS** | `.ipa` | 使用 AltStore 或 Sideloadly 等工具侧载安装。发布包无 Apple 签名、不通过 App Store 分发，有效期取决于侧载方式与 Apple 规则。 |

> [!TIP]
> **下载后请先校验 SHA256**：只从本项目 [GitHub Releases](https://github.com/POf-L/Fanqie-novel-Downloader/releases) 获取安装包。计算本地文件的 SHA256 值，并与同一版本 `SHA256SUMS-unsigned.txt` 中对应文件名的值核对；若不一致请勿安装。

- **Windows / macOS**：Windows 包未做 Authenticode 签名；macOS 包未做 Developer ID 签名，也未经公证。遇到系统安全提示时请先核实来源与校验值，详见[常见问题](#常见问题)。
- **Android 升级**：仅签名相同时支持覆盖安装。若遇到签名冲突，请**先备份要保留的本地数据，再卸载旧版**，然后安装新版。

---

## 常见问题

<details>
<summary><strong>Windows 提示“未知发布者”，或 macOS 无法验证开发者，怎么办？</strong></summary>

<br>

发布包未做上述系统签名。请先确认文件来自本项目 Releases 并核对 SHA256 校验值，再决定是否继续运行。macOS 的处理办法见下一条；请勿关闭系统整体安全防护。

</details>

<details>
<summary><strong>macOS 安装后打不开，提示“Apple 无法验证是否包含恶意软件”或“已损坏”，怎么办？</strong></summary>

<br>

macOS 包只做了 ad-hoc 签名，没有 Developer ID 签名，也没有经过 Apple 公证，所以从网上下载后首次打开会被 Gatekeeper 拦下，弹窗里只有“完成”和“移到废纸篓”。这不是安装包损坏。

1. 确认下载的架构正确：M 系列芯片选 `darwin-aarch64.dmg`，Intel 芯片选 `darwin-x64.dmg`。
2. 打开 DMG，把应用拖进“应用程序”。
3. 打开“终端”，执行下面这行命令，去掉下载隔离标记后再打开应用：

   ```bash
   xattr -dr com.apple.quarantine "/Applications/Fanqie Novel Downloader.app"
   ```

也可以不用终端：先双击打开一次并关掉拦截弹窗，再到“系统设置 → 隐私与安全性”，滚到页面最下方的“安全性”一栏，点应用名旁边的“仍要打开”并输入密码。这个按钮只在刚被拦截后出现，不在“文件和文件夹”等子页面里。

</details>

<details>
<summary><strong>下载的书存在哪里？换设备时怎么迁移？</strong></summary>

<br>

可在应用设置中查看或自定义保存目录。桌面与移动系统的文件权限机制不同，具体路径以设备和设置为准。“备份与恢复”仅迁移该页面列出的应用数据；已导出的 TXT / EPUB 文件需要单独复制到新设备。

</details>

<details>
<summary><strong>在哪里找应用源码？</strong></summary>

<br>

本仓库只负责公开发布与 Issue 受理、调度，不包含应用源码。源码位于单独的仓库 `Fanqie-novel-Downloader-tauri`。

</details>

---

## 反馈与安全

- **使用问题或功能建议**：前往 [Issues](https://github.com/POf-L/Fanqie-novel-Downloader/issues/new/choose) 选择对应模板提交。提建议前请先阅读[贡献指南](CONTRIBUTING.md)与[产品边界](CONTRIBUTING.md#产品边界)。
- **错误反馈必须附诊断日志**：诊断日志**始终开启**。请在“设置 → 系统 → 高级 → 诊断日志”中导出 `fanqie-diagnostic-*.txt`，并附上版本号、操作系统/设备信息与复现步骤。提交前请务必移除账号、Cookie 等个人信息；**没有日志的错误反馈不会处理**。若程序无法打开，请参阅[各平台的日志位置](CONTRIBUTING.md#错误反馈必须附诊断日志)。
- **安全漏洞**：请通过 [GitHub 私密安全报告](https://github.com/POf-L/Fanqie-novel-Downloader/security/advisories/new) 提交，切勿在公开 Issue 中披露漏洞细节。
- **关注更新**：查看[版本记录](https://github.com/POf-L/Fanqie-novel-Downloader/releases)，如果这个工具对你有帮助，欢迎点一个 [Star](https://github.com/POf-L/Fanqie-novel-Downloader/stargazers) 支持项目。

---

## 免责声明

本项目免费提供，仅供个人学习与阅读使用。请支持正版，遵守相关平台规则和当地法律法规。请勿高频批量请求、传播内容或侵犯作者与平台权益。上游服务、接口及内容可能随时变化，使用者应自行判断并承担使用本工具的责任。
