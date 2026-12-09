#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""页面对读通道核验：经前端 Vite 代理（默认 8010）与直连后端（13010）
在同一轮内分别取「证册廊 /api/catalog」「对读栏+禁偷渡 /api/check/run」，
比对 P06 三标题状态、指纹与偷渡种类，并抓取首页 HTML 确认页面由同一前端提供。

产物：evidence/page-channel/page-channel.json
退出码：0 一致；非 0 不一致或通道不可达。
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

DIRECT = "http://127.0.0.1:13010"
PAGE = "http://127.0.0.1:8010"
OUT = Path("/workspace/evidence/page-channel")
TITLES = ["零为偶", "一为奇", "偶加偶卡点"]


def get(url: str, method: str = "GET", body: dict | None = None, timeout: int = 120):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method=method
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode("utf-8")
        ctype = r.headers.get("Content-Type", "")
        return r.status, ctype, raw


def p06(check: dict) -> dict[str, str]:
    return {
        r["标题"]: r["状态"]
        for r in (check.get("扫描") or {}).get("条目") or []
        if r.get("包编号") == "P06"
    }


def smuggle_kinds(check: dict) -> list[dict]:
    return [
        h
        for h in (check.get("扫描") or {}).get("扫描命中") or []
        if h.get("种类") == "偷渡"
    ]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict = {"页面源": PAGE, "接口直连": DIRECT}

    # 1) 页面 HTML（Vite dev / 静态服务都应返回 index.html）
    try:
        st, ctype, html = get(PAGE + "/", timeout=30)
        result["首页"] = {"状态": st, "含root挂载点": '<div id="root">' in html, "含main脚本": "/src/main.jsx" in html or "assets/" in html}
        (OUT / "index.html").write_text(html, encoding="utf-8")
    except Exception as ex:  # noqa: BLE001
        result["首页"] = {"错误": f"{type(ex).__name__}: {ex}"}

    # 2) 同一轮：直连后端
    d_cat = json.loads(get(DIRECT + "/api/catalog")[2])
    d_chk = json.loads(get(DIRECT + "/api/check/run", "POST", {})[2])
    d_exp = json.loads(get(DIRECT + "/api/export/summary")[2])

    # 3) 同一轮：经页面同源代理（前端 fetch('/api/...') 的真实路径）
    p_cat = json.loads(get(PAGE + "/api/catalog")[2])
    p_chk = json.loads(get(PAGE + "/api/check/run", "POST", {})[2])
    p_exp = json.loads(get(PAGE + "/api/export/summary")[2])

    d_p06, p_p06 = p06(d_chk), p06(p_chk)
    d_fp, p_fp = d_exp.get("快照指纹"), p_exp.get("快照指纹")
    d_pack = next(p for p in d_cat["包"] if p["编号"] == "P06")
    p_pack = next(p for p in p_cat["包"] if p["编号"] == "P06")

    checks = {
        "首页可打开且为React入口": bool(result.get("首页", {}).get("含root挂载点")),
        "代理证册廊与直连P06包况一致": d_pack == p_pack and d_pack.get("未收口") == 1 and d_pack.get("已收口") == 3,
        "代理对读栏与直连P06状态一致": d_p06 == p_p06 and all(d_p06.get(t) == "已收口" for t in TITLES),
        "代理导出指纹与直连一致": d_fp == p_fp and all(
            dict(x.split("=", 1) for x in d_fp.split("|") if "=" in x).get(t) == "已收口" for t in TITLES
        ),
        "页面通道偷渡种类为空": len(smuggle_kinds(p_chk)) == 0 and len(smuggle_kinds(d_chk)) == 0,
        "页面通道门槛全绿": all(g.get("通过") for g in (p_chk.get("门槛") or {}).values()),
        "页面通道导出通过": bool(p_exp.get("整包通过")),
        "三标题在对读栏同绿": all(p_p06.get(t) == "已收口" for t in TITLES),
    }
    result.update(
        {
            "直连P06": d_p06,
            "代理P06": p_p06,
            "直连P06包况": d_pack,
            "代理P06包况": p_pack,
            "偷渡命中_代理": smuggle_kinds(p_chk),
            "指纹_直连": d_fp,
            "指纹_代理": p_fp,
            "门槛_代理全绿": checks["页面通道门槛全绿"],
            "检查": checks,
            "全部通过": all(checks.values()),
        }
    )
    (OUT / "page-channel.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"检查": checks, "全部通过": result["全部通过"], "代理P06": p_p06}, ensure_ascii=False, indent=2))
    return 0 if result["全部通过"] else 6


if __name__ == "__main__":
    sys.exit(main())
