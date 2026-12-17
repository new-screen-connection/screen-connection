"""screen-connection 仓库自检（跨平台，CI 友好）：
  ① 三处版本号一致（Cargo.toml / tauri.conf.json / package.json）
  ② JSON 文件可解析且能被读到关键字段
  ③ tauri.conf.json 引用的 LICENSE / 图标存在，品牌与签名配置符合当前策略
  ④ 前端内联 <script> 语法检查（node --check）
     —— 经典脚本里出现顶层 await 会直接报语法错误，
        正是 v0.2.4 修掉的「面板整段脚本失效」那类 bug 的回归防线

用法: python scripts/check_repo.py   （需要 PATH 里有 node；缺失时 JS 检查跳过并提示）
"""
import json
import os
import re
import subprocess
import sys
import tempfile

# GitHub windows runner 的 stdout 默认 cp1252，直接 print 中文/✅ 会 UnicodeEncodeError
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SRC = os.path.join(ROOT, "src")
TOP_HTML = ("index.html", "panel.html", "notify.html", "panel-legacy.html")
PRODUCT_NAME = "多屏连"
INLINE_RE = re.compile(r"<script(?P<attrs>[^>]*)>(?P<code>.*?)</script>", re.S)


def fail(msg):
    print(f"  ❌ {msg}")
    return False


def ok(msg):
    print(f"  ✅ {msg}")
    return True


def check_versions():
    print("[1/7] 版本一致性")
    good = True
    cargo = open(os.path.join(ROOT, "src-tauri", "Cargo.toml"), encoding="utf-8").read()
    m = re.search(r'^version\s*=\s*"([^"]+)"', cargo, re.M)
    vs = {
        "Cargo.toml": m.group(1) if m else None,
        "tauri.conf.json": json.load(open(os.path.join(ROOT, "src-tauri", "tauri.conf.json"),
                                          encoding="utf-8")).get("version"),
        "package.json": json.load(open(os.path.join(ROOT, "package.json"),
                                       encoding="utf-8")).get("version"),
    }
    print("  ", vs)
    if None in vs.values():
        good = fail("有文件读不到 version 字段")
    elif len(set(vs.values())) != 1:
        good = fail("三处版本号不一致")
    else:
        ok(f"全部为 {vs['Cargo.toml']}")
    return good


def check_bundle_refs():
    print("[2/7] tauri.conf.json 引用与 Windows WebView2 打包模式")
    conf = json.load(open(os.path.join(ROOT, "src-tauri", "tauri.conf.json"), encoding="utf-8"))
    good = True
    webview_mode = conf.get("bundle", {}).get("windows", {}).get("webviewInstallMode", {}).get("type")
    if webview_mode != "offlineInstaller":
        good = fail(f"Windows WebView2 必须使用 offlineInstaller，当前为: {webview_mode}") and good
    else:
        ok("Windows WebView2 离线安装器随 Screenguard 安装包分发")
    lic = conf.get("bundle", {}).get("licenseFile")
    if lic:
        p = os.path.normpath(os.path.join(ROOT, "src-tauri", lic))
        good = (ok(f"licenseFile 存在: {lic}") if os.path.exists(p) else fail(f"licenseFile 不存在: {lic}")) and good
    for icon in conf.get("bundle", {}).get("icon", []):
        p = os.path.join(ROOT, "src-tauri", icon)
        if not os.path.exists(p):
            good = fail(f"图标不存在: {icon}")
    if good:
        ok(f"全部 {len(conf.get('bundle', {}).get('icon', []))} 个图标存在")
    return good


def check_single_app_dependencies():
    """Protect the promise that supported display controls ship with Screenguard."""
    print("[3/7] 单应用依赖与随包组件")
    good = True

    package = json.load(open(os.path.join(ROOT, "package.json"), encoding="utf-8"))
    prebuild = package.get("scripts", {}).get("prebuild", "")
    if "tools/fetch-displayplacer.mjs" not in prebuild:
        good = fail("macOS 构建必须执行固定版本的 displayplacer 随包脚本") and good
    else:
        ok("macOS 构建会准备 Screenguard 内置 displayplacer")

    conf = json.load(open(os.path.join(ROOT, "src-tauri", "tauri.conf.json"), encoding="utf-8"))
    resources = conf.get("bundle", {}).get("resources", [])
    if not any("resources/displayplacer" in item.replace("\\", "/") for item in resources):
        good = fail("tauri bundle.resources 必须包含 resources/displayplacer") and good
    else:
        ok("macOS 安装包会包含 displayplacer")

    fetcher = open(os.path.join(ROOT, "tools", "fetch-displayplacer.mjs"), encoding="utf-8").read()
    has_arch_hashes = all(
        re.search(rf"{arch}:\s*\{{(?:(?!\n\s*\}}).)*sha256:\s*'[0-9a-f]{{64}}'",
                  fetcher, re.S)
        for arch in ("arm64", "x64")
    )
    if "createHash('sha256')" not in fetcher or not has_arch_hashes:
        good = fail("displayplacer 必须按 arm64/x64 固定 SHA-256 校验") and good
    else:
        ok("arm64 与 x64 displayplacer 均固定 SHA-256")

    runtime_roots = [os.path.join(ROOT, "src-tauri", "src"), SRC]
    runtime_files = []
    for directory in runtime_roots:
        for current, _, names in os.walk(directory):
            runtime_files.extend(
                os.path.join(current, name) for name in names
                if name.endswith((".rs", ".js", ".html", ".ts", ".vue"))
            )
    references = [
        os.path.relpath(path, ROOT) for path in runtime_files
        if "betterdisplay" in open(path, encoding="utf-8").read().lower()
    ]
    if references:
        good = fail("运行时代码重新出现 BetterDisplay 依赖字样: " + ", ".join(references)) and good
    else:
        ok(f"已扫描 {len(runtime_files)} 个 Rust/前端运行时代码文件，未引用 BetterDisplay")
    return good


def node_available():
    try:
        subprocess.run(["node", "--version"], capture_output=True, check=True)
        return True
    except (OSError, subprocess.CalledProcessError):
        return False


def node_check(label, code):
    fd, tmp = tempfile.mkstemp(suffix=".js")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(code)
        r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
        if r.returncode == 0:
            return True
        print(f"  ❌ JS 语法错误: {label}")
        print("     " + (r.stderr or "").strip().splitlines()[0] if r.stderr else "")
        return False
    finally:
        os.unlink(tmp)


def check_js():
    print("[4/7] 前端内联脚本语法（node --check；临时文件按 CommonJS 解析，顶层 await 会报错）")
    if not node_available():
        print("  ⚠️ node 不可用，跳过（CI 中会执行此检查）")
        return True
    good = True
    n = 0
    html_files = [name for name in TOP_HTML if os.path.exists(os.path.join(ROOT, name))]
    js_files = []
    for current, _, names in os.walk(SRC):
        js_files.extend(
            os.path.join(current, name) for name in names if name.endswith(".js")
        )
    for label, code in [
        *( (os.path.relpath(p, ROOT), open(p, encoding="utf-8").read()) for p in js_files ),
        *(
            (name, open(os.path.join(ROOT, name), encoding="utf-8").read())
            for name in html_files
        ),
    ]:
        if label.endswith(".html"):
            for i, m in enumerate(INLINE_RE.finditer(code)):
                attrs = m.group("attrs")
                if "src=" in attrs:  # 外链脚本不内联检查
                    continue
                n += 1
                good = node_check(f"{label} 第{i + 1}个内联<script>", m.group("code")) and good
        else:
            n += 1
            good = node_check(label, code) and good
    if good:
        ok(f"共检查 {n} 段脚本，语法全部通过")
    return good


def check_csharp_quote():
    """windows.rs 的 CORE_CS 内不允许出现单引号（PS 单引号包裹会截断）——与 check_cs.py 同规则的前置防线"""
    print("[5/7] windows.rs CORE_CS 单引号检查")
    src = open(os.path.join(ROOT, "src-tauri", "src", "platform", "windows.rs"), encoding="utf-8").read()
    m = re.search(r'const CORE_CS: &str = r#"(.*?)"#;', src, re.S)
    if not m:
        return fail("CORE_CS 未找到")
    if "'" in m.group(1):
        return fail("C# 内含单引号，会被 Add-Type 单引号包裹截断")
    return ok("无单引号")


def check_release_architectures():
    """Both supported Mac architectures must be included in the signed release workflow."""
    print("[6/7] 正式发布架构")
    path = os.path.join(ROOT, "..", "..", ".github", "workflows", "release.yml")
    release = open(path, encoding="utf-8").read()
    required = ("aarch64-apple-darwin", "x86_64-apple-darwin", "release-macos-${{ matrix.arch }}")
    missing = [item for item in required if item not in release]
    if missing:
        return fail("正式发布工作流缺少架构配置: " + ", ".join(missing))
    return ok("正式发布包含 Apple Silicon 与 Intel 两种 Mac DMG")


def check_brand_signing():
    """品牌统一与零成本签名策略的配置守护（P0-0）"""
    print("[7/7] 品牌统一与签名配置")
    good = True
    conf = json.load(open(os.path.join(ROOT, "src-tauri", "tauri.conf.json"), encoding="utf-8"))
    product = conf.get("productName")
    if product == PRODUCT_NAME:
        ok(f"productName = {product}（用户可见名与安装名统一）")
    else:
        good = fail(f"productName 应为 {PRODUCT_NAME!r}，当前 {product!r}") and good
    identifier = conf.get("identifier")
    if identifier == "com.nanyu.screenguard":
        ok("identifier 保持 com.nanyu.screenguard（macOS 辅助功能授权连续性）")
    else:
        good = fail(f"identifier 不允许改动，当前 {identifier!r}") and good
    macos = conf.get("bundle", {}).get("macOS", {})
    if macos.get("signingIdentity") == "-":
        ok("macOS signingIdentity = -（ad-hoc 签名，避免 Apple Silicon 报「应用已损坏」）")
    else:
        good = fail(f"macOS signingIdentity 应缺省为 '-'，当前 {macos.get('signingIdentity')!r}") and good
    entitlements = macos.get("entitlements")
    if entitlements and os.path.exists(os.path.join(ROOT, "src-tauri", entitlements)):
        ok(f"macOS entitlements 存在: {entitlements}")
    else:
        good = fail(f"macOS entitlements 缺失或不存在: {entitlements}") and good
    hooks = conf.get("bundle", {}).get("windows", {}).get("nsis", {}).get("installerHooks")
    if hooks and os.path.exists(os.path.join(ROOT, "src-tauri", hooks)):
        ok(f"NSIS installerHooks 存在: {hooks}")
    else:
        good = fail(f"NSIS installerHooks 缺失或不存在: {hooks}") and good
    return good


def check_workflow_npm_scripts():
    """CI/发布工作流里每个 npm run X 都必须在 package.json 有对应脚本。

    历史教训（2026-11-07 整体走查发现）：工作流写的是 npm run build:win，
    package.json 里却叫 tauri:build:win；macOS 构建调 npm run build（仅
    vue-tsc+vite，不产 DMG）。三平台构建在 CI 上从未真正跑通过。
    """
    print("[8/8] 工作流 npm 脚本引用")
    package = json.load(open(os.path.join(ROOT, "package.json"), encoding="utf-8"))
    scripts = package.get("scripts", {})
    wf_dir = os.path.join(ROOT, "..", "..", ".github", "workflows")
    bad = []
    checked = 0
    for name in sorted(os.listdir(wf_dir)):
        if not name.endswith((".yml", ".yaml")):
            continue
        text = open(os.path.join(wf_dir, name), encoding="utf-8").read()
        for ref in re.findall(r"npm run ([A-Za-z0-9:_-]+)", text):
            checked += 1
            if ref not in scripts:
                bad.append(f"{name}: npm run {ref}")
    if bad:
        return fail("工作流引用了 package.json 不存在的脚本: " + "; ".join(bad))
    return ok(f"工作流共 {checked} 处 npm run 引用全部有对应脚本")


def check_updater_config():
    """热更新（tauri-plugin-updater）配置守护：公钥 / latest.json 端点 / 签名产物 / CI 密钥注入"""
    print("[9/9] 热更新配置")
    good = True
    conf = json.load(open(os.path.join(ROOT, "src-tauri", "tauri.conf.json"), encoding="utf-8"))
    bundle = conf.get("bundle", {})
    if bundle.get("createUpdaterArtifacts") is True:
        ok("bundle.createUpdaterArtifacts = true（构建时生成 .sig 签名）")
    else:
        good = fail(f"bundle.createUpdaterArtifacts 应为 true，当前 {bundle.get('createUpdaterArtifacts')!r}") and good
    updater = conf.get("plugins", {}).get("updater", {})
    pubkey = updater.get("pubkey", "")
    if isinstance(pubkey, str) and pubkey.strip():
        ok("plugins.updater.pubkey 已配置")
    else:
        good = fail("plugins.updater.pubkey 缺失（更新包签名校验公钥）") and good
    endpoints = updater.get("endpoints", [])
    if isinstance(endpoints, list) and any(
        isinstance(e, str) and e.startswith("https://") and e.endswith("latest.json")
        for e in endpoints
    ):
        ok("plugins.updater.endpoints 指向 https 的 latest.json")
    else:
        good = fail(f"plugins.updater.endpoints 缺少 latest.json 地址: {endpoints!r}") and good
    wf_dir = os.path.join(ROOT, "..", "..", ".github", "workflows")
    for wf in sorted(os.listdir(wf_dir)):
        if wf not in ("release.yml", "ci.yml"):
            continue
        text = open(os.path.join(wf_dir, wf), encoding="utf-8").read()
        if "TAURI_SIGNING_PRIVATE_KEY" not in text:
            good = fail(f"{wf} 未注入 TAURI_SIGNING_PRIVATE_KEY，带签名构建会失败") and good
        else:
            ok(f"{wf} 已注入签名密钥 secret")
    release = open(os.path.join(wf_dir, "release.yml"), encoding="utf-8").read()
    if "latest.json" in release and "*-setup.exe.sig" in release:
        ok("release.yml 会打包 .sig 并生成 latest.json")
    else:
        good = fail("release.yml 缺少 .sig 打包或 latest.json 生成步骤") and good
    return good


def main():
    print("=" * 60)
    print("screen-connection 仓库自检")
    print("=" * 60)
    good = all([check_versions(), check_bundle_refs(), check_single_app_dependencies(),
                check_js(), check_csharp_quote(), check_release_architectures(),
                check_brand_signing(), check_workflow_npm_scripts(), check_updater_config()])
    print("=" * 60)
    print("✅ 全部通过" if good else "❌ 存在问题")
    sys.exit(0 if good else 1)


if __name__ == "__main__":
    main()
