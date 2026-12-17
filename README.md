# 多屏连 · ScreenConnection

外接屏的体检医生 + 工位开关：显示器亮度音量、色彩同步、布局编排、屏幕体检与一键修复。
跨平台（macOS + Windows 桌面端 + 手机端 H5 随身控制台），Tauri 2 + Rust + Vue 3，本机运行，无账号、无遥测、无云同步。

> 名称对应关系：用户看到的叫「多屏连」（窗口标题、安装名、快捷方式），
> 系统里注册的标识仍是 `com.nanyu.screenguard`（保持 macOS 辅助功能授权连续，不可改动），
> 仓库与构建产物名沿用 `screen-connection` / `ScreenConnection`（ASCII，便于 CI 与下载链接）。

## 下载

从 [GitHub Releases](https://github.com/new-screen-connection/screen-connection/releases) 获取：

| 平台 | 附件 |
|---|---|
| Windows x64 | `ScreenConnection_<版本>_x64-setup.exe`（NSIS，含 WebView2 离线运行时） |
| macOS Apple Silicon | `ScreenConnection_<版本>_aarch64.dmg` |
| macOS Intel | `ScreenConnection_<版本>_x86_64.dmg` |

每个产物附 `.sha256` 校验文件与汇总的 `SHA256SUMS.txt`。校验方法与首次运行放行步骤见
**[安装引导页](https://duopinglian.nanyuai.top/install.html)**。

## 代码签名策略（Code Signing Policy）

本项目为开源软件（MIT），发布产物由 GitHub Actions 自动构建，维护者人工审核后发布。

- **Windows**：正在接入 [SignPath Foundation](https://signpath.org) 的开源项目免费签名通道。
  签名由 SignPath Foundation 的 HSM 提供，签名后发布者显示为 SignPath Foundation
  而非个人维护者——这是免费通道的固有特征。接入前，产物为未签名版本，
  SmartScreen 可能提示「未知发布者」，选择「更多信息 → 仍要运行」即可。
  用户可通过 Release 附带的 SHA-256 校验文件验证产物来源与完整性。
- **macOS**：因不购买每年 $99 的 Apple Developer Program 而不做 Developer ID 签名与公证，
  采用 ad-hoc 签名（`signingIdentity: "-"`）。这不会让软件更危险，但系统会要求首次打开时
  手动放行；应用更新后「辅助功能」授权可能需要重新添加一次。安装引导页有完整步骤。

详细策略与操作手册见 [docs/SIGNING.md](01-需求与架构设计/项目文档/SIGNING.md)。
本项目承诺：不包含任何专有/闭源组件；付费功能如未来出现，将保持签名通道合规（整体开源）。

## 本地开发

```bash
cd "02-前端多端/desktop"
npm install
npm run tauri:dev        # 开发调试（接真实后端）
npm run build            # 前端构建 + vue-tsc 类型检查
cd src-tauri && cargo check   # 后端检查
npm run tauri:build:win  # 打 Windows NSIS 安装包
```

手机端（移动优先 H5 / PWA，与桌面端共用 `02-前端多端/shared/src`）：

```bash
cd "02-前端多端/mobile"
npm install
npm run dev        # 5174 端口，监听局域网便于手机真机访问
npm run build      # 类型检查 + 构建到 dist/
```

- 新增后端命令需三处登记：`lib.rs` 的 `generate_handler!`、`02-前端多端/shared/src/types.ts` 的 CMD 表、`02-前端多端/shared/src/api/mock.ts` 分支。
- 通用类型、命令通道、组件与主题在 `02-前端多端/shared/`；手机端功能划分见 [手机端说明](02-前端多端/mobile/README.md)。
- 跨平台：新能力需同时实现 Windows/macOS，或在 `platform/mod.rs` 给出可读存根，禁止假装成功。
- 仓库自检：`python scripts/check_repo.py`（版本一致性、品牌统一、签名配置、脚本语法）。

## 文档

- [docs/SIGNING.md](01-需求与架构设计/项目文档/SIGNING.md) —— 签名与分发策略（零成本版）
- [docs/DELIVERY_AND_RELEASE.md](01-需求与架构设计/项目文档/DELIVERY_AND_RELEASE.md) —— 发布流程与历史验收记录
- [CHANGELOG.md](11-监控运营与迭代/CHANGELOG.md) —— 更新日志
- [PRIVACY.md](08-测试与安全加固/PRIVACY.md) —— 隐私说明：本机运行，不联网上报

## License

[MIT](LICENSE)

## 工程索引

本地检查与运行见 [12-本地运行](12-本地运行/README.md)，官网源码见 [官网](<02-前端多端/site/index.html>)。

| 目录 | 内容 |
| --- | --- |
| [01-需求与架构设计](<01-需求与架构设计/README.md>) | 项目文档与历史资料。 |
| [02-前端多端](<02-前端多端/README.md>) | 桌面端在 `desktop/`，手机端 H5 在 `mobile/`，两端共用代码在 `shared/`，官网源码在 `site/`。 |
| [03-API 网关](<03-API 网关/README.md>) | 桌面命令通过 Tauri IPC 暴露，注册入口为 02 层桌面工程的 `src-tauri/src/lib.rs`。 |
| [04-后端业务与 Agent 服务](<04-后端业务与 Agent 服务/README.md>) | Rust 原生宿主和平台实现随 Tauri 桌面工程保存在 `src-tauri/src/`。 |
| [05-中间件与通信](<05-中间件与通信/README.md>) | 前端调用封装与原生桥接随 02 层桌面工程维护。 |
| [06-存储层](<06-存储层/README.md>) | 应用配置与桌面预设通过平台应用数据目录存储。 |
| [07-AI 模型层](<07-AI 模型层/README.md>) | 当前独立模型服务预留；桌面端已有 Agent 界面及调用随主工程维护。 |
| [08-测试与安全加固](<08-测试与安全加固/README.md>) | 隐私说明见此目录。仓库自检和平台验收脚本在 02 层桌面工程的 `scripts/`。 |
| [09-容器化与 CI／CD](<09-容器化与 CI／CD/README.md>) | GitHub Actions 位于仓库根目录的 `.github/workflows/`。 |
| [10-部署上架](<10-部署上架/README.md>) | 安装指引由 02 层官网发布，NSIS 与 macOS 的打包入口随桌面工程维护。 |
| [11-监控运营与迭代](<11-监控运营与迭代/README.md>) | 版本变更在 `CHANGELOG.md`。 |
| [12-本地运行](<12-本地运行/README.md>) | 构建产物、历史参考仓库与本地检查入口。 |
