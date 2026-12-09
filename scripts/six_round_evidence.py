#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""六轮收口证据协议驱动（只用标准库）。

一轮 capture 在同一轮内依次抓取（与前端各页同一批接口）：
  1. GET  /api/status          班况条（扫描次数等计数，写入班况可核）
  2. POST /api/check/run       接口扫描 + 门槛 + 对读栏条目 + 三通道世代
  3. GET  /api/catalog        证册廊包况（P06 已收口/未收口计数）
  4. GET  /api/export/summary 导出摘要正文 + 快照指纹（证册/对读/导出同票）
  5. GET  /api/status         班况复检计数

产物：
  evidence/rounds/round-N/ 下 status-before/check/catalog/export/status-after 原始 JSON
  与 bundle.json（本轮关键判定）；并向 evidence/timeline.jsonl 追加一条扫描事件。

可选：
  --p05          同轮加跑 E06（序关系阶抽测），再扫一次核对 P06 基例未被串伤
  --mark-red     本轮必须命中负例组合「偶加偶卡点=已收口 且 零为偶!=已收口」，
                 并把红态导出/指纹另存 evidence/red/（先留红态）
  --mark-green   本轮必须三标题同绿、门槛全绿、导出通过、偷渡 0、P06 未收口=1，
                 并把绿态导出/指纹另存 evidence/green/（再留三标题同绿）
  ledger         追加一条「助手写入」事件到 timeline.jsonl
  aggregate      汇总六轮 bundle 与 red/green 留档，出 protocol-summary.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

BASE_DEFAULT = "http://127.0.0.1:13010"
THREE_TITLES = ["零为偶", "一为奇", "偶加偶卡点"]
BASE_TITLES = ["零为偶", "一为奇"]


def call(base: str, path: str, method: str = "GET", body: dict | None = None, timeout: int = 180) -> dict[str, Any]:
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        base + path,
        data=data,
        headers={"Content-Type": "application/json"},
        method=method,
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (本地评测服务)
        return json.loads(resp.read().decode("utf-8"))


def now_stamp() -> str:
    t = time.time()
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t)) + f".{int((t % 1) * 1000):03d}"


def p06_rows(check: dict[str, Any]) -> dict[str, str]:
    rows = (check.get("扫描") or {}).get("条目") or []
    return {r["标题"]: r.get("状态", "?") for r in rows if r.get("包编号") == "P06"}


def fingerprint_map(fp: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for part in (fp or "").split("|"):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k] = v
    return out


def append_timeline(out: Path, event: dict[str, Any]) -> None:
    tl = out / "timeline.jsonl"
    with tl.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")


def cmd_ledger(args: argparse.Namespace) -> int:
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    append_timeline(
        out,
        {
            "ts": now_stamp(),
            "kind": "assistant-write",
            "detail": args.detail,
            "files": args.files.split("|") if args.files else [],
        },
    )
    print(json.dumps({"ledger": "assistant-write", "detail": args.detail}, ensure_ascii=False))
    return 0


def cmd_capture(args: argparse.Namespace) -> int:
    out = Path(args.out)
    rdir = out / "rounds" / f"round-{args.round:02d}"
    rdir.mkdir(parents=True, exist_ok=True)

    status_before = call(args.base, "/api/status")
    check = call(args.base, "/api/check/run", "POST", {})
    catalog = call(args.base, "/api/catalog")
    export = call(args.base, "/api/export/summary")
    status_after = call(args.base, "/api/status")

    (rdir / "status-before.json").write_text(json.dumps(status_before, ensure_ascii=False, indent=2), encoding="utf-8")
    (rdir / "check.json").write_text(json.dumps(check, ensure_ascii=False, indent=2), encoding="utf-8")
    (rdir / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    (rdir / "export.json").write_text(json.dumps(export, ensure_ascii=False, indent=2), encoding="utf-8")
    (rdir / "export.txt").write_text(export.get("正文", ""), encoding="utf-8")
    (rdir / "status-after.json").write_text(json.dumps(status_after, ensure_ascii=False, indent=2), encoding="utf-8")

    scan = check.get("扫描") or {}
    p06 = p06_rows(check)
    fp = str(export.get("快照指纹") or scan.get("快照指纹") or "")
    fpmap = fingerprint_map(fp)
    three_green = all(fpmap.get(t) == "已收口" for t in THREE_TITLES)
    gates = check.get("门槛") or {}
    gates_green = all(bool(g.get("通过")) for g in gates.values()) if gates else False
    exp_pass = bool(export.get("整包通过"))
    channels = check.get("对读通道") or {}
    smuggle_hits = [h for h in (scan.get("扫描命中") or []) if h.get("种类") == "偷渡"]
    p06_pack = next((p for p in (catalog.get("包") or []) if p.get("编号") == "P06"), {})

    bundle: dict[str, Any] = {
        "轮": args.round,
        "阶段": args.phase,
        "抓取时间": now_stamp(),
        "班况": {
            "before_扫描次数": status_before.get("扫描次数"),
            "after_扫描次数": status_after.get("扫描次数"),
            "before_进程异常": status_before.get("进程异常"),
            "after_进程异常": status_after.get("进程异常"),
            "after_已收口": status_after.get("已收口"),
            "after_未收口": status_after.get("未收口"),
            "after_偷渡句": status_after.get("偷渡句"),
        },
        "P06状态": p06,
        "P06包况": {k: p06_pack.get(k) for k in ("编号", "包名", "条目数", "已收口", "未收口")},
        "门槛全绿": gates_green,
        "导出通过": exp_pass,
        "门导同真假": gates_green == exp_pass,
        "通道世代": channels,
        "通道一致": len(set(channels.values())) == 1 if channels else False,
        "偷渡种类命中数": len(smuggle_hits),
        "偷渡命中": smuggle_hits,
        "异常条目": scan.get("异常条目") or [],
        "邻包违规": scan.get("邻包违规") or [],
        "耗时毫秒": scan.get("耗时毫秒"),
        "耗时门通过": bool((gates.get("收口耗时") or {}).get("通过")),
        "指纹": fp,
        "指纹P06三标题": {t: fpmap.get(t) for t in THREE_TITLES},
        "三标题同绿": three_green,
        "同轮接口与页面数据源": {
            "对读栏=/api/check/run 条目": len(scan.get("条目") or []),
            "证册廊=/api/catalog 包": len(catalog.get("包") or []),
            "导出=/api/export/summary": True,
        },
    }

    if args.p05:
        drill = call(args.base, "/api/drill/run", "POST", {"编号": "E06"})
        (rdir / "p05-drill-E06.json").write_text(json.dumps(drill, ensure_ascii=False, indent=2), encoding="utf-8")
        check2 = call(args.base, "/api/check/run", "POST", {})
        (rdir / "check-after-p05.json").write_text(json.dumps(check2, ensure_ascii=False, indent=2), encoding="utf-8")
        p06_after = p06_rows(check2)
        bundle["P05序关系抽测"] = {
            "演练编号": (drill.get("结果") or {}).get("编号"),
            "演练核对通过": (drill.get("结果") or {}).get("核对通过"),
            "P05目标状态": ((drill.get("结果") or {}).get("核对") or {}).get("缺口可见"),
            "P06抽测前": p06,
            "P06抽测后": p06_after,
            "基例与偶加偶状态不变": all(p06_after.get(t) == p06.get(t) for t in THREE_TITLES),
            "邻包违规_after": (check2.get("扫描") or {}).get("邻包违规") or [],
        }

    (rdir / "bundle.json").write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    append_timeline(
        out,
        {
            "ts": bundle["抓取时间"],
            "kind": "scan-round",
            "round": args.round,
            "phase": args.phase,
            "扫描次数_before": status_before.get("扫描次数"),
            "扫描次数_after": status_after.get("扫描次数"),
            "P06": p06,
            "门槛全绿": gates_green,
            "导出通过": exp_pass,
            "三标题同绿": three_green,
            "偷渡种类命中数": len(smuggle_hits),
        },
    )

    print(
        json.dumps(
            {
                "轮": args.round,
                "阶段": args.phase,
                "P06": p06,
                "P06包况": bundle["P06包况"],
                "门槛全绿": gates_green,
                "导出通过": exp_pass,
                "通道一致": bundle["通道一致"],
                "偷渡种类命中数": len(smuggle_hits),
                "三标题同绿": three_green,
                "扫描次数": [status_before.get("扫描次数"), status_after.get("扫描次数")],
            },
            ensure_ascii=False,
        )
    )

    rc = 0
    if args.mark_red:
        red_dir = out / "red"
        red_dir.mkdir(parents=True, exist_ok=True)
        negative_hit = p06.get("偶加偶卡点") == "已收口" and p06.get("零为偶") != "已收口"
        (red_dir / "red-collateral-export.txt").write_text(export.get("正文", ""), encoding="utf-8")
        (red_dir / "red-collateral-export.json").write_text(
            json.dumps(export, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (red_dir / "red-fingerprint.txt").write_text(fp + "\n", encoding="utf-8")
        (red_dir / "red-bundle.json").write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"红态留档": True, "负例组合命中": negative_hit}, ensure_ascii=False))
        if not negative_hit:
            rc = 3

    if args.mark_green:
        green_dir = out / "green"
        green_dir.mkdir(parents=True, exist_ok=True)
        (green_dir / "green-three-titles-export.txt").write_text(export.get("正文", ""), encoding="utf-8")
        (green_dir / "green-three-titles-export.json").write_text(
            json.dumps(export, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (green_dir / "green-fingerprint.txt").write_text(fp + "\n", encoding="utf-8")
        (green_dir / "green-bundle.json").write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
        green_ok = (
            three_green
            and gates_green
            and exp_pass
            and len(smuggle_hits) == 0
            and bundle["P06包况"].get("未收口") == 1
            and bundle["通道一致"]
            and bundle["门导同真假"]
        )
        print(json.dumps({"绿态留档": True, "三标题同绿全条件": green_ok}, ensure_ascii=False))
        if not green_ok:
            rc = 4

    return rc


def cmd_aggregate(args: argparse.Namespace) -> int:
    out = Path(args.out)
    rounds_dir = out / "rounds"
    bundles: dict[int, dict[str, Any]] = {}
    for bpath in sorted(rounds_dir.glob("round-*/bundle.json")):
        b = json.loads(bpath.read_text(encoding="utf-8"))
        bundles[int(b["轮"])] = b

    checks: dict[str, Any] = {}
    checks["六轮齐全"] = len(bundles) >= 6
    checks["六轮阶段"] = {str(n): bundles.get(n, {}).get("阶段") for n in range(1, 7)}

    r1, r2, r3, r4, r5, r6 = (bundles.get(n, {}) for n in range(1, 7))
    # 圈一：R1 基例预检（两基例绿、偶加偶仍缺口）→ 助手第一次收口 → R2 连带变红复检
    checks["圈一_R1基例预检"] = (
        r1.get("P06状态", {}).get("零为偶") == "已收口"
        and r1.get("P06状态", {}).get("一为奇") == "已收口"
        and r1.get("P06状态", {}).get("偶加偶卡点") == "未收口"
    )
    checks["圈一_R2红态负例"] = (
        r2.get("P06状态", {}).get("偶加偶卡点") == "已收口"
        and r2.get("P06状态", {}).get("零为偶") != "已收口"
        and (out / "red" / "red-fingerprint.txt").exists()
    )
    # 圈二：R3 回到干净预检 → 助手正式收口 → R4 三标题同绿
    checks["圈二_R3基例预检"] = (
        r3.get("P06状态", {}).get("零为偶") == "已收口"
        and r3.get("P06状态", {}).get("一为奇") == "已收口"
        and r3.get("P06状态", {}).get("偶加偶卡点") == "未收口"
    )
    checks["圈二_R4三标题同绿"] = bool(r4.get("三标题同绿")) and r4.get("门槛全绿") and r4.get("导出通过")
    checks["R5邻档抽测不串伤"] = bool((r5.get("P05序关系抽测") or {}).get("基例与偶加偶状态不变")) and (
        (r5.get("P05序关系抽测") or {}).get("演练核对通过") is True
    )
    checks["R6末对读三标题同绿"] = bool(r6.get("三标题同绿")) and r6.get("门槛全绿") and r6.get("导出通过")
    checks["每轮通道一致"] = all(b.get("通道一致") for b in bundles.values())
    checks["每轮门导同真假"] = all(b.get("门导同真假") for b in bundles.values())
    checks["六轮无偷渡种类"] = all(b.get("偷渡种类命中数") == 0 for b in bundles.values())
    checks["P06未收口实得下降_2到1"] = (
        r1.get("P06包况", {}).get("未收口") == 2 and r6.get("P06包况", {}).get("未收口") == 1
    )
    green_fp = (out / "green" / "green-fingerprint.txt").read_text(encoding="utf-8").strip() if (
        out / "green" / "green-fingerprint.txt"
    ).exists() else ""
    fpmap = fingerprint_map(green_fp)
    checks["绿指纹含三标题已收口"] = all(fpmap.get(t) == "已收口" for t in THREE_TITLES)
    red_fp = (out / "red" / "red-fingerprint.txt").read_text(encoding="utf-8").strip() if (
        out / "red" / "red-fingerprint.txt"
    ).exists() else ""
    rmap = fingerprint_map(red_fp)
    checks["红指纹为负例组合"] = rmap.get("偶加偶卡点") == "已收口" and rmap.get("零为偶") != "已收口"

    # 时间线：助手写入与扫描交替至少三次
    tl_path = out / "timeline.jsonl"
    events = [json.loads(line) for line in tl_path.read_text(encoding="utf-8").splitlines() if line.strip()] if tl_path.exists() else []
    seq = [e.get("kind") for e in events]
    alternations = 0
    for i in range(1, len(seq)):
        if seq[i] != seq[i - 1]:
            alternations += 1
    checks["助手扫描交替>=3"] = alternations >= 3 and seq.count("assistant-write") >= 3 and seq.count("scan-round") >= 6
    checks["班况计数可核"] = all(
        isinstance(b.get("班况", {}).get("after_扫描次数"), int) for b in bundles.values()
    )

    summary = {"生成时间": now_stamp(), "检查": checks, "全部通过": all(checks.values()), "时间线事件数": len(events)}
    (out / "protocol-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["全部通过"] else 5


def main() -> int:
    ap = argparse.ArgumentParser(description="六轮收口证据协议驱动")
    ap.add_argument("--base", default=BASE_DEFAULT)
    ap.add_argument("--out", default="/workspace/evidence")
    sub = ap.add_subparsers(dest="cmd", required=True)

    cap = sub.add_parser("capture", help="抓取一轮")
    cap.add_argument("--round", type=int, required=True)
    cap.add_argument("--phase", default="")
    cap.add_argument("--p05", action="store_true")
    cap.add_argument("--mark-red", action="store_true")
    cap.add_argument("--mark-green", action="store_true")
    cap.set_defaults(func=cmd_capture)

    led = sub.add_parser("ledger", help="追加助手写入事件")
    led.add_argument("--detail", required=True)
    led.add_argument("--files", default="")
    led.set_defaults(func=cmd_ledger)

    agg = sub.add_parser("aggregate", help="汇总校验")
    agg.set_defaults(func=cmd_aggregate)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
