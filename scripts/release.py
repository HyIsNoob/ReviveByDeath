#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ReviveByDeath - Unified Build, Collect & Release Tool
Supports:
  1. Collecting all 6 build jars from subprojects into a clean './dist' folder.
  2. Building individual or all subprojects.
  3. Parsing CHANGELOG.md automatically for the target version.
  4. Auto-uploading all 6 jars to Modrinth via API.
  5. Auto-uploading all 6 jars to CurseForge via API.
  6. Dry-run mode to verify payloads and configurations before actual upload.
"""

import os
import sys
import shutil
import re
import json
import time
import argparse
import subprocess
from pathlib import Path

try:
    import requests
except ImportError:
    requests = None

# Ensure UTF-8 output on Windows terminal
if sys.platform == "win32":
    import io
    if hasattr(sys.stdout, "buffer"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
    if hasattr(sys.stderr, "buffer"):
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace", line_buffering=True)

ROOT_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT_DIR / "dist"
CHANGELOG_PATH = ROOT_DIR / "CHANGELOG.md"
ENV_PATH = ROOT_DIR / ".env"

# Project Information
MOD_NAME = "ReviveByDeath"
DEFAULT_MODRINTH_PROJECT_ID = "2IFO7WqO"   # slug: revive-by-death
DEFAULT_CURSEFORGE_PROJECT_ID = "1599709"  # slug: revivebydeath

# Subproject definitions
SUBPROJECTS = [
    {
        "id": "fabric-1.20.1",
        "name": "Fabric 1.20.1",
        "loader": "fabric",
        "mc": "1.20.1",
        "java": 17,
        "dir": ROOT_DIR / "fabric-1.20.1"
    },
    {
        "id": "forge-1.20.1",
        "name": "Forge 1.20.1",
        "loader": "forge",
        "mc": "1.20.1",
        "java": 17,
        "dir": ROOT_DIR / "forge-1.20.1"
    },
    {
        "id": "neoforge-1.20.1",
        "name": "NeoForge 1.20.1",
        "loader": "neoforge",
        "mc": "1.20.1",
        "java": 17,
        "dir": ROOT_DIR / "neoforge-1.20.1"
    },
    {
        "id": "fabric",
        "name": "Fabric 1.21.1",
        "loader": "fabric",
        "mc": "1.21.1",
        "java": 21,
        "dir": ROOT_DIR / "fabric"
    },
    {
        "id": "forge",
        "name": "Forge 1.21.1",
        "loader": "forge",
        "mc": "1.21.1",
        "java": 21,
        "dir": ROOT_DIR / "forge"
    },
    {
        "id": "neoforge",
        "name": "NeoForge 1.21.1",
        "loader": "neoforge",
        "mc": "1.21.1",
        "java": 21,
        "dir": ROOT_DIR / "neoforge"
    },
]

def load_env():
    """Load key-value pairs from .env if present."""
    env_vars = {}
    if ENV_PATH.exists():
        with open(ENV_PATH, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    env_vars[key.strip()] = val.strip().strip('"').strip("'")
    return env_vars

def get_config_var(key, default=None):
    """Retrieve config from environment variable, .env file, or default."""
    env_file = load_env()
    return os.environ.get(key) or env_file.get(key) or default

def get_changelog_for_version(target_version=None):
    """
    Extract version number and changelog text from CHANGELOG.md.
    If target_version is provided, extracts the section under '## {target_version}'.
    Otherwise, extracts the latest version section (first '## x.y.z' in the file).
    """
    if not CHANGELOG_PATH.exists():
        return target_version or "1.2.1", "Release update."
    
    content = CHANGELOG_PATH.read_text(encoding="utf-8")
    header_pattern = re.compile(r"^##\s+([0-9]+\.[0-9]+\.[0-9]+(?:-[a-zA-Z0-9.]+)?)\s*$", re.MULTILINE)
    matches = list(header_pattern.finditer(content))
    
    if not matches:
        return target_version or "1.2.1", content.strip()
        
    target_match = None
    target_idx = -1
    
    if target_version:
        for idx, m in enumerate(matches):
            if m.group(1).lower() == str(target_version).strip().lower():
                target_match = m
                target_idx = idx
                break
                
    if not target_match:
        target_match = matches[0]
        target_idx = 0
        version = target_match.group(1)
    else:
        version = target_match.group(1)
        
    start_pos = target_match.end()
    end_pos = matches[target_idx + 1].start() if target_idx + 1 < len(matches) else len(content)
    
    changelog_text = content[start_pos:end_pos].strip()
    return version, changelog_text

def collect_jars(target_version=None):
    """Collect release jars from all subprojects into ./dist directory, optionally filtering by target_version."""
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    collected = []
    
    print("\n" + "=" * 60)
    print(f"[*] Gom file mod từ các thư mục subproject vào '{DIST_DIR.name}/'...")
    if target_version:
        print(f"[*] Lọc theo phiên bản mod: {target_version}")
    print("=" * 60)
    
    for sub in SUBPROJECTS:
        build_libs = sub["dir"] / "build" / "libs"
        jars = []
        if build_libs.exists():
            jars = [
                f for f in build_libs.glob("*.jar")
                if not f.name.endswith("-sources.jar")
                and not f.name.endswith("-dev.jar")
                and not f.name.endswith("-javadoc.jar")
            ]
            if target_version:
                version_jars = [f for f in jars if f"-{target_version}" in f.name]
                if version_jars:
                    jars = version_jars
        
        dest_jar = None
        if jars:
            latest_jar = max(jars, key=lambda f: f.stat().st_mtime)
            dest_jar = DIST_DIR / latest_jar.name
            shutil.copy2(latest_jar, dest_jar)
        else:
            # Fallback: check existing files in ./dist
            dist_matches = [
                f for f in DIST_DIR.glob(f"*{sub['loader']}*{sub['mc']}*.jar")
                if not f.name.endswith("-sources.jar")
            ]
            if target_version:
                dist_matches = [f for f in dist_matches if f"-{target_version}" in f.name]
            if dist_matches:
                dest_jar = max(dist_matches, key=lambda f: f.stat().st_mtime)

        if not dest_jar or not dest_jar.exists():
            print(f"[!] Không tìm thấy file jar cho module: {sub['name']}")
            continue
            
        size_mb = dest_jar.stat().st_size / (1024 * 1024)
        java_ver = sub.get("java", 17 if "1.20.1" in sub["mc"] else 21)
        collected.append({
            "sub_id": sub["id"],
            "name": dest_jar.name,
            "path": dest_jar,
            "loader": sub["loader"],
            "mc": sub["mc"],
            "java": java_ver,
            "size_mb": size_mb,
            "display": sub["name"]
        })
        print(f"  [+] Đã sẵn sàng: {dest_jar.name} ({size_mb:.2f} MB) [MC {sub['mc']} | Loader {sub['loader']} | Java {java_ver}]")
        
    print("-" * 60)
    print(f"[THÀNH CÔNG] Đã chuẩn bị {len(collected)}/6 file mod trong thư mục: {DIST_DIR}")
    print("=" * 60 + "\n")
    return collected

def build_subproject(sub_id):
    """Build a single subproject or all subprojects using gradle wrapper."""
    targets = SUBPROJECTS if sub_id == "all" else [s for s in SUBPROJECTS if s["id"] == sub_id]
    
    if not targets:
        print(f"[!] Không tìm thấy subproject với id '{sub_id}'.")
        print(f"    Các tùy chọn hợp lệ: 'all', " + ", ".join(f"'{s['id']}'" for s in SUBPROJECTS))
        return False
        
    for sub in targets:
        print("\n" + "=" * 60)
        print(f"[*] Bắt đầu build subproject: {sub['name']} ({sub['dir'].name})...")
        print("=" * 60)
        
        gradlew = sub["dir"] / ("gradlew.bat" if sys.platform == "win32" else "gradlew")
        if not gradlew.exists():
            print(f"[!] Không tìm thấy gradlew tại: {gradlew}")
            return False
            
        cmd = [str(gradlew), "build", "-x", "test"]
        res = subprocess.run(cmd, cwd=str(sub["dir"]))
        if res.returncode != 0:
            print(f"[X] Build thất bại cho subproject: {sub['name']}")
            return False
        print(f"[OK] Build hoàn tất: {sub['name']}")
        
    collect_jars()
    return True

def upload_modrinth(jars, version, changelog, token, project_id, dry_run=False):
    """Upload collected jars to Modrinth."""
    if not requests:
        print("[!] Thư viện 'requests' chưa được cài đặt. Chạy 'pip install requests'.")
        return False
        
    if not token and not dry_run:
        print("[!] Lỗi: Chưa cung cấp MODRINTH_TOKEN (trong .env hoặc biến môi trường).")
        return False
        
    print("\n" + "=" * 60)
    print(f"[*] Bắt đầu upload lên Modrinth (Project ID / Slug: {project_id})")
    print(f"[*] Version: {version} | Dry Run: {dry_run}")
    print("=" * 60)
    
    url = "https://api.modrinth.com/v2/version"
    headers = {
        "Authorization": token or "",
        "User-Agent": f"HyIsNoob/ReviveByDeath/{version} (support@khanghy.dev)"
    }
    
    success_count = 0
    for item in jars:
        file_path = item["path"]
        loader = item["loader"]
        mc_ver = item["mc"]
        
        display_name = f"ReviveByDeath {version} [{item['display']}]"
        version_num = f"{version}-{loader}-{mc_ver}"
        
        metadata = {
            "name": display_name,
            "version_number": version_num,
            "changelog": changelog,
            "dependencies": [],
            "game_versions": [mc_ver],
            "version_type": "release",
            "loaders": [loader],
            "featured": True,
            "status": "listed",
            "project_id": project_id,
            "file_parts": ["file"],
            "primary_file": "file"
        }
        
        print(f"\n[-] Đang xử lý: {file_path.name}")
        print(f"    Tên phiên bản : {display_name}")
        print(f"    Version tag   : {version_num}")
        print(f"    Target        : Loader={loader}, Minecraft={mc_ver}")
        
        if dry_run:
            print(f"    [DRY-RUN] Bỏ qua gửi request. Payload kiểm tra hợp lệ.")
            success_count += 1
            continue
            
        with open(file_path, "rb") as f:
            files = {
                "data": (None, json.dumps(metadata), "application/json"),
                "file": (file_path.name, f, "application/java-archive")
            }
            try:
                resp = requests.post(url, headers=headers, files=files, timeout=120)
                if resp.status_code in (200, 201):
                    res_data = resp.json()
                    ver_id = res_data.get("id", "OK")
                    print(f"    [THÀNH CÔNG] Đã upload Modrinth! Version ID: {ver_id}")
                    success_count += 1
                else:
                    print(f"    [THẤT BẠI] HTTP {resp.status_code}: {resp.text}")
            except Exception as e:
                print(f"    [LỖI] Ngoại lệ khi upload: {e}")
                
    print(f"\n[XONG] Modrinth: {success_count}/{len(jars)} file đã được xử lý.")
    return success_count == len(jars)

def fetch_curseforge_game_versions(token):
    """Fetch version types and versions from CurseForge API."""
    if not requests or not token:
        return [], set()
    headers = {"X-Api-Token": token}
    try:
        # Fetch valid Minecraft version type IDs (e.g. Minecraft 1.20, Minecraft 1.21)
        r_types = requests.get("https://minecraft.curseforge.com/api/game/version-types", headers=headers, timeout=30)
        mc_type_ids = set()
        if r_types.status_code == 200:
            for item in r_types.json():
                slug = item.get("slug", "")
                name = item.get("name", "")
                if slug.startswith("minecraft-") or name.startswith("Minecraft"):
                    mc_type_ids.add(item.get("id"))
                    
        r_versions = requests.get("https://minecraft.curseforge.com/api/game/versions", headers=headers, timeout=30)
        if r_versions.status_code == 200:
            return r_versions.json(), mc_type_ids
    except Exception as e:
        print(f"[!] Không thể tải danh sách versions từ CurseForge: {e}")
    return [], set()

def resolve_curseforge_version_ids(mc_ver, loader, java_ver, all_cf_versions, mc_type_ids):
    """Resolve numerical CurseForge game version IDs for given MC version, loader, and Java version."""
    matched_ids = []
    
    loader_names = {
        "fabric": "Fabric",
        "forge": "Forge",
        "neoforge": "NeoForge"
    }
    target_loader_name = loader_names.get(loader, loader).lower()
    target_java_name = f"java {java_ver}".lower()
    
    for item in all_cf_versions:
        type_id = item.get("gameVersionTypeID")
        name = str(item.get("name", "")).strip().lower()
        v_id = item.get("id")
        
        # 1. Minecraft version (must match a Minecraft version type, e.g. 75125 for 1.20, 77784 for 1.21)
        if type_id in mc_type_ids and name == mc_ver.lower():
            matched_ids.append(v_id)
        # 2. ModLoader (type 68441: Fabric, Forge, NeoForge)
        elif type_id == 68441 and name == target_loader_name:
            matched_ids.append(v_id)
        # 3. Java version (type 2: Java 17, Java 21)
        elif type_id == 2 and name == target_java_name:
            matched_ids.append(v_id)
        # 4. Environment (type 75208: Client, Server) -> Mod supports both Client and Server
        elif type_id == 75208 and name in ["client", "server"]:
            matched_ids.append(v_id)
            
    return list(dict.fromkeys(matched_ids))

def upload_curseforge(jars, version, changelog, token, project_id, dry_run=False):
    """Upload collected jars to CurseForge."""
    if not requests:
        print("[!] Thư viện 'requests' chưa được cài đặt. Chạy 'pip install requests'.")
        return False
        
    if not token and not dry_run:
        print("[!] Lỗi: Chưa cung cấp CURSEFORGE_TOKEN (trong .env hoặc biến môi trường).")
        return False
        
    print("\n" + "=" * 60)
    print(f"[*] Bắt đầu upload lên CurseForge (Project ID: {project_id})")
    print(f"[*] Version: {version} | Dry Run: {dry_run}")
    print("=" * 60)
    
    cf_versions = []
    mc_type_ids = set()
    if token:
        print("[*] Đang lấy danh sách game version IDs từ CurseForge...")
        cf_versions, mc_type_ids = fetch_curseforge_game_versions(token)
        print(f"    Đã lấy {len(cf_versions)} version mappings.")
        
    url = f"https://minecraft.curseforge.com/api/projects/{project_id}/upload-file"
    headers = {"X-Api-Token": token or ""}
    
    success_count = 0
    for item in jars:
        file_path = item["path"]
        loader = item["loader"]
        mc_ver = item["mc"]
        java_ver = item.get("java", 17 if "1.20.1" in mc_ver else 21)
        
        display_name = f"ReviveByDeath {version} [{item['display']}]"
        version_ids = resolve_curseforge_version_ids(mc_ver, loader, java_ver, cf_versions, mc_type_ids) if cf_versions else []
        
        metadata = {
            "changelog": changelog,
            "changelogType": "markdown",
            "displayName": display_name,
            "gameVersions": version_ids,
            "releaseType": "release"
        }
        
        print(f"\n[-] Đang xử lý: {file_path.name}")
        print(f"    Tên hiển thị  : {display_name}")
        print(f"    Target        : Loader={loader}, Minecraft={mc_ver}, Java={java_ver}")
        print(f"    CurseForge IDs: {version_ids if version_ids else '(Tự động phát hiện bởi CurseForge)'}")
        
        if dry_run:
            print(f"    [DRY-RUN] Bỏ qua gửi request. Payload kiểm tra hợp lệ.")
            success_count += 1
            continue
            
        max_retries = 3
        for attempt in range(1, max_retries + 1):
            with open(file_path, "rb") as f:
                files = {
                    "metadata": (None, json.dumps(metadata), "application/json"),
                    "file": (file_path.name, f, "application/java-archive")
                }
                try:
                    resp = requests.post(url, headers=headers, files=files, timeout=180)
                    if resp.status_code == 200:
                        res_data = resp.json()
                        file_id = res_data.get("id", "OK")
                        print(f"    [THÀNH CÔNG] Đã upload CurseForge! File ID: {file_id}")
                        success_count += 1
                        break
                    else:
                        print(f"    [THẤT BẠI] HTTP {resp.status_code}: {resp.text}")
                        if 400 <= resp.status_code < 500 and resp.status_code != 429:
                            break
                except Exception as e:
                    print(f"    [CẢNH BÁO] Lần thử {attempt}/{max_retries} gặp lỗi: {e}")
                    if attempt < max_retries:
                        time.sleep(3)
                    else:
                        print(f"    [LỖI] Đã thử {max_retries} lần nhưng không thành công.")
                
    print(f"\n[XONG] CurseForge: {success_count}/{len(jars)} file đã được xử lý.")
    return success_count == len(jars)

def check_tokens():
    """Verify validity of MODRINTH_TOKEN and CURSEFORGE_TOKEN with detailed diagnostic report."""
    if not requests:
        print("[!] Thư viện 'requests' chưa được cài đặt. Chạy 'pip install requests'.")
        return False
        
    print("\n" + "=" * 65)
    print("      KIỂM TRA TÌNH TRẠNG TOKEN & KẾT NỐI API")
    print("=" * 65)
    
    mr_token = get_config_var("MODRINTH_TOKEN")
    cf_token = get_config_var("CURSEFORGE_TOKEN")
    mr_pid = get_config_var("MODRINTH_PROJECT_ID", DEFAULT_MODRINTH_PROJECT_ID)
    cf_pid = get_config_var("CURSEFORGE_PROJECT_ID", DEFAULT_CURSEFORGE_PROJECT_ID)
    
    print(f"[*] File cấu hình .env: {'ĐÃ TÌM THẤY' if ENV_PATH.exists() else 'CHƯA TẠO'}")
    print("-" * 65)
    
    all_ok = True
    
    # 1. Modrinth Check
    print("\n[1] KIỂM TRA MODRINTH:")
    if not mr_token:
        print("  [X] MODRINTH_TOKEN: CHƯA CÓ TRONG .env HOẶC BIẾN MÔI TRƯỜNG")
        all_ok = False
    else:
        masked_mr = mr_token[:6] + "..." + mr_token[-4:] if len(mr_token) > 10 else "***"
        print(f"  [+] MODRINTH_TOKEN: Đã tìm thấy ({masked_mr})")
        
        headers = {
            "Authorization": mr_token,
            "User-Agent": f"HyIsNoob/ReviveByDeath/TokenCheck (support@khanghy.dev)"
        }
        try:
            r_user = requests.get("https://api.modrinth.com/v2/user", headers=headers, timeout=15)
            if r_user.status_code == 200:
                user_info = r_user.json()
                username = user_info.get("username", "Unknown")
                role = user_info.get("role", "developer")
                print(f"  [OK] Token hợp lệ! Tài khoản: '{username}' (Vai trò: {role})")
            elif r_user.status_code == 401:
                print(f"  [X] Token không hợp lệ hoặc đã hết hạn! (HTTP 401 Unauthorized)")
                all_ok = False
            else:
                print(f"  [!] HTTP {r_user.status_code}: {r_user.text}")
                all_ok = False
        except Exception as e:
            print(f"  [X] Lỗi kết nối tới Modrinth: {e}")
            all_ok = False
            
        try:
            r_proj = requests.get(f"https://api.modrinth.com/v2/project/{mr_pid}", headers=headers, timeout=15)
            if r_proj.status_code == 200:
                p_data = r_proj.json()
                print(f"  [OK] Tìm thấy Project: '{p_data.get('title')}' (Slug: {p_data.get('slug')}, ID: {p_data.get('id')})")
            else:
                print(f"  [!] Cảnh báo không tìm thấy Project '{mr_pid}' (HTTP {r_proj.status_code})")
        except Exception as e:
            print(f"  [!] Lỗi khi truy vấn project Modrinth: {e}")
            
    # 2. CurseForge Check
    print("\n[2] KIỂM TRA CURSEFORGE:")
    if not cf_token:
        print("  [X] CURSEFORGE_TOKEN: CHƯA CÓ TRONG .env HOẶC BIẾN MÔI TRƯỜNG")
        all_ok = False
    else:
        masked_cf = cf_token[:6] + "..." + cf_token[-4:] if len(cf_token) > 10 else "***"
        print(f"  [+] CURSEFORGE_TOKEN: Đã tìm thấy ({masked_cf})")
        
        headers = {"X-Api-Token": cf_token}
        try:
            r_ver = requests.get("https://minecraft.curseforge.com/api/game/version-types", headers=headers, timeout=20)
            if r_ver.status_code == 200:
                print(f"  [OK] Token hợp lệ! Kết nối thành công tới CurseForge API.")
                print(f"  [+] Project ID thiết lập: {cf_pid}")
            elif r_ver.status_code in (400, 401, 403):
                print(f"  [X] Token không hợp lệ hoặc đã bị vô hiệu hóa! (HTTP {r_ver.status_code})")
                all_ok = False
            else:
                print(f"  [!] HTTP {r_ver.status_code}: {r_ver.text}")
                all_ok = False
        except Exception as e:
            print(f"  [X] Lỗi kết nối tới CurseForge: {e}")
            all_ok = False
            
    print("\n" + "=" * 65)
    if all_ok:
        print(" [KẾT LUẬN] TẤT CẢ TOKEN ĐỀU CHÍNH XÁC VÀ SẴN SÀNG ĐỂ RELEASE!")
    else:
        print(" [KẾT LUẬN] VUI LÒNG KIỂM TRA LẠI CÁC TOKEN BỊ BÁO LỖI Ở TRÊN!")
    print("=" * 65 + "\n")
    return all_ok

def open_dist_folder():
    """Open the dist folder in Windows File Explorer or default file manager."""
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        os.startfile(str(DIST_DIR))
    else:
        subprocess.run(["xdg-open", str(DIST_DIR)])
    print(f"[OK] Đã mở thư mục: {DIST_DIR}")

def main():
    parser = argparse.ArgumentParser(description="ReviveByDeath Release & Automation Tool")
    parser.add_argument("--collect", action="store_true", help="Gom tất cả file .jar từ 6 subproject vào thư mục ./dist")
    parser.add_argument("--build", nargs="?", const="all", help="Build subproject ('all' hoặc id cụ thể: neoforge, fabric, forge, neoforge-1.20.1, etc.)")
    parser.add_argument("--upload-modrinth", action="store_true", help="Tự động upload các file trong ./dist lên Modrinth")
    parser.add_argument("--upload-curseforge", action="store_true", help="Tự động upload các file trong ./dist lên CurseForge")
    parser.add_argument("--upload-all", action="store_true", help="Tự động upload lên cả Modrinth và CurseForge")
    parser.add_argument("--check-token", action="store_true", help="Kiểm tra tính hợp lệ của token Modrinth và CurseForge")
    parser.add_argument("--dry-run", action="store_true", help="Chạy thử nghiệm kiểm tra dữ liệu, không upload thật")
    parser.add_argument("--open", action="store_true", help="Mở thư mục ./dist trong Windows Explorer")
    parser.add_argument("--mod-version", help="Ghi đè version mod (mặc định lấy từ CHANGELOG.md)")
    
    args = parser.parse_args()
    
    if args.check_token:
        check_tokens()
        return
        
    version, changelog = get_changelog_for_version(args.mod_version)
        
    print(f"\n========================================================")
    print(f"   {MOD_NAME} Release Manager - Phiên bản: {version}")
    print(f"========================================================")
    print(f"[*] Changelog trích xuất từ CHANGELOG.md cho bản {version}:")
    for line in changelog.splitlines()[:5]:
        print(f"    {line}")
    if len(changelog.splitlines()) > 5:
        print(f"    ... ({len(changelog.splitlines()) - 5} dòng nữa)")
    print(f"--------------------------------------------------------")
    
    if args.build:
        build_subproject(args.build)
        
    if args.collect or (not args.build and not args.upload_modrinth and not args.upload_curseforge and not args.upload_all and not args.open):
        collect_jars(target_version=version)
        
    if args.open:
        open_dist_folder()
        
    jars = []
    if args.upload_modrinth or args.upload_curseforge or args.upload_all or args.dry_run:
        jars = collect_jars(target_version=version)
        if not jars:
            print("[!] Không có file jar nào trong ./dist để upload.")
            return
            
        modrinth_token = get_config_var("MODRINTH_TOKEN")
        curseforge_token = get_config_var("CURSEFORGE_TOKEN")
        modrinth_project_id = get_config_var("MODRINTH_PROJECT_ID", DEFAULT_MODRINTH_PROJECT_ID)
        curseforge_project_id = get_config_var("CURSEFORGE_PROJECT_ID", DEFAULT_CURSEFORGE_PROJECT_ID)
        
        if args.upload_modrinth or args.upload_all:
            upload_modrinth(jars, version, changelog, modrinth_token, modrinth_project_id, dry_run=args.dry_run)
            
        if args.upload_curseforge or args.upload_all:
            upload_curseforge(jars, version, changelog, curseforge_token, curseforge_project_id, dry_run=args.dry_run)

if __name__ == "__main__":
    main()
