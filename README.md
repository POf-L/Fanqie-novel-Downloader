<div align="center">

<img src="docs/images/logo.png" width="76" alt="番茄小说下载器图标">

# 番茄小说下载器

搜索番茄小说，在线阅读，或导出为 TXT / EPUB 离线看。也支持漫画、短剧和听书。

**[下载最新版](https://github.com/POf-L/Fanqie-novel-Downloader/releases/latest)** · [按平台安装](#下载安装) · [反馈问题](https://github.com/POf-L/Fanqie-novel-Downloader/issues/new/choose)

</div>

## 下载安装

在[最新版发布页](https://github.com/POf-L/Fanqie-novel-Downloader/releases/latest)展开 **Assets**，按下表选择文件。表中列的是文件名末尾的标识；实际提供哪些安装包，以对应版本的发布页为准。

| 平台 | 怎么选 |
| --- | --- |
| **Windows** | Intel / AMD 电脑选 `windows-x64`，ARM64 电脑选 `windows-arm64`。安装版以 `-setup.exe` 结尾，便携版以 `-portable.exe` 结尾。 |
| **macOS** | Apple 芯片选 `darwin-aarch64.dmg`，Intel 芯片选 `darwin-x64.dmg`。 |
| **Linux** | Debian / Ubuntu 可选 `linux-amd64.deb` 或 `linux-arm64.deb`。AppImage 对应 `amd64.AppImage`（x64）和 `aarch64.AppImage`（ARM64）；首次运行可能需要 `chmod +x 文件名.AppImage`。 |
| **Android** | 需要 Android 8.0（API 26）或更高版本。不确定架构就选 `android-universal.apk`；分架构 APK 有 `arm64-v8a`、`armeabi-v7a` 和 `x86_64`。 |
| **iOS** | 下载 `.ipa`，用 AltStore 或 Sideloadly 等工具侧载。发布包没有 Apple 签名，不通过 App Store 安装；可用性和有效期取决于侧载方式及 Apple 规则。 |

**下载后先校验**：只从本项目 [GitHub Releases](https://github.com/POf-L/Fanqie-novel-Downloader/releases) 下载。计算安装包的 SHA256，与同一版 `SHA256SUMS-unsigned.txt` 中对应文件名的值核对；不一致时不要安装。

- **Windows / macOS**：Windows 包没有 Authenticode 签名；macOS 包没有 Developer ID 签名，也未公证。遇到系统安全提示时，请先核实来源，详见[常见问题](#常见问题)。
- **Android 升级**：只有签名相同才能覆盖安装。若遇到签名冲突，**先备份要保留的本地数据，再卸载旧版**，然后安装新版。

## 界面预览

<p align="center">
  <img src="docs/images/current-overview-desktop.webp" width="900" alt="桌面六页拼图：小说搜索、作品详情、阅读器、设置、漫画和短剧">
</p>

<details>
<summary>展开查看：桌面设置与手机阅读界面</summary>

**桌面设置** · 按分类浏览，也可以搜索设置项。

<img src="docs/images/current-settings-desktop.webp" width="800" alt="桌面设置页的分类导航与搜索框">

**手机阅读** · 窄屏布局，默认使用紧凑工具栏。

<img src="docs/images/current-reader-mobile.webp" width="280" alt="窄屏阅读器显示本地 TXT 正文，工具栏已折叠">

</details>

以上是 Chromium 演示视口中的界面示例，非原生设备实拍。书名、正文、搜索结果及账号状态均为本地演示数据；实际界面以安装的版本为准。

## 功能一览

桌面与移动端共用一套界面，布局随屏幕宽度调整。

| 你想做什么 | 可用功能 |
| --- | --- |
| 找书与下载 | 搜索小说，查看作品详情、目录和章节；在线阅读，或下载单本作品并导出 TXT / EPUB。 |
| 调整阅读方式 | 切换翻页或滚动，使用简洁控件，调整字号和外观；也可导入本地 TXT / EPUB 阅读。 |
| 管理书架 | 保存阅读进度与历史，支持本地备份、恢复和可选的 WebDAV 备份。 |
| 看漫画、追短剧 | 浏览漫画和短剧；在线播放、缓存、下载与账号功能视具体内容和平台而定。 |
| 听书 | 可选有声书、AI 音色或系统朗读，具体取决于作品、账号和设备。 |
| 切换语言与外观 | 支持中文、English、Русский，以及浅色、深色等外观。 |

**下载范围**：一次只支持一本（部）作品。单本小说可选多章，同一部短剧可选多集；不支持跨作品批量下载。请避免高频请求，遵守平台规则。

小说、漫画和短剧依赖上游服务。网络、账号、地区和接口变化都可能影响内容及功能的可用性。

## 常见问题

<details>
<summary>Windows 提示“未知发布者”，或 macOS 无法验证开发者，怎么办？</summary>

发布包未做上述系统签名。确认来源并核对校验值后，再决定是否继续。macOS 首次打开时可能需要在系统“隐私与安全性”中单独允许这个应用；不要关闭系统整体安全防护。

</details>

<details>
<summary>下载的书存在哪里？换设备时怎么迁移？</summary>

在应用设置中查看或选择保存目录。桌面与移动系统的文件权限不同，具体路径以设备和设置为准。“备份与恢复”只能迁移该页面列出的应用数据；已下载的 TXT / EPUB 文件需要单独复制到新设备。

</details>

<details>
<summary>在哪里找应用源码？</summary>

本仓库只负责公开发布与 Issue 受理、调度，不包含应用源码。源码在单独的仓库 `Fanqie-novel-Downloader-tauri`。

</details>

## 反馈与安全

- **使用问题或功能建议**：到 [Issues](https://github.com/POf-L/Fanqie-novel-Downloader/issues/new/choose) 选择相应模板。提建议前可先看[贡献指南](CONTRIBUTING.md)和[产品边界](CONTRIBUTING.md#产品边界)。
- **错误反馈必须附诊断日志。**诊断日志始终开启。在“设置 → 系统 → 高级 → 诊断日志”导出 `fanqie-diagnostic-*.txt`，同时提供版本号、操作系统或设备信息、复现步骤。提交前移除账号、Cookie 等个人信息；没有日志的错误反馈不会处理。程序打不开时，见[各平台的日志位置](CONTRIBUTING.md#错误反馈必须附诊断日志)。
- **安全漏洞**：通过 [GitHub 私密安全报告](https://github.com/POf-L/Fanqie-novel-Downloader/security/advisories/new) 提交，不要在公开 Issue 中披露细节。
- **关注更新**：查看[版本记录](https://github.com/POf-L/Fanqie-novel-Downloader/releases)，也欢迎给项目点一个 [Star](https://github.com/POf-L/Fanqie-novel-Downloader/stargazers)。

## 免责声明

本项目免费提供，仅供个人学习和阅读。请支持正版，遵守相关平台规则和当地法律法规。请勿高频批量请求、传播内容或侵犯作者与平台权益。上游服务、接口及内容可能变化，使用者应自行判断并承担使用本工具的责任。
