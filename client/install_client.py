"""mc-dog 用戶端一鍵安裝（Windows / macOS / Linux，搭配官方 Minecraft 啟動器）。

做的事：
1. 找 Java 17+（用來執行 Forge 安裝檔；會優先使用官方啟動器內建的 Java）。
2. 從 Forge 官方 maven 下載安裝檔（核對 sha256），以 --installClient 安裝到 .minecraft。
   Forge 安裝檔會改寫啟動器裡名為「forge」的啟動檔；本腳本會先備份，安裝後還原原本那筆。
3. 建立獨立遊戲資料夾（不碰你其他模組包），依 pack/mods/*.pw.toml 從 Modrinth 下載模組並核對 sha512。
4. 產生繁體中文資源包（本機用 OpenCC 把模組的簡中轉繁中，加上 mc-dog 手寫翻譯），
   並把遊戲語言設成繁體中文（options.txt 的 lang:zh_tw）。缺 OpenCC 時會自動 pip 安裝 opencc==1.4.2。
4b. 依 pack/resourcepacks/*.pw.toml 從 Modrinth 下載材質包（核對 sha512）並啟用，排在繁中資源包下面。
4c. 依 pack/shaderpacks/*.pw.toml 從 Modrinth 下載光影包（核對 sha512）並預設啟用（遊戲內按 K 可一鍵開關）。
5. 在官方啟動器新增啟動檔「mc-dog 硬核伺服器」。
6. 有伺服器位址時，把它寫進「多人遊戲」清單（servers.dat）。位址來源：
   --server 參數；或自動從 Tailscale 找名為 xiaoyu 的分享節點。

用法（在本倉庫根目錄執行）：
    python client/install_client.py                 # 自動從 Tailscale 找伺服器
    python client/install_client.py --server 100.x.y.z
執行前請先「完全關閉」Minecraft 啟動器（它關閉時會覆寫啟動檔設定）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import tomllib
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "pack"
MAVEN = "https://maven.minecraftforge.net/net/minecraftforge/forge"
UA = {"User-Agent": "mc-dog-client-installer/0.1"}
PROFILE_ID = "mc-dog"
PROFILE_NAME = "mc-dog 硬核伺服器"
SERVER_NAME = "mc-dog 硬核伺服器"
GC_ARGS = "-XX:+UseG1GC -XX:+UnlockExperimentalVMOptions -XX:G1NewSizePercent=20 -XX:G1ReservePercent=20 -XX:MaxGCPauseMillis=50 -XX:G1HeapRegionSize=32M"
SYSTEM = platform.system()


def log(tag: str, msg: str) -> None:
    print(f"[{tag}] {msg}", flush=True)


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)


# ---------- 路徑 ----------
def default_mc_dir() -> Path:
    if SYSTEM == "Windows":
        return Path(os.environ["APPDATA"]) / ".minecraft"
    if SYSTEM == "Darwin":
        return Path.home() / "Library" / "Application Support" / "minecraft"
    return Path.home() / ".minecraft"


def default_game_dir() -> Path:
    if SYSTEM == "Windows":
        return Path(os.environ["APPDATA"]) / ".mc-dog"
    if SYSTEM == "Darwin":
        return Path.home() / "Library" / "Application Support" / "mc-dog"
    return Path.home() / ".mc-dog"


# ---------- Java ----------
def java_major(java: str) -> int | None:
    try:
        r = run([java, "-version"], timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    import re
    m = re.search(r'version "(\d+)(?:\.(\d+))?', r.stderr + r.stdout)
    if not m:
        return None
    major = int(m.group(1))
    return int(m.group(2) or 0) if major == 1 else major


def find_java(mc_dir: Path) -> str:
    exe = "java.exe" if SYSTEM == "Windows" else "java"
    cands: list[Path | str] = []
    if os.environ.get("MCDOG_JAVA"):
        cands.append(os.environ["MCDOG_JAVA"])
    roots = [mc_dir / "runtime", Path.home() / ".jdks"]
    if SYSTEM == "Windows":
        roots.append(Path(os.environ.get("LOCALAPPDATA", "")) / "Packages" / "Microsoft.4297127D64EC6_8wekyb3d8bbwe" / "LocalCache" / "Local" / "runtime")
    if SYSTEM == "Darwin":
        roots.append(Path("/Library/Java/JavaVirtualMachines"))
    for root in roots:
        if root.is_dir():
            cands += sorted(root.glob(f"**/bin/{exe}"))
    cands.append("java")
    for c in cands:
        v = java_major(str(c))
        if v and v >= 17:
            return str(c)
    hint = ("winget install EclipseAdoptium.Temurin.17.JRE" if SYSTEM == "Windows"
            else "brew install --cask temurin@17" if SYSTEM == "Darwin" else "用套件管理器安裝 OpenJDK 17")
    raise SystemExit(f"[阻擋] 找不到 Java 17 以上。請先用官方啟動器玩過一次 1.20.1，或安裝 Java 17：{hint}")


# ---------- 下載 ----------
def fetch(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()


def file_hash(path: Path, algo: str) -> str:
    h = hashlib.new(algo)
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download_verified(url: str, dest: Path, algo: str, expected: str) -> None:
    if dest.exists() and file_hash(dest, algo) == expected:
        return
    data = fetch(url)
    if hashlib.new(algo, data).hexdigest() != expected:
        raise SystemExit(f"[失敗] 雜湊不符：{url}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    log("下載", f"{dest.name}（{len(data) / 1e6:.1f} MB）")


# ---------- 啟動器 ----------
def launcher_running() -> bool:
    if SYSTEM == "Windows":
        out = run(["tasklist"]).stdout.lower()
        return "minecraftlauncher.exe" in out or "\nminecraft.exe" in out
    r = run(["pgrep", "-if", "minecraft.*launcher"])
    return r.returncode == 0 and bool(r.stdout.strip())


def profile_files(mc_dir: Path) -> list[Path]:
    files = [p for p in (mc_dir / "launcher_profiles.json", mc_dir / "launcher_profiles_microsoft_store.json") if p.exists()]
    if not files:
        raise SystemExit("[阻擋] 找不到 launcher_profiles.json：請先開啟官方 Minecraft 啟動器並登入一次，再關掉它重跑本腳本。")
    return files


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8-sig"))


def write_json(p: Path, d: dict) -> None:
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# ---------- Forge ----------
def install_forge(java: str, mc_dir: Path, mc: str, forge: str) -> str:
    version_id = f"{mc}-forge-{forge}"
    if (mc_dir / "versions" / version_id / f"{version_id}.json").exists():
        log("OK", f"Forge {version_id} 已安裝")
        return version_id
    files = profile_files(mc_dir)
    before = {p: read_json(p) for p in files}
    full = f"{mc}-{forge}"
    name = f"forge-{full}-installer.jar"
    expected = fetch(f"{MAVEN}/{full}/{name}.sha256").decode().split()[0].strip().lower()
    with tempfile.TemporaryDirectory() as td:
        inst = Path(td) / name
        download_verified(f"{MAVEN}/{full}/{name}", inst, "sha256", expected)
        log("安裝", "執行 Forge 用戶端安裝（會下載原版 1.20.1 與函式庫，需數分鐘）")
        r = run([java, "-jar", str(inst), "--installClient", str(mc_dir)], cwd=td)
    if r.returncode != 0 or not (mc_dir / "versions" / version_id).exists():
        print("\n".join((r.stdout + r.stderr).splitlines()[-30:]))
        raise SystemExit(f"[失敗] Forge 用戶端安裝失敗（Exit Code {r.returncode}）")
    # 還原 Forge 安裝檔改寫的「forge」啟動檔（避免動到使用者原本的模組包啟動檔）
    for p, old in before.items():
        cur = read_json(p)
        profiles = cur.setdefault("profiles", {})
        if "forge" in old.get("profiles", {}):
            profiles["forge"] = old["profiles"]["forge"]
        else:
            profiles.pop("forge", None)
        write_json(p, cur)
    log("OK", f"Forge {version_id} 安裝完成（原本的 forge 啟動檔已還原）")
    return version_id


# ---------- 模組 ----------
def sync_mods(game_dir: Path) -> int:
    wanted: dict[str, tuple[str, str, str]] = {}
    for t in sorted((PACK / "mods").glob("*.pw.toml")):
        with t.open("rb") as f:
            meta = tomllib.load(f)
        if meta.get("side", "both") == "server":
            continue
        d = meta["download"]
        wanted[meta["filename"]] = (d["url"], d["hash-format"], d["hash"].lower())
    mods = game_dir / "mods"
    mods.mkdir(parents=True, exist_ok=True)
    for jar in mods.glob("*.jar"):
        if jar.name not in wanted:
            jar.unlink()
            log("清除", f"舊模組 {jar.name}")
    for fname, (url, algo, h) in wanted.items():
        download_verified(url, mods / fname, algo, h)
    log("OK", f"用戶端模組 {len(wanted)} 個已就位並通過雜湊核對")
    return len(wanted)


# ---------- 材質包 ----------
MANAGED_RP = ".mcdog-managed.json"  # 記錄本腳本裝過哪些材質包，只清自己裝的，不動玩家自己放的


def sync_resourcepacks(game_dir: Path) -> list[str]:
    """依 pack/resourcepacks/*.pw.toml 下載材質包（核對 sha512），清掉本腳本以前裝、現在不要的。"""
    wanted: dict[str, tuple[str, str, str]] = {}
    for t in sorted((PACK / "resourcepacks").glob("*.pw.toml")):
        with t.open("rb") as f:
            meta = tomllib.load(f)
        if meta.get("side", "both") == "server":
            continue
        d = meta["download"]
        wanted[meta["filename"]] = (d["url"], d["hash-format"], d["hash"].lower())
    rp = game_dir / "resourcepacks"
    rp.mkdir(parents=True, exist_ok=True)
    record = rp / MANAGED_RP
    old = json.loads(record.read_text(encoding="utf-8")) if record.is_file() else []
    for name in old:
        if name not in wanted and (rp / name).is_file():
            (rp / name).unlink()
            log("清除", f"舊材質包 {name}")
    for fname, (url, algo, h) in wanted.items():
        download_verified(url, rp / fname, algo, h)
    record.write_text(json.dumps(sorted(wanted), ensure_ascii=False) + "\n", encoding="utf-8")
    enable_resourcepacks(game_dir, list(wanted), old)
    if wanted:
        log("OK", f"材質包已啟用：{'、'.join(wanted)}（繁中資源包維持在最上層）")
    return list(wanted)


def enable_resourcepacks(game_dir: Path, names: list[str], old: list[str]) -> None:
    """options.txt 的 resourcePacks：確保 vanilla/mod_resources 在前，材質包居中，繁中資源包永遠在最上層（最尾端）。"""
    import zh_tw_pack as zp
    p = game_dir / "options.txt"
    lines = p.read_text(encoding="utf-8").splitlines() if p.is_file() else []
    ours = {f"file/{n}" for n in [*names, *old]}
    new_entries = [f"file/{n}" for n in names]
    zh = f"file/{zp.PACK_NAME}"
    out, seen = [], False
    for ln in lines:
        if ln.startswith("resourcePacks:") or ln.startswith("incompatibleResourcePacks:"):
            key, raw = ln.split(":", 1)
            try:
                packs = json.loads(raw)
            except json.JSONDecodeError:
                packs = []
            packs = [x for x in packs if x not in ours]
            if key == "resourcePacks":
                seen = True
                rest = [x for x in packs if x not in ("vanilla", "mod_resources", zh)]
                packs = ["vanilla", "mod_resources", *rest, *new_entries, zh]
            else:
                packs = [x for x in packs if x != zh]
            ln = f"{key}:" + json.dumps(packs)
        out.append(ln)
    if not seen:
        out.append("resourcePacks:" + json.dumps(["vanilla", "mod_resources", *new_entries, zh]))
    p.write_text("\n".join(out) + "\n", encoding="utf-8")


# ---------- 光影包 ----------
def sync_shaderpacks(game_dir: Path) -> list[str]:
    """依 pack/shaderpacks/*.pw.toml 下載光影包（核對 sha512），清掉本腳本以前裝、現在不要的。"""
    sp_meta = PACK / "shaderpacks"
    if not sp_meta.is_dir():
        return []
    wanted: dict[str, tuple[str, str, str]] = {}
    for t in sorted(sp_meta.glob("*.pw.toml")):
        with t.open("rb") as f:
            meta = tomllib.load(f)
        if meta.get("side", "both") == "server":
            continue
        d = meta["download"]
        wanted[meta["filename"]] = (d["url"], d["hash-format"], d["hash"].lower())
    sp = game_dir / "shaderpacks"
    sp.mkdir(parents=True, exist_ok=True)
    record = sp / MANAGED_RP
    old = json.loads(record.read_text(encoding="utf-8")) if record.is_file() else []
    for name in old:
        if name not in wanted and (sp / name).is_file():
            (sp / name).unlink()
            log("清除", f"舊光影包 {name}")
    for fname, (url, algo, h) in wanted.items():
        download_verified(url, sp / fname, algo, h)
    with record.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(sorted(wanted), ensure_ascii=False) + "\n")
    if wanted:
        primary = next(iter(wanted))
        enable_shaderpack(game_dir, primary, old)
        log("OK", f"光影包已啟用：{primary}（遊戲內按 K 可一鍵開關）")
    return list(wanted)


def enable_shaderpack(game_dir: Path, shader_name: str, old: list[str]) -> None:
    """透過 config/oculus.properties 預設啟用受管光影，但尊重玩家自行更換的非受管光影。"""
    cfg = game_dir / "config" / "oculus.properties"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    if not cfg.is_file():
        with cfg.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(f"shaderPack={shader_name}\nenableShaders=true\n")
        return
    lines = cfg.read_text(encoding="utf-8").splitlines()
    cur_pack = None
    for ln in lines:
        if ln.startswith("shaderPack="):
            cur_pack = ln.split("=", 1)[1].strip()
            break
    if cur_pack not in (None, "", *old):
        return  # 玩家已改用自訂光影或保留原有設定
    out = []
    seen_pack = seen_enable = False
    for ln in lines:
        if ln.startswith("shaderPack="):
            out.append(f"shaderPack={shader_name}")
            seen_pack = True
        elif ln.startswith("enableShaders="):
            out.append("enableShaders=true")
            seen_enable = True
        else:
            out.append(ln)
    if not seen_pack:
        out.append(f"shaderPack={shader_name}")
    if not seen_enable:
        out.append("enableShaders=true")
    with cfg.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(out) + "\n")


def enable_thirst_hand_drinking(game_dir: Path) -> None:
    """啟用空手蹲下右鍵水源喝水（需伺服器與玩家端 config/thirst/common.toml 同步設為 true）。"""
    cfg = game_dir / "config" / "thirst" / "common.toml"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    if not cfg.is_file():
        with cfg.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write('["Drinking Mechanics"]\n\tcanDrinkByHand = true\n')
    else:
        text = cfg.read_text(encoding="utf-8")
        if re.search(r"(?m)^\s*canDrinkByHand\s*=", text):
            new_text = re.sub(r"(?m)^(\s*canDrinkByHand\s*=\s*)false\b", r"\1true", text)
        elif re.search(r'(?m)^\s*\["Drinking Mechanics"\]\s*$', text):
            new_text = re.sub(
                r'(?m)^(\s*\["Drinking Mechanics"\]\s*)$',
                r"\1\n\tcanDrinkByHand = true",
                text,
                count=1,
            )
        else:
            sep = "" if text.endswith("\n") or not text else "\n"
            new_text = f'{text}{sep}\n["Drinking Mechanics"]\n\tcanDrinkByHand = true\n'
        if new_text != text:
            with cfg.open("w", encoding="utf-8", newline="\n") as fh:
                fh.write(new_text)

    client_cfg = game_dir / "config" / "thirst" / "client.toml"
    if not client_cfg.is_file():
        with client_cfg.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write('["Client Drink Mechanics"]\n\tDrinkBothHandNeeded = false\n')
    else:
        ctext = client_cfg.read_text(encoding="utf-8")
        if re.search(r"(?m)^\s*DrinkBothHandNeeded\s*=", ctext):
            new_ctext = re.sub(r"(?m)^(\s*DrinkBothHandNeeded\s*=\s*)true\b", r"\1false", ctext)
        elif re.search(r'(?m)^\s*\["Client Drink Mechanics"\]\s*$', ctext):
            new_ctext = re.sub(
                r'(?m)^(\s*\["Client Drink Mechanics"\]\s*)$',
                r"\1\n\tDrinkBothHandNeeded = false",
                ctext,
                count=1,
            )
        else:
            sep = "" if ctext.endswith("\n") or not ctext else "\n"
            new_ctext = f'{ctext}{sep}\n["Client Drink Mechanics"]\n\tDrinkBothHandNeeded = false\n'
        if new_ctext != ctext:
            with client_cfg.open("w", encoding="utf-8", newline="\n") as fh:
                fh.write(new_ctext)

    log("設定", "已啟用空手蹲下喝水（canDrinkByHand = true，副手可持盾牌：DrinkBothHandNeeded = false）")


def disable_epicfight_health_bar(game_dir: Path) -> None:
    """關閉 Epic Fight 頭頂血條以避開夜魅坐騎 NPE 閃退（血量改由 Jade 顯示）。"""
    cfg = game_dir / "config" / "epicfight-client.toml"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    if not cfg.is_file():
        with cfg.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write('[ingame]\n\thealth_bar_show_option = "NONE"\n')
    else:
        text = cfg.read_text(encoding="utf-8")
        if re.search(r"(?m)^\s*health_bar_show_option\s*=", text):
            new_text = re.sub(
                r'(?m)^(\s*health_bar_show_option\s*=\s*)"[^"]*"',
                r'\1"NONE"',
                text,
            )
        elif re.search(r"(?m)^\s*\[ingame\]\s*$", text):
            new_text = re.sub(
                r"(?m)^(\s*\[ingame\]\s*)$",
                r'\1\n\thealth_bar_show_option = "NONE"',
                text,
                count=1,
            )
        else:
            sep = "" if text.endswith("\n") or not text else "\n"
            new_text = f'{text}{sep}\n[ingame]\n\thealth_bar_show_option = "NONE"\n'
        if new_text != text:
            with cfg.open("w", encoding="utf-8", newline="\n") as fh:
                fh.write(new_text)
    log("設定", '已關閉 Epic Fight 頭頂血條（health_bar_show_option = "NONE"，血量改由 Jade 顯示）')


# ---------- 繁體中文 ----------
OPENCC_SPEC = "opencc==1.4.2"  # 官方 BYVoid/OpenCC（Apache-2.0）


def ensure_opencc() -> bool:
    try:
        import opencc  # noqa: F401
        return True
    except ImportError:
        pass
    log("安裝", f"{OPENCC_SPEC}（官方 BYVoid/OpenCC，用來把簡體中文轉成台灣繁體）")
    in_venv = sys.prefix != sys.base_prefix
    if in_venv:
        attempts = [[sys.executable, "-m", "pip", "install", OPENCC_SPEC]]
    else:
        attempts = [
            [sys.executable, "-m", "pip", "install", "--user", OPENCC_SPEC],
            [sys.executable, "-m", "pip", "install", "--user", "--break-system-packages", OPENCC_SPEC],
        ]
    last_cmd = attempts[-1]
    last_err = ""
    ok = False
    for cmd in attempts:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0:
            ok = True
            break
        last_cmd = cmd
        last_err = (r.stderr or r.stdout).strip().splitlines()[-1] if (r.stderr or r.stdout).strip() else f"exit {r.returncode}"
    if ok:
        import importlib
        import site
        importlib.invalidate_caches()
        if not in_venv:
            user_site = site.getusersitepackages()
            if user_site and user_site not in sys.path:
                sys.path.append(user_site)
        try:
            import opencc  # noqa: F401
            return True
        except ImportError:
            last_err = "安裝完成但仍無法 import opencc"
    log("警告", f"OpenCC 安裝失敗（{last_err}），這次只套用手寫翻譯。可手動執行：\n"
        f"    {' '.join(last_cmd)}\n  再重跑本腳本。")
    return False


def setup_zh_tw(game_dir: Path) -> bool:
    has_opencc = ensure_opencc()
    import zh_tw_pack as zp
    dest, n_ns, n_keys = zp.build(game_dir / "mods", game_dir)
    zp.set_options(game_dir)
    log("OK", f"繁中資源包 {dest.name}：{n_ns} 個命名空間、補上 {n_keys} 條翻譯"
        + ("" if has_opencc else "（未含簡轉繁）") + "；遊戲語言已設為繁體中文")
    return has_opencc


# ---------- 啟動檔 ----------
def add_profile(mc_dir: Path, version_id: str, game_dir: Path, xmx: str) -> None:
    now = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())
    for p in profile_files(mc_dir):
        shutil.copy2(p, p.with_name(p.name + ".mcdog.bak"))
        d = read_json(p)
        prof = d.setdefault("profiles", {}).get(PROFILE_ID, {"created": now})
        prof.update({
            "name": PROFILE_NAME,
            "type": "custom",
            "lastVersionId": version_id,
            "gameDir": str(game_dir),
            "javaArgs": f"-Xmx{xmx} {GC_ARGS}",
            "icon": "Furnace",
            "lastUsed": now,
        })
        d["profiles"][PROFILE_ID] = prof
        write_json(p, d)
    log("OK", f"啟動器已新增啟動檔「{PROFILE_NAME}」（遊戲資料夾 {game_dir}，記憶體 {xmx}）")


# ---------- 伺服器清單（servers.dat，NBT） ----------
def _nbt_str(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack(">H", len(b)) + b


def write_servers_dat(game_dir: Path, ip: str) -> None:
    entry = (b"\x08" + _nbt_str("name") + _nbt_str(SERVER_NAME)
             + b"\x08" + _nbt_str("ip") + _nbt_str(ip) + b"\x00")
    data = (b"\x0a" + _nbt_str("") + b"\x09" + _nbt_str("servers") + b"\x0a"
            + struct.pack(">i", 1) + entry + b"\x00")
    game_dir.mkdir(parents=True, exist_ok=True)
    (game_dir / "servers.dat").write_bytes(data)
    log("OK", f"多人遊戲清單已加入「{SERVER_NAME}」→ {ip}")


# ---------- Tailscale ----------
def tailscale_exe() -> str | None:
    for c in ("tailscale", r"C:\Program Files\Tailscale\tailscale.exe",
              "/Applications/Tailscale.app/Contents/MacOS/Tailscale", "/usr/local/bin/tailscale"):
        if shutil.which(c) or Path(c).exists():
            return c
    return None


def find_server_via_tailscale(host: str) -> str | None:
    ts = tailscale_exe()
    if not ts:
        log("提醒", "沒有安裝 Tailscale：朋友請先安裝並登入，再接受主機分享給你的連結（見 README）。")
        return None
    r = run([ts, "status", "--json"], timeout=30)
    if r.returncode != 0:
        log("提醒", "Tailscale 尚未登入或未連線：請先登入並接受分享連結。")
        return None
    peers = (json.loads(r.stdout).get("Peer") or {}).values()
    for p in peers:
        names = {p.get("HostName", "").lower(), p.get("DNSName", "").split(".")[0].lower()}
        if host.lower() in names and p.get("TailscaleIPs"):
            ip = next((i for i in p["TailscaleIPs"] if "." in i), p["TailscaleIPs"][0])
            log("OK", f"在 Tailscale 找到伺服器 {host} → {ip}（{'線上' if p.get('Online') else '目前離線'}）")
            return ip
    log("提醒", f"Tailscale 裡找不到名為「{host}」的機器：請確認已接受主機的分享連結，或改用 --server 指定位址。")
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description="mc-dog 用戶端一鍵安裝（官方 Minecraft 啟動器）")
    ap.add_argument("--server", help="伺服器位址（Tailscale 100.x.y.z）；省略時自動從 Tailscale 找")
    ap.add_argument("--server-host", default="xiaoyu", help="Tailscale 上伺服器的機器名稱（預設 xiaoyu）")
    ap.add_argument("--mc-dir", type=Path, default=default_mc_dir(), help="官方啟動器資料夾（.minecraft）")
    ap.add_argument("--game-dir", type=Path, default=default_game_dir(), help="本模組包專用遊戲資料夾")
    ap.add_argument("--xmx", default="6G", help="遊戲記憶體上限（預設 6G）")
    a = ap.parse_args()

    if launcher_running():
        raise SystemExit("[阻擋] Minecraft 啟動器正在執行：請完全關閉後再重跑（它關閉時會覆寫啟動檔）。")
    if not a.mc_dir.is_dir():
        raise SystemExit(f"[阻擋] 找不到 {a.mc_dir}：請先安裝官方 Minecraft 啟動器並登入一次。")
    with (PACK / "pack.toml").open("rb") as f:
        v = tomllib.load(f)["versions"]
    java = find_java(a.mc_dir)
    log("OK", f"Java：{java}")
    version_id = install_forge(java, a.mc_dir, v["minecraft"], v["forge"])
    sync_mods(a.game_dir)
    has_opencc = setup_zh_tw(a.game_dir)
    sync_resourcepacks(a.game_dir)
    sync_shaderpacks(a.game_dir)
    enable_thirst_hand_drinking(a.game_dir)
    disable_epicfight_health_bar(a.game_dir)
    add_profile(a.mc_dir, version_id, a.game_dir, a.xmx)
    ip = a.server or find_server_via_tailscale(a.server_host)
    if ip:
        write_servers_dat(a.game_dir, ip)
    print()
    if not has_opencc:
        log("提醒", "這次未成功安裝 OpenCC，部分模組仍會顯示英文。請依上方警告手動安裝 opencc==1.4.2 後重跑本腳本。")
    log("完成", f"打開 Minecraft 啟動器 → 選「{PROFILE_NAME}」→ 開始遊戲 → 多人遊戲"
        + (f" → 點「{SERVER_NAME}」" if ip else " → 新增伺服器，輸入主機給你的位址")
        + "（遊戲內按 K 可開關光影）")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit as e:
        if isinstance(e.code, str):
            print(e.code)
            sys.exit(2 if e.code.startswith("[阻擋]") else 1)
        raise
