#!/usr/bin/env python3
"""识别当前 AI 助手宿主（WorkBuddy / 豆包工作 / 其他）。

为什么需要它：
- 本机可能同时装了 WorkBuddy 和豆包工作（例如 ~/.workbuddy 与 DoubaoWork 并存），
  只看某个目录是否存在会把豆包工作误判成 WorkBuddy。
- 只有在「WorkBuddy + 用户要双端同步」时，才走 WorkBuddy 资料库在线表分支；
  其他宿主仍走本技能原有的花生壳 / EdgeOne 方案。

判断依据（按可靠性排序）：
1. 显式参数 --host 或环境变量 DM_HOST；
2. 当前技能安装路径（本脚本所在目录的父目录）：~/.workbuddy/... 或 DoubaoWork/...；
3. 当前进程的父进程链（WorkBuddy / CodeBuddy vs 豆包 / Doubao）；
4. 环境变量名里的宿主标记（不读取、不输出环境变量的值）；
5. 当前工作目录。

输出一行 JSON，exit code 恒为 0，方便 Agent 直接解析：
{"host": "workbuddy|doubao|other|unknown", "confidence": "high|medium|low",
 "scores": {"workbuddy": 0, "doubao": 0}, "reasons": ["..."]}
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import subprocess
import sys
from pathlib import Path


def _norm(p: str) -> str:
    return p.replace("\\", "/").lower()


def _path_signal(path: str) -> tuple[str | None, str]:
    """返回 (宿主, 原因)。只看路径里的宿主目录名，不看是否存在。"""
    p = _norm(path)
    # 先判豆包：DoubaoWork 路径里不含 workbuddy，但豆包桌面端可能叫 Doubao
    if "doubaowork" in p or "/doubao" in p or "豆包" in p:
        return "doubao", "路径含 Doubao/DoubaoWork 标识"
    if "/.workbuddy" in p or "/workbuddy/" in p or "/.codebuddy" in p or "/codebuddy/" in p:
        return "workbuddy", "路径含 .workbuddy / CodeBuddy 标识"
    return None, ""


def _parent_chain(pid: int | None = None) -> list[str]:
    """返回当前进程及其祖先进程的可执行名（尽力而为，不依赖 psutil）。"""
    names: list[str] = []
    seen: set[int] = set()
    cur = pid or os.getpid()
    system = platform.system()
    for _ in range(24):
        if not cur or cur in seen:
            break
        seen.add(cur)
        if system == "Windows":
            name, ppid = _win_proc_info(cur)
        else:
            name, ppid = _posix_proc_info(cur)
        if name:
            names.append(name)
        if not ppid or ppid == cur:
            break
        cur = ppid
    return names


def _win_proc_info(pid: int) -> tuple[str, int]:
    try:
        out = subprocess.run(
            ["wmic", "process", "where", f"ProcessId={pid}", "get", "Name,ParentProcessId", "/value"],
            capture_output=True, text=True, timeout=3,
        ).stdout
        name = re.search(r"Name=(.+)", out)
        ppid = re.search(r"ParentProcessId=(\d+)", out)
        return (name.group(1).strip() if name else "", int(ppid.group(1)) if ppid else 0)
    except Exception:
        return "", 0


def _posix_proc_info(pid: int) -> tuple[str, int]:
    try:
        out = subprocess.run(
            ["ps", "-o", "ppid=,comm=", "-p", str(pid)],
            capture_output=True, text=True, timeout=3,
        ).stdout.strip()
        if not out:
            return "", 0
        # ppid 在前，comm 可能带空格
        m = re.match(r"(\d+)\s+(.*)", out)
        if not m:
            return "", 0
        return m.group(2).strip(), int(m.group(1))
    except Exception:
        return "", 0


def _chain_signal(names: list[str]) -> tuple[str | None, str]:
    joined = " ".join(_norm(n) for n in names)
    if any(k in joined for k in ("workbuddy", "work-buddy", "codebuddy")):
        return "workbuddy", "父进程链含 WorkBuddy/CodeBuddy"
    if any(k in joined for k in ("doubao", "doubaowork")):
        return "doubao", "父进程链含 Doubao/DoubaoWork"
    return None, ""


def _env_signal() -> tuple[str | None, str]:
    keys = [k.upper() for k in os.environ.keys()]
    has_wb = any(("WORKBUDDY" in k) or ("CODEBUDDY" in k) for k in keys)
    has_db = any(("DOUBAO" in k) for k in keys)
    if has_wb and not has_db:
        return "workbuddy", "环境变量名含 WORKBUDDY/CODEBUDDY"
    if has_db and not has_wb:
        return "doubao", "环境变量名含 DOUBAO"
    if has_wb and has_db:
        # 不凭环境变量名硬判，交给路径/进程信号
        return None, ""
    return None, ""


def _resolve_skill_dir(raw: str | None) -> str:
    if raw:
        return str(Path(raw).expanduser().resolve())
    # 本脚本位于 <skill>/scripts/detect_host.py
    return str(Path(__file__).resolve().parent.parent)


def detect(explicit: str | None = None, skill_dir: str | None = None) -> dict:
    scores = {"workbuddy": 0, "doubao": 0}
    reasons: list[str] = []
    order: list[tuple[str | None, str, int]] = []

    explicit = (explicit or os.environ.get("DM_HOST") or "").strip().lower()
    if explicit in ("workbuddy", "doubao", "other"):
        return {
            "host": explicit,
            "confidence": "high",
            "scores": scores,
            "reasons": [f"显式指定宿主：{explicit}"],
        }

    sd = _resolve_skill_dir(skill_dir)
    host, why = _path_signal(sd)
    if host:
        order.append((host, f"技能安装路径：{why}", 8))

    chain = _parent_chain()
    host, why = _chain_signal(chain)
    if host:
        order.append((host, f"进程链：{why}", 4))

    host, why = _env_signal()
    if host:
        order.append((host, f"环境变量：{why}", 2))

    host, why = _path_signal(os.getcwd())
    if host:
        order.append((host, f"当前目录：{why}", 1))

    for host, why, weight in order:
        if host in scores:
            scores[host] += weight
            reasons.append(why)

    wb, db = scores["workbuddy"], scores["doubao"]
    if wb == 0 and db == 0:
        return {
            "host": "other",
            "confidence": "low",
            "scores": scores,
            "reasons": reasons + ["没有发现 WorkBuddy / 豆包宿主信号，按其他宿主处理"],
        }
    if wb > db:
        host = "workbuddy"
        conf = "high" if wb >= 4 and db == 0 else "medium"
    elif db > wb:
        host = "doubao"
        conf = "high" if db >= 4 and wb == 0 else "medium"
    else:
        host = "unknown"
        conf = "low"
        reasons.append("WorkBuddy 与豆包信号互相冲突，无法自动判定")
    return {"host": host, "confidence": conf, "scores": scores, "reasons": reasons}


def main() -> int:
    ap = argparse.ArgumentParser(description="识别当前 AI 助手宿主（WorkBuddy / 豆包工作 / 其他）")
    ap.add_argument("--host", choices=["auto", "workbuddy", "doubao", "other"], default="auto",
                    help="显式指定宿主；auto 为自动识别")
    ap.add_argument("--skill-dir", default=None,
                    help="本技能的安装目录；默认取本脚本上一级目录")
    args = ap.parse_args()
    explicit = None if args.host == "auto" else args.host
    result = detect(explicit=explicit, skill_dir=args.skill_dir)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())