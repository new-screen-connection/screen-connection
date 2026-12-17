//! 应用内热更新：基于官方 `tauri-plugin-updater`。
//!
//! - 检查：读取 `tauri.conf.json` 里 `plugins.updater.endpoints` 指向的 `latest.json`
//!   （GitHub Release 的 `releases/latest/download/latest.json`），与当前版本比较。
//! - 安装：下载更新包 → 插件用内置公钥校验签名（Ed25519/minisign）→
//!   Windows 调 NSIS 安装器 `/S /UPDATE /R` 静默覆盖安装并自动重新拉起应用；
//!   macOS 替换 .app 后由 `app.restart()` 重启。
//!
//! 签名公钥写进 `tauri.conf.json`；私钥只在构建机 / CI secret 中（绝不入库）。

use serde::Serialize;
use tauri::AppHandle;
use tauri_plugin_updater::UpdaterExt;

#[derive(Serialize, Clone)]
pub struct UpdateInfo {
    /// 当前安装的版本（不带 v 前缀）
    pub current: String,
    /// 更新源最新版本（不带 v 前缀）
    pub latest: String,
    pub has_update: bool,
    /// 更新说明（截断到 500 字符，原样展示）
    pub notes: String,
    /// 更新包文件名（如 ScreenConnection_0.4.2_x64-setup.exe）
    pub asset_name: String,
    /// 更新包下载直链
    pub asset_url: String,
    /// 更新包字节数（下载前未知，为 0；前端据此隐藏体积提示）
    pub asset_size: u64,
}

fn updater_of(app: &AppHandle) -> Result<tauri_plugin_updater::Updater, String> {
    app.updater_builder()
        .build()
        .map_err(|e| format!("初始化更新器失败：{e}"))
}

/// 查询更新源，返回是否有新版本（不下载）
pub async fn update_check_impl(app: AppHandle) -> Result<UpdateInfo, String> {
    let current = app.package_info().version.to_string();
    let updater = updater_of(&app)?;
    let update = updater.check().await.map_err(|e| format!("检查更新失败：{e}"))?;
    match update {
        Some(u) => {
            let name = u
                .download_url
                .path_segments()
                .and_then(|mut s| s.next_back())
                .unwrap_or("")
                .to_string();
            Ok(UpdateInfo {
                current,
                latest: u.version.clone(),
                has_update: true,
                notes: u
                    .body
                    .clone()
                    .unwrap_or_default()
                    .chars()
                    .take(500)
                    .collect(),
                asset_name: name,
                asset_url: u.download_url.to_string(),
                asset_size: 0,
            })
        }
        None => Ok(UpdateInfo {
            current: current.clone(),
            latest: current,
            has_update: false,
            notes: String::new(),
            asset_name: String::new(),
            asset_url: String::new(),
            asset_size: 0,
        }),
    }
}

/// 下载并安装更新（带 `update-progress` 进度事件）。
///
/// 返回 Ok 后：Windows 上插件在 `install` 里已启动安装器并退出本进程，
/// 安装完成后 NSIS 用 `/R /ARGS` 重新拉起应用；macOS 上这里 `app.restart()`。
pub async fn update_install_impl(app: AppHandle) -> Result<(), String> {
    use tauri::Emitter;

    let updater = updater_of(&app)?;
    let update = updater
        .check()
        .await
        .map_err(|e| format!("检查更新失败：{e}"))?
        .ok_or_else(|| "已是最新版本，无需更新".to_string())?;

    let app_progress = app.clone();
    let mut downloaded: u64 = 0;
    let mut next_emit: u64 = 0;
    let bytes = update
        .download(
            move |chunk_len, content_len| {
                downloaded += chunk_len as u64;
                let total = content_len.unwrap_or(0);
                if downloaded >= next_emit {
                    next_emit = downloaded + 2 * 1024 * 1024;
                    let _ = app_progress.emit(
                        "update-progress",
                        serde_json::json!({
                            "downloaded": downloaded,
                            "total": total.max(downloaded),
                        }),
                    );
                }
            },
            || {},
        )
        .await
        .map_err(|e| format!("下载更新失败：{e}"))?;

    // 下载完成（且签名已由插件校验通过）：发出 100% 进度，再做退出还原
    let total = bytes.len() as u64;
    let _ = app.emit(
        "update-progress",
        serde_json::json!({ "downloaded": total, "total": total }),
    );
    crate::revert_before_exit();

    // install：Windows 会启动 NSIS 安装器后直接退出进程；macOS 替换 .app 后返回
    update
        .install(&bytes)
        .map_err(|e| format!("安装更新失败：{e}"))?;

    // macOS / Linux：需要重启进入新版本
    app.restart();
}

#[cfg(test)]
mod tests {
    /// 仅保留序列化回归：正式版本比较逻辑已由 tauri-plugin-updater 承担
    #[test]
    fn updater_info_serializes() {
        let info = super::UpdateInfo {
            current: "0.4.1".into(),
            latest: "0.4.2".into(),
            has_update: true,
            notes: "notes".into(),
            asset_name: "a.exe".into(),
            asset_url: "https://example.com/a.exe".into(),
            asset_size: 0,
        };
        let s = serde_json::to_string(&info).unwrap();
        assert!(s.contains("\"has_update\":true"));
    }
}
