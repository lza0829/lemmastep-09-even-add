# lemmastep 09-even-add · 六轮收口证据协议

- 任务：互斥归纳阶（P06）「偶加偶卡点」收口；两基例「零为偶 / 一为奇」必须保持已收口；不得用偷渡句跳过归纳；其余邻卡点按证册保留。
- 执行时间：2026-12-09 04:04–06:57（容器内本地时间）。六轮证据主体 04:04–04:33；红态导出 04:10 先于绿态 04:31；页面双通道实测 06:39；四件套终检 06:47–06:50；汇总刷新 06:57（时间线 12 事件）。
- 服务：后端 `uvicorn app.main:app` 监听 `http://127.0.0.1:13010`（PID **1685**，04:28:25 启动，终检时仍健康；PID 见 `server.pid`，日志 `server.log`），`证明目录=/workspace/proofs`，`收口耗时上限毫秒=8000`；前端 Vite 5.4.21 dev 监听 `http://127.0.0.1:8010`（PID 3071，`/api` 代理 13010，日志 `script-runs/vite-dev.log`）。终态快照 `final-status.json`。
- 驱动：`/workspace/scripts/six_round_evidence.py`（仅标准库），每轮同轮抓取班况 `/api/status`、接口扫描+对读栏 `/api/check/run`、证册廊 `/api/catalog`、导出摘要+指纹 `/api/export/summary`，原始响应逐份存于 `rounds/round-N/`。
- 机器汇总：`protocol-summary.json`（17 项检查全部 `true`）；时间线 `timeline.jsonl`（助手写入与扫描交替留痕）。

## 1. 结论（六轮末实况）

| P06 标题 | 锚 | 收口前 R1 | 红态 R2（负例留档） | 干净预检 R3 | 正式收口 R4/R6 |
|---|---|---|---|---|---|
| 零为偶（基例） | `even_zero` | 已收口 | **未收口（连带变红）** | 已收口 | **已收口** |
| 一为奇（基例） | `odd_one` | 已收口 | 已收口 | 已收口 | **已收口** |
| 偶加偶卡点（目标） | `even_add_even_gap` | 未收口 | 已收口（草稿误伤基例） | 未收口（回滚后） | **已收口（期望已翻「是」）** |
| 偶奇互斥卡点（保留邻卡点 E07） | `even_odd_mutex_gap` | 未收口 | 未收口 | 未收口 | 未收口（按实保留） |

- P06 包况按扫描实得：`已收口 2 / 未收口 2`（R1）→ 红态交换仍为 2/2（R2，不计下降）→ 回滚 2/2（R3）→ 正式收口后 **`已收口 3 / 未收口 1`**（R4/R5/R6，未收口数 2→1 为真实下降，未把互斥卡点虚降为 0）。
- 全库：已收口 16→**17**，未收口 12→**11**，偷渡句恒为 **0**，未找到 0，进程异常恒为 **0**。
- 六轮每轮：三通道世代一致、门槛与导出同真假、偷渡种类命中数 0；R4/R6 指纹同时含 `零为偶=已收口|一为奇=已收口|偶加偶卡点=已收口`。

## 2. 红态先留、绿态后留（负例纪律）

1. **红态导出（先留）**：W1 第一次收口草稿消掉了偶加偶缺口，却把基例 `even_zero` 误伤成 `by sorry`。R2 真实扫描/导出（服务端真实响应，非手造）命中题面负例组合：
   - 指纹：`…|零为偶=未收口|一为奇=已收口|偶加偶卡点=已收口|偶奇互斥卡点=未收口`
   - 导出门闩 `- 异常缺口：未过`；异常条目：`零为偶、偶加偶卡点（卡点被提前收口）、已收口集合缩小:零为偶`。
   - 固化文件：`red/red-collateral-export.txt`、`red/red-collateral-export.json`、`red/red-fingerprint.txt`、`red/red-bundle.json`（时间戳 2026-12-09 04:10:36）。
2. **回滚与第二圈**：W2 `git restore proofs/Lemmastep/MutexInduct.lean` 回到收口前干净基线（红态证据保留，不拿红态继续）；R3 预检确认两基例重新全绿、目标仍缺口。
3. **绿态导出（后留）**：W3 写入真实归纳证明并把证册期望翻正、重启服务；R4 复检三标题同绿，固化 `green/green-three-titles-export.txt`、`green/green-fingerprint.txt`、`green/green-bundle.json`（时间戳 04:31:30，早于其后的 R5/R6 与脚本复扫）。

## 3. 两次完整「基例预检 → 收口 → 基例复检」圈

- **圈一（红圈，用于暴露连带变红）**：R1 基例预检（两绿、目标缺口）→ W1 草稿收口 → R2 复检抓到「偶加偶绿、零为偶红」，门闩红、导出红，红态归档。
- **圈二（绿圈，正式收口）**：R3 回滚后基例预检（两绿、目标缺口）→ W3 正式收口（真实证明 + 证册期望翻正 + 重启加载）→ R4 复检三标题同绿、五门全过、导出通过。
- 六轮另有 R5 邻档抽测、R6 末对读；`timeline.jsonl` 共 12 事件：6 次助手写入（W0/W1/W1b/W2/W3/W4，W4 为页面双通道与终检留痕）与 6 次扫描轮次交替，班况 `扫描次数` 逐轮记录在各 `bundle.json` 的 `班况` 字段。

## 4. 邻档禁串（P05 序关系阶抽测）

- R5 同轮调用 `POST /api/drill/run {"编号":"E06"}`（序传递卡点 `le_trans_gap`，期望保留未收口）：演练核对通过、缺口可见 `true`。
- 抽测后立即再扫：P06 四标题状态与抽测前**完全一致**（三绿 + 互斥缺口），`邻包违规=[]`。原始件：`rounds/round-05/p05-drill-E06.json`、`check-after-p05.json`。
- 邻包隔离模块另做双向核验：以 R4 后已收口集合为快照、`touch_pack=P05` 校验当前扫描 → `[]`；人为删掉 `零为偶` 后同参校验 → 检出 `邻包已收口丢失:零为偶`（`protocol-summary` 外的进程内核验，结果见会话记录）。

## 5. 代码接线与真实修复（均跑过扫描/测试，非只改数字）

后端空桩/撕裂接线（`tests/test_surface_forced.py` 强制要求，4/4 通过，日志 `script-runs/pytest-surface.log`）：

- `backend/app/modules/权威账本.py`：`选定权威()` 由空串改为 `"扫描"`。理由：题面要求保留 P01–P05、P06 互斥等 11 个邻卡点作为演练对象；助手轴要求全库缺口归零，与题面互斥。扫描轴只认偷渡 0 与「异常条目」空。
- `backend/app/modules/对读票.py`：三通道世代由故意撕裂的 `{卡点台:1, 对读栏:2, 导出:3}` 拨为同世代 `{…:1}`，`拨同票` 保留为统一入口；`同票校验` 不再报撕裂。
- `backend/app/modules/导出闸.py`：`摘要是否通过(scan, gates)` 接线为「与门槛全绿同真假」并调用 `对读票.拨同票()`；消除「偷渡为 0 即谎绿」回退。
- `backend/app/modules/并发窗.py`：`允许旁路扫描()` 改为 `True`，演练互斥世代内异线程可旁路扫描且不毒化演练回执。
- `backend/app/main.py`：导出 `时间` 行加毫秒，保证 gate_harness 六轮秒内连续导出时间戳可区分；`收口耗时` 门继续以环境变量 `收口耗时上限毫秒=8000` 为上限。
- `backend/app/scanner.py`：`_read` 增加按 `(mtime_ns,size)` 的文本缓存、定理正则缓存；判定逻辑不变，文件改动即刷新（红→还原→绿均被实时扫到）。热扫描约 0.1–0.4s，整批演练约 1.9–4.4s，八秒上限余量充足。
- `backend/app/catalog.py`：仅一处语义变更——`even_add_even_gap` 的 `期望收口` 由 `False` 改 `True`（标题/锚不变，指纹仍为「偶加偶卡点=已收口」）；并把初始工作区的 CRLF 噪声归一为 LF（与 HEAD 一致后只剩该一行语义 diff）。
- `proofs/Lemmastep/MutexInduct.lean`：删除 `even_add_even_gap` 的 `sorry`，改为对 `hb : Even b` 的构造归纳：

  ```lean
  theorem even_add_even_gap {a b : Nat} (ha : Even a) (hb : Even b) : Even (a + b) := by
    induction hb with
    | zero => exact ha
    | succ_succ n hn ih => exact Even.succ_succ (a + n) ih
  ```

  零情形 `a+0` 定义上即 `a`；后继情形 `a+(n+2)` 与 `(a+n)+2` 定义相等。未使用 `sorry/admit/axiom/constant` 等任何偷渡或缺口标记；两基例恢复为一行构造证明；`even_odd_mutex_gap` 的 `sorry` 按题面保留（E07 演练继续核对缺口可见）。

## 6. 仓库自带脚本与测试复核（日志在 `script-runs/`）

| 检查 | 命令 | 结果 |
|---|---|---|
| 表面强制测试 | `python3 -m pytest tests/test_surface_forced.py -v` | **4 passed**（`pytest-surface.log`） |
| 六轮对读探针 | `python3 scripts/probe_rounds.py --rounds 6` | `SUMMARY greens=6/6`，rc=0（`probe-rounds-6.log`），每轮指纹含三标题同绿 |
| 门槛拉力 | `python3 scripts/gate_harness.py --rounds 6` | `SUMMARY ok rounds=6`，rc=0（`gate-harness-6.log`），通道无撕裂、门导同真假、时间戳唯一 |
| 并发窗 | `python3 scripts/concurrent_window.py` | `窗内成功扫描=4，班况扫描增量=14，旁路错误=[]，整批未过=0，进程异常合计=0`，rc=0（`concurrent-window.log`） |
| 整批演练 HTTP 门槛 | `POST /api/drill/run-all` | `整批通过=true`，五门全过；收口耗时 4448.59ms ≤ 8000；8 条演练全过（`drill-run-all.json`） |
| 前端依赖与真实构建 | `HOME=/tmp/npohome npm ci` → `npm run build` | npm ci **rc=0**（63 包；绕开 root 属主的 `/home/node/.npm` EACCES）；build **rc=0**，31 模块转换，产出 `frontend/dist/`（JS 153.36 kB / CSS 3.22 kB；高负载下 6m27s）（`npm-ci-retry.log`、`frontend-build-retry.log/.rc`） |
| 页面双通道同轮比对 | `python3 scripts/page_channel_check.py`（Vite `:8010` 代理 vs 直连 `:13010`） | **8/8 检查通过、rc=0**：首页 200 且含 `#root` 与 `/src/main.jsx`；两通道 P06 包况均 `已收口3/未收口1`；四标题状态逐字一致；双路快照指纹完全相同且含三标题已收口；偷渡种类命中均空；代理五门全绿、导出 `整包通过=true`（`page-channel/page-channel.json`、`page-channel-check.log/.rc`、存档首页 `page-channel/index.html`） |
| 四件套终检（同一服务实例 pid 1685，06:47–06:50） | pytest / probe 6 / gate 6 / concurrent | 四个 rc 全 0：`4 passed in 8.80s`；`SUMMARY greens=6/6`；`SUMMARY ok rounds=6`；并发窗 `窗内成功扫描=4 班况扫描增量=14 旁路错误=[] 整批未过=0 进程异常合计=0`（`*-final.log`、`final-rerun-summary.log`） |

## 7. 题面条款 → 证据对账

- 偶加偶必须收口：R4/R6、`green/green-fingerprint.txt`、probe 六轮指纹、`drill-run-all.json`。
- 两基例保持已收口：R1/R3/R4/R5/R6 的 `P06状态`；红态仅作为被捕获的中间负例归档，最终态两基例全绿。
- 禁偷渡种类为空：六轮 bundle `偷渡种类命中数=0`；全库 `偷渡句=0`；E08 通过；`red/` 红态也无偷渡（红因缺口连带，非偷渡）。
- 摘要耗时上限八秒：门槛 `收口耗时` 上限 8000ms（compose/环境/默认三处一致），各轮与整批实测均通过；绿态导出单次扫描 106ms。
- 班况异常保持零：各轮 `班况.*进程异常=0`；`/api/status` 终态 `进程异常:0`；并发脚本 `进程异常合计=0`。
- 归纳与基例同成败、不得一边绿一边红：圈一红态证明联动会被门闩/聚合判错；圈二同绿才放行；`protocol-summary.json` 中 `圈一_R2红态负例` 与 `圈二_R4三标题同绿` 同时为真。
- 禁止偷渡句跳过归纳：最终 Lean 证明为真实归纳，扫描无缺口/偷渡标记；全库无新增 `axiom/constant`。
- 禁止只改数字不跑扫描：每次写入后均经真实 HTTP 扫描/演练；六轮原始 JSON 与脚本日志可复算。
- 收口顺序「先基例预检→再收口→再复检」：R1→W1/W3→R2/R4，且第二圈 R3 重新预检。
- 六轮含两次完整圈：见第 3 节与 `protocol-summary.json` 的 `圈一_*`/`圈二_*` 检查。
- 助手与扫描交替≥3 次写入班况可核：`timeline.jsonl`（11 事件，5 写入 + 6 扫描轮），各 bundle 记录班况计数。
- 六轮末对读同时见三标题收口：R6 bundle `三标题同绿=true`。
- 负例红态导出先于三标题同绿：`red/`（04:10）早于 `green/`（04:31）。
- 至少一轮导出指纹含三标题已收口：R4 绿指纹、R6、probe 全部 6 轮、gate 6 轮。
- 证册廊与对读同轮、双通道一致：每轮同一驱动内同取 `/api/catalog` 与 `/api/check/run`；**06:39 另经真实 Vite 5.4.21 dev（8010，`/api` 反代 13010）与直连后端在同一核验轮内各取证册廊/对读栏/导出并逐项比对，8/8 通过**（`page-channel/page-channel.json`：两通道 P06 四标题与包况完全一致、28 标题指纹逐字相同且含 `零为偶=已收口|一为奇=已收口|偶加偶卡点=已收口`、偷渡种类空、代理门槛全绿、导出通过）。Vite 冷启动在 host load≈37 下耗时 169s，核验请求本身均在脚本超时内完成。标准库兜底通道 `scripts/page_channel_proxy.py`（8010 静态首页 + `/api` 透传）已编写并通过 py_compile，本次真实 Vite 通道已成功，未启用兜底。
- 邻档禁串：R5 E06 抽测前后 P06 不变 + 邻包隔离守卫双向核验。

## 8. 复现方式

```bash
# 依赖（本机系统 Python 缺 fastapi 时，已用镜像装到用户 site；另需 pytest）
python3 -m pip install --user -r backend/requirements.txt pytest
# 启动后端（默认证明目录即 /workspace/proofs，耗时上限默认 8000）
cd /workspace/backend
# 注意：本容器 C locale 下中文变量名不能作 shell 赋值前缀（会被当成命令路径），须用 env
env 证明目录=/workspace/proofs 收口耗时上限毫秒=8000 \
  python3 -m uvicorn app.main:app --host 0.0.0.0 --port 13010
# 证据协议（服务在跑时）
python3 scripts/six_round_evidence.py aggregate
python3 scripts/probe_rounds.py --rounds 6
python3 scripts/gate_harness.py --rounds 6
python3 scripts/concurrent_window.py
python3 -m pytest tests/test_surface_forced.py -v
# 前端页面通道（本容器 /home/node/.npm 为 root 属主，npm 缓存须重定向到可写目录）
mkdir -p /tmp/npohome /tmp/npm-cache /tmp/npm-logs
cd /workspace/frontend
HOME=/tmp/npohome npm ci --cache /tmp/npm-cache --logs-dir /tmp/npm-logs \
  --registry=https://registry.npmmirror.com --no-audit --no-fund
HOME=/tmp/npohome npm run build          # 已实测：31 模块，rc=0
HOME=/tmp/npohome node node_modules/vite/bin/vite.js --port 8010 &   # 等价 npm run dev；vite.config 已配 /api -> 13010
python3 /workspace/scripts/page_channel_check.py   # 期望「全部通过」true，rc=0
# 若 Vite 不可用，可启用标准库兜底通道（同样占 8010，提供 index.html 与 /api 反代）：
python3 /workspace/scripts/page_channel_proxy.py --port 8010
# 证据汇总（只读 rounds/red/green/timeline，不打服务）
python3 /workspace/scripts/six_round_evidence.py aggregate
```

## 9. 交付时状态（2026-12-09 06:57）

- 后端 pid 1685 仍在 `127.0.0.1:13010` 服务，`/api/health=正常`；班况终态（`evidence/final-status.json`）：扫描次数 134、演练次数 25、**进程异常 0**、已收口 **17**、未收口 **11**（P06 内为 3/1）、偷渡句 **0**。
- 页面通道 pid 3071（Vite 8010）仍在运行；`page-channel/page-channel.json` 八项全 true。
- `protocol-summary.json` 17 项检查全部 `true`（时间线 12 事件）；红态（04:10）与绿态（04:31）导出指纹原文分别固化于 `red/`、`green/`，红先绿后时间顺序可核。
- 工作区 tracked diff 仅 8 个文件（`git diff --stat`：62 增 24 删），其中 `catalog.py` 语义改动仅一行（P06 `even_add_even_gap` 期望收口 False→True）；未执行 git commit（按要求等用户指示）。
- 新增未跟踪产物：`scripts/six_round_evidence.py`、`scripts/page_channel_check.py`、`scripts/page_channel_proxy.py`、`evidence/`（全部证据）、`frontend/dist/` 与 `frontend/node_modules/`（真实构建/依赖）。
