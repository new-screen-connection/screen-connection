# 本地运行

构建产物、历史参考仓库与本地检查入口。

在仓库根目录运行：

```bash
bash 12-本地运行/开发.sh setup
bash 12-本地运行/开发.sh check
bash 12-本地运行/开发.sh web
bash 12-本地运行/开发.sh open
```

`setup` 重建依赖，`web` 构建桌面前端，`open` 打开原有 macOS 本体。

## Windows 本地构建（带热更新签名）

`02-前端多端/desktop` 下执行（路径按本机调整）：

```bash
export TAURI_SIGNING_PRIVATE_KEY="$(cat ../../.workbuddy/secrets/tauri-updater.key)"
export TAURI_SIGNING_PRIVATE_KEY_PASSWORD="$(cat ../../.workbuddy/secrets/tauri-updater.key.password)"
# 本机代理可能导致打包阶段 502，需要去掉代理变量
env -u HTTPS_PROXY -u HTTP_PROXY -u ALL_PROXY -u LIB -u INCLUDE npm run build:win
```

产物在 `src-tauri/target/release/bundle/nsis/`：`*-setup.exe` 与更新签名 `*-setup.exe.sig`。
私钥/密码在仓库根的 `.workbuddy/secrets/`（已被本地 git exclude 忽略，不进版本库）。
