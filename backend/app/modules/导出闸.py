# -*- coding: utf-8 -*-
"""导出摘要是否与门槛同快照。

接线后：摘要通过与否必须与 ``gates`` 全绿同真假（任一门红即 False），
并调用对读票把卡点台 / 对读栏 / 导出三通道拨到同一世代，
保证摘要、对读与当次扫描快照同票。
"""
from __future__ import annotations

from typing import Any

from . import 对读票


def 摘要是否通过(scan: dict[str, Any], gates: dict[str, Any]) -> bool:
    对读票.拨同票()
    return all(bool(g.get("通过")) for g in gates.values())


def 备注行(scan: dict[str, Any]) -> list[str]:
    return []
