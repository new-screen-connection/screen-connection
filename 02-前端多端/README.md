# 前端多端

| 目录 | 内容 |
| --- | --- |
| `desktop/` | 桌面端：Vue 3 + Tauri 2，Tauri 与打包资源在 `desktop/`。 |
| `mobile/` | 手机端：移动优先 H5 / PWA（Vue 3 + Vite），功能划分见 [mobile/README.md](mobile/README.md)。 |
| `shared/` | 桌面端与手机端共用：类型与命令表、`invoke`/mock 通道、助手规则、通用组件、主题令牌与体检工具。 |
| `site/` | 官网源码。 |

依赖方向：`desktop` / `mobile` → `shared`。`shared` 不反向引用任何一端，也不直接使用 Tauri API。
