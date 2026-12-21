# 四小时排播与播出 QC 手册 · BROADCAST

> 版本 1.0｜目标：2027-02-05 20:00（Asia/Shanghai）线上放映，**目标时长 4:00:00 = 14,400 s = 432,000 帧 @ 30 fps**。
> 配套：[RULES.md](RULES.md) · [REVIEW.md](REVIEW.md) · [PLAN.md](PLAN.md) · 排播校验器 [`scripts/audit_duration.py`](../scripts/audit_duration.py)
> **诚实边界**：本文件区分“仓库里已实现的离线校验”（`audit_duration.py`、`build_edl`）与“必须由播出 QC 人工/ffmpeg 完成的母版制作与验收”。仓库没有一键成片、自动转码或自动响度检测服务；脚本通过 ≠ 成片可播。

## 1. 硬数字先写在墙上

| 项目 | 数值 |
| --- | ---: |
| 目标总时长 | 14,400 s = 4:00:00 |
| 帧率 | 30 fps CFR（恒定帧率，逐行） |
| 总帧数 | **432,000 帧**（帧号 0…431,999；最后帧的起点 14,399.967 s） |
| 每小时段 | 3,600 s = 108,000 帧；四个整点幕：`00:00–01:00`、`01:00–02:00`、`02:00–03:00`、`03:00–04:00` |
| 最终入选作品 | 1–40 件，全部来自已冻结的合格评审队列 |
| 每件作品 | 30–900 s（完整作品）；授权节选 30–900 s 且不得超过声明时长 |
| 入选节目总时长 | **≥ 10,800 s（180 分钟，占 75%）** 且 ≥ 12 件 |
| 组织者原创补位 | **≤ 3,600 s（60 分钟，占 25%）**；开场、收尾、串场/转场、幕后、片尾字幕、原创补位，全部明确标记 |
| 4 小时总账 | 节目 + 授权节选 + 组织者补位 = 14,400 s = 432,000 帧；四幕各 3,600 s = 108,000 帧 |

**不静默修剪**：完整作品必须按声明时长整段使用。只有表单 `excerpt_permission: true` 且 `excerpt_length_seconds` 已明确授权的，才可按**恰好授权的长度**使用节选；不得再剪短、不得自行挑长度、不得无授权“为了卡点剪 2 秒”。不满足就按 §5 用候补/顺延，或走 Go/No-Go 调整格式/日期并公告。2/5 之后不能再“悄悄改短一版”。

## 2. 投稿视频、评审副本与最终母版是三件事

| 阶段 | 是什么 | 放哪 / 规格 | 谁负责 |
| --- | --- | --- | --- |
| 投稿视频（`video_url`） | 公开可看的节目本体，用于资格/印象审阅与观众预览 | 外部公开 https 链接（如视频平台、archive.org、自建站）；**不提交二进制到 GitHub**；建议 1080p30 H.264/AAC MP4；必须无需登录、无地区/年龄墙、非私密/付费、非过期链接 | 作者 |
| 评审副本（`review/anonymized/`） | 匿名化的评审用视频+非身份字段；不等同母版 | 组织者受控归档；同一内容不重剪；剥离容器元数据；保留原始 SHA-256 对照；不进公开 Git | 发布负责人 / 数据管理员 |
| 最终母版（`W-XXXX__master.mp4`） | 入选者交付给组织者归档的高质量文件，用于最终播出/备份 | 组织者指定上传渠道（私有云盘/对象存储/机构盘；**不通过 GitHub PR/Release/附件传视频**）；详见 §3–§4 | 入选作者 + 播出 QC |

> 评审阶段可以接受平台压缩版/竖屏等（只要完整可看可听、无登录墙）；**入选后必须交可用的母版**。若平台版与母版内容/时长不一致，以经作者确认、与评审版内容一致的母版为准；若实质内容变了，按“换稿”重新核验，不得静默替换。

## 3. 入选、母版交付与替换（1/23 → 1/30）

1. **1/23**：发布负责人按 [REVIEW.md](REVIEW.md) 完成最终分、仲裁、强制资格与并列决胜，按最终名次生成候选顺序；先跑 §5 的“排播预演”（依据队列中已冻结的 `declared_duration_seconds` 与节选授权）。**最终入选 = 预演中能排进 4 小时账本、通过资格核验的最多 40 件作品**；其余按名次列为候补/落选。通知只发给最终入选者，附母版交付说明与编号。
2. **1/26 23:59（Asia/Shanghai）**：入选者将母版上传到组织者指定渠道，并回报：文件名、`SHA-256`、实际帧数/时长、是否含字幕/水印、音频是否原位混音、任何与评审版的差异说明。组织者不公开个人邮箱/上传凭据；链接仅限受控人员。
3. **1/26–1/28**：播出 QC 按 §4 和 §6 验收。若不合格：一次性列出可修复问题；作者可在 **1/29 23:59** 前补交一版；仍不可用 → 视为 `master_unavailable`。
4. **1/30**：最终 Go/No-Go（§7）。不能用的母版，其名额按最终名次从候补中递补；递补者须在 **1/31 12:00** 前交可用母版（QC 加急）。若无可递补/时间不足 → 不填充虚假内容；按 §7 公告缩短版/改期。
5. **1/31–2/1**：锁版（节目单 JSON、EDL、母版校验和、最终文件 SHA-256 全部写入发布记录；只允许更正公告）。**2/3** 发布正式节目单与评分表。2/5 放映前如有不可抗力，按 RULES §11 更正/变更公告处理。

**为什么不能直接用平台链接当母版**：平台转码/会员/地区/下架/压缩/水印/广告都可能影响播出与存档；且看不见真实帧数与响度。最终以组织者归档的母版为准，平台链接只作公开预览/备份说明（不保证）。

**权威与留存**：母版、各段 mezzanine、EDL、校验和、完整播放单与 QC 记录由组织者归档保存至放映后至少 12 个月（至 2028-02-05）；最终成片在 MITNC-1.0 下发布（见 [CONTENT-LICENSE.md](../CONTENT-LICENSE.md)）。

## 4. 技术规格与验收基线（母版）

### 4.1 视频（容器与画面）

| 项目 | 验收基线 | 说明 |
| --- | --- | --- |
| 容器 | MP4（`-movflags +faststart`） | 也接受 MOV/ProRes 等作为**交接源**，但须转成归档母版；最终排播以约定的 MP4 mezzanine 为准 |
| 分辨率/画幅 | 1920×1080，16:9，SAR 1:1，逐行 | 竖屏等非 16:9 投稿允许在评审通过；入选母版须按约定交付 1080p 成片或可被组织者技术适配的源，适配规则须书面确认（不改变节目内容/时长） |
| 帧率 | 30/1 fps，CFR 恒定帧率 | 不以“29.97/可变帧率差不多”替代；提交源若不是 30fps，须在交付前转 30fps CFR 并核对帧数 |
| 视频编码 | H.264 High Profile，`yuv420p`，8-bit，4:2:0 | 归档 mezzanine 建议 CRF 15–18 或 8–16 Mbps；最终分发版可更低，但不得再改变内容/时长 |
| 色彩 | BT.709：primaries/transfer/matrix `bt709`，limited/tv range | 需正确写入元数据并肉眼核对不偏色 |
| 画面内容 | 与评审通过版本一致；不新增未授权素材/水印/广告；无 DRM | 如字幕/台标遮挡或需修正，须记录并由作者确认；不得静默换稿 |
| 帧数 | 各段 = `round(秒×30)`（half-up），全片恰好 432,000 帧 | 以**解码帧计数**为准，不以容器时长为唯一证据 |

### 4.2 音频

| 项目 | 验收基线 |
| --- | --- |
| 声道 | 立体声 2 声道，48 kHz；单声道源须按约定转立体声（不得只留左声道） |
| 编码 | AAC-LC，192–320 kbps（归档 mezzanine 建议 256–320 kbps） |
| 响度 | 最终目标 **−16 LUFS integrated**（按 EBU R128 / ITU-R BS.1770 测量；验收容差 ±0.5 LU，超出则先技术校正） |
| 真峰值 | **≤ −1.0 dBTP**（True Peak） |
| 语言/清晰度 | 人声对白可懂、音乐不压词；对外语/方言/听障观众建议有中文字幕/CC（投稿可自带；最终母版是否硬字幕以作者交付为准） |
| 同步 | 音画 0 偏移；逐段与最终成片在开头/中段/结尾三点目视+听觉核对；最后一段音频不得早于画面结束 |
| 无爆音/削波/明显底噪/啸叫 | 全程 QC；局部问题记录时间码并修复或退修 |
| 无未授权音乐/声音素材 | 与 `third_party_assets` 和权利声明一致；AI 声音克隆须有本人/监护人同意；动漫梗配音/角色声线须披露并确保有权使用 |

> 组织者可对母版做**非创作性技术校正**：响度归一/限幅（不改变节奏与内容）、转码/重封装、按授权长度截取节选、按排播要求加统一片头片尾/字幕技术标记（若加，须标明为组织者添加）。任何影响内容、剪辑、配乐、表演的修改须作者书面同意；否则不做，改用候补/下架。**“技术校正”不能成为未经授权重剪的借口。**

### 4.3 节选（excerpt）规则

- 只有 `excerpt_permission: true` 且 `excerpt_length_seconds` 有效（30–声明时长）才可节选。
- 最终使用的节选**时长 = `excerpt_length_seconds`**，从母版内取连续片段；`source_in_seconds`、`source_out_seconds` 为整数秒，`source_out - source_in = excerpt_length_seconds`，且 `0 ≤ source_in < source_out ≤ declared_duration_seconds`。
- 选哪一段由组织者/作者按排播决定，但须在节目单/EDL 写明源区间，并在发布前让作者确认；不得取与授权意图不符的片段（如授权 60s 却取另一段）。若源片长与声明不一致导致无法按声明区间截取，先由 QC/作者核实，不得硬切。
- 完整作品优先；节选只作替代，不是默认。节选同样计入“入选节目”与 `submitted_seconds`，但不是“完整作品”。
- 不授权节选 ≠ 可以少扣片尾/片头“扮成全片”；完整作品必须完整使用。

## 5. 节目单 Schema 与四小时排播算法

### 5.1 已实现的账本校验器（`scripts/audit_duration.py`）

`audit_playbill(playbill)` 对**已排好的 JSON 账本**做纯离线算术与政策校验，`build_edl(playbill)` 生成带时间线帧区间的 EDL CSV。它**不**读媒体文件、不测响度、不验证编码器实际输出了 432,000 帧。CI `tests/` 对通过/失败样例有覆盖。

**顶层必填**：`schema_version` (整数 1)、`playbill_id`（1–200 字符）、`screening_start`（必须是 `2027-02-05T20:00:00+08:00` 所表达的 2027-02-05 12:00:00 UTC；若正式改期，须先公告、同步更新脚本常量与测试并升版本，不可只改 JSON 绕过）、`fps` (30)、`target_seconds` (14400)、`target_frames` (432000)、`works`、`segments`。

**`works[*]` 字段**（只允许这些键；按 `rank = 1..N` 升序、连续，N 为 12–40）：
- `work_code`（`^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$`，唯一，不透露作者身份）
- `rank`（1..N 连续；即入播最终名次）
- `title`（1–200 字符；必须与对应段 `title` 完全一致）
- `declared_duration_seconds`（整数，30–900）
- `excerpt_permission`（布尔）、`excerpt_length_seconds`（true 时整数 30..declared；false 时必须 `null`）
- 可选：`source_pr`（PR 编号或 URL，用于追溯）、`notes`

**`segments[*]` 字段**（只允许这些键；按播放顺序排列，`hour_block` 不倒退；每段 `duration_seconds > 0`、`duration_frames` 为正整数且等于 `round(duration_seconds×30)`（half-up））：
- `id`（`^[A-Za-z0-9][A-Za-z0-9_-]{0,31}$`，唯一）
- `kind`: `full` | `excerpt` | `filler`
- `title`、`duration_seconds`、`duration_frames`、`hour_block`（1–4）
- `work_code`（full/excerpt 必填；filler 必须不填）
- `organizer_produced`（filler 必须 `true`；full/excerpt 不得为 `true`）
- `category`（仅 filler：`opening` 原创开场 / `closing` 原创收尾 / `bridge` 串场·原创补位 / `bts` 幕后·原创补位 / `credits` 片尾字幕·原创补位）
- `source_in_seconds` / `source_out_seconds`：`full` 省略或 `0`/`declared`；`excerpt` 必填且为整数（`in ≥ 0`、`out ≤ declared`、`out > in`、跨度=该段时长）；`filler` 必须省略
- 可选：`notes`

**校验器强制的政策**：恰好 14,400 s / 432,000 帧；四幕各恰好 3,600 s / 108,000 帧且非空；作品数 12–40；每个 `works` 恰好出现一次，按 rank 升序（full/excerpt 均按名次；filler 可穿插）；完整作品时长=声明时长；节选必须已授权且时长=授权长度；filler 必须 `organizer_produced: true` + 合法 category；入选节目（full+excerpt）总时长 ≥10,800 s；filler 总时长 ≤3,600 s；视频总时长/帧数和分幕和全部精确相等。**不通过审计的节目单不得进入制作/发布**；先修账本（换候补、调 filler 结构、必要时按 §7 改期/缩版），绝不改数字硬过。

### 5.2 四幕“满幕优先、整片优先”排播算法

四幕各 3,600 s；**一个节目不跨幕**（在某一幕内完整开始并结束；幕间用原创串场/转场衔接）。这样每幕边界固定，现场切换、广告/垫片、归档都清晰；不允许为了凑整把某作品剪成两半。filler 用于补齐每幕余量。

**输入**：按最终名次排好的候选序列（先最终入选候选，再候补/顺延，全部来自冻结且合格的评审对象；已按 [REVIEW.md](REVIEW.md) §9 决胜）。每个候选有：完整时长 `F`（秒，30–900），是否有授权节选 `E`（秒，30..F；且已确认可取得对应连续源片段）。另有四幕容量各 3,600 s、filler 上限 3,600 s、节目数上限 40、最低 12 件/10,800 s。

**确定性过程（由发布负责人 + 排播 QC 在电子表格/人工脚本执行；`audit_duration.py` 负责事后审计；仓库当前没有自动排播器）**：

```
acts = [ {capacity: 3600, works: []}, ×4 ]
candidates = ranked list (final order, includes fallbacks)
i = 0; act = 1; work_count = 0; W = 0
while act <= 4:
    remaining = 3600 - sum(F of works already placed in this act)
    if i >= len(candidates):
        break  # 本幕及后续用 filler 收尾；若 W 不足见下方 Go/No-Go
    c = candidates[i]
    if c.F <= remaining and work_count < 40:
        place full(c) in act; remaining -= c.F; i++; work_count++; W += c.F
    elif act < 4:
        # 当前幕放不下完整作品：不剪；结束本幕（余量由 filler 补齐），下一幕从头放整片
        act++; continue
    else:  # 第 4 幕放不下完整作品
        if c.excerpt_permission and c.E <= remaining and work_count < 40:
            place authorized excerpt(c) in act (exactly c.E 秒, 记录源区间); remaining -= c.E; i++; work_count++; W += c.E
        else:
            mark c fallback_unplaced; i++   # 不放、不剪；继续看下一位是否能放进余量
    # 本幕余量 >0 且下一位放不下 / 候选耗尽时：
    #   - 若 act < 4 → act++ （用 filler 收尾本幕；下一幕整片优先）
    #   - 若 act == 4 → 用 filler 收尾本幕，结束
```

更直白的执行规则：

1. **整片优先**：当前幕余量能放完整作品 → 放完整作品。完整作品放不下且后面还有幕 → **不剪、不用节选替代**，用原创串场补满当前幕余量，下一幕从头放完整作品。（这最符合“完整作品优先”，也避免把高名次作品无谓节选。）
2. **只有第 4 幕（最后一幕）余量放不下完整作品时**：若该作品有明确节选授权且授权节选长度 ≤ 当前余量 → 用**恰好授权长度**的节选替代；否则把该作品移入候补/不排播，继续尝试下一位能放进余量的完整作品（或按 3 节选）。被跳过的作品绝不能事后“再剪一点塞进去”。
3. 所有放入的节目按最终名次升序出现；被跳过的作品不出现；filler 可穿插。若第 4 幕最后余量不足 30 s 且没有可放的节目，用一小段原创收尾/片尾字幕补齐（filler 没有 30 s 下限，但建议 ≥5 s 的完整画面/字幕，避免闪帧；QC 按实际画面验收）。
4. 四幕结束后计算：`W = Σ full + Σ excerpt`；`F_total = 14,400 − W`；`work_count`。每幕 `filler = 3,600 − Σ(本幕节目)`。
5. **可行性闸门**：必须 `12 ≤ work_count ≤ 40`、`W ≥ 10,800`、`F_total ≤ 3,600`、四幕余量均 ≥0。若不满足（例如候选总量不足、或 40 件都太短）→ **不增加 filler 硬凑**；进入 §7 Go/No-Go（缩短版/改期）。若因候选被跳过导致后续还有合格候补，可在保持名次顺序的前提下，按算法继续尝试候补；仍不满足则触发闸门。若最终入选名单需要在候补中补足，只补**排名紧随其后且通过资格核验**的候选；最终总数仍 ≤40。
6. `filler` 的编排：每幕余量拆成有标题的原创片段，优先 `opening`（开场）、`closing`（收尾）、`bridge`（幕间串场/转场/原创补位）、`bts`（幕后）、`credits`（片尾字幕）；全为组织者自制/拥有权利或已获授权的素材，**不是**从他人节目里切来的“花絮”。片段长度合计=余量，每段整数秒。示例：第 1 幕放不下第 5 件（余 300 s）→ 用 300 s 原创幕间串场/预告补满，第 2 幕从第 5 件整片开始。所有 filler 在节目单中标明 `organizer_produced: true`，公开节目单用“串场·原创补位”等中文标签，不伪装为投稿节目。
7. **节选的源区间**：排播时从作者授权的意图/可接受范围中确定连续整数秒区间（建议 1/29 前由作者确认）；写入 `source_in_seconds/source_out_seconds`；长度必须等于授权长度。不能从完整母版自动挑“最好笑的一段”而不告知作者；如作者只授权“任意 60 秒”也要在播放单公开具体区间。
8. **候补/递补**：被算法跳过、未进最终前 40 或未中选但分数靠前的合格作品，按最终名次列候补；仅用于：入选者弃权、强制取消资格、母版不可用、或排播否决后补位。候补同样须通过权利核验并在需要时交母版（时间按 §3）。任何人不得用候补替换已入选作品来“优化节目效果”；换人必须有规则依据并写入更正/说明。
9. **红队自检**：发布前用独立脚本复算 `W`、`F_total`、每幕和、作品数、`excerpt` 授权，并人工检查“没有节目跨幕/没有被剪/每件只出现一次/名次单调”。`audit_duration.py` 通过是必要非充分条件。

**算例（假想时长，仅演示算法，非预测/非真实节目）**：18 件候选，r1–r12 各 900 s；r13–r16 各 700 s；r17 600 s；r18 300 s（`excerpt_permission: true, excerpt_length_seconds: 180`），无其他候补。

| 幕 | 放入 | 节目合计 | filler |
| --- | --- | ---: | ---: |
| 1 | r1–r4，各 900 s（4×900=3,600） | 3,600 s | 0 |
| 2 | r5–r8，各 900 s | 3,600 s | 0 |
| 3 | r9–r12，各 900 s | 3,600 s | 0 |
| 4 | r13–r16 各 700 s；r17 600 s；余 200 s；r18 完整 300 s 放不下 → 用授权节选 180 s；余 20 s | 4×700+600+180=3,580 s | 20 s（原创收尾/片尾字幕） |
| 合计 | 18 件（17 完整 + 1 节选） | 14,380 s（431,400 帧） | 20 s（600 帧） |

总账 14,400 s = 432,000 帧；`W=14,380 ≥ 10,800`；`filler=20 ≤ 3,600`；四幕各 3,600 s。r18 的完整版未使用、未剪短；若 r18 无节选授权，则 r18 移入候补/不排播，第 4 幕余 200 s 用原创收尾补满，`work_count=17`、`W=14,200`、`filler=200`，仍过闸门。**注意**：filler 的真实数量与位置由实际节目时长决定；上例只是算术演示，不代表真实节目单会有如此整齐的时长。

### 5.3 节目单 JSON 骨架（字段说明用，占位不可直接过审计）

```json
{
  "schema_version": 1,
  "playbill_id": "open-gala-2027-playbill-v1.0",
  "screening_start": "2027-02-05T20:00:00+08:00",
  "fps": 30,
  "target_seconds": 14400,
  "target_frames": 432000,
  "works": [
    {"work_code": "W-XXXX", "rank": 1, "title": "作品标题", "declared_duration_seconds": 360, "excerpt_permission": false, "excerpt_length_seconds": null, "source_pr": 17, "notes": ""}
  ],
  "segments": [
    {"id": "open-01", "kind": "filler", "title": "开场：灶火", "duration_seconds": 45, "duration_frames": 1350, "hour_block": 1, "organizer_produced": true, "category": "opening", "notes": "原创开场"},
    {"id": "w-0001", "kind": "full", "title": "作品标题", "duration_seconds": 360, "duration_frames": 10800, "hour_block": 1, "work_code": "W-XXXX", "notes": ""}
  ]
}
```

完整可过审计的结构样例见 [`tests/test_rules.py`](../tests/test_rules.py) 的 `valid_playbill()` 与相关测试（在 CI 中运行）；2/3 的正式节目单由发布负责人从排播表导出并跑 `audit_duration.py --edl` 生成 EDL。

## 6. 母版制作、ffmpeg/ffprobe 与最终 QC

以下命令是**操作模板**，不是仓库已实现的自动脚本。执行前先 `mkdir -p work` 等并替换变量；所有路径都在组织者本地/受控机器，不上传未公开母版到公开仓库。以 Linux/macOS 的 bash 为例（Windows 可在 Git Bash/WSL 或 ffmpeg 同等参数执行）。

### 6.1 先验证收到的母版（不改文件）

```bash
# 视频流：真实解码帧数、帧率、色彩、时长
ffprobe -v error -count_frames -select_streams v:0 \
  -show_entries stream=codec_name,profile,width,height,pix_fmt,r_frame_rate,avg_frame_rate,nb_read_frames,duration,color_space,color_transfer,color_primaries,field_order:format=format_name,duration,size \
  -of json "W-XXXX__master.mp4"

# 音频流
ffprobe -v error -select_streams a:0 \
  -show_entries stream=codec_name,sample_rate,channels,channel_layout,bit_rate,duration \
  -of json "W-XXXX__master.mp4"

# 两遍 loudnorm 的第一遍：只测量，不改动
ffmpeg -hide_banner -nostats -i "W-XXXX__master.mp4" -vn \
  -af "loudnorm=I=-16:TP=-1.0:LRA=11:print_format=json" -f null -
# 记下输出 JSON 里的 input_i / input_tp / input_lra / input_thresh / target_offset。

# 完整文件校验和
sha256sum "W-XXXX__master.mp4"
```

验收判定：`nb_read_frames` 必须等于该作品应有帧数（完整=母版实际总帧数且与声明时长一致；节选=授权长度×30）；`avg_frame_rate`/`r_frame_rate`=`30/1`；`pix_fmt=yuv420p`；`width=1920,height=1080`；色彩字段 `bt709`；`field_order=progressive`；音频 stereo/48000 Hz/AAC；响度 integrated = −16 ±0.5 LU、TP ≤ −1.0 dBTP（不达标先按 §4.2 技术校正）。若作者交付的帧数/时长跟声明不符 → 退回核实（不得默认“差不多”）。

### 6.2 把一段（完整/节选）做成精确帧数的 mezzanine

设该段帧数 `N`、时长 `D=N/30` 秒（本活动所有作品时长都是整数秒且 30fps，因此 N=秒×30；例如 360 s→10,800 帧，D=360.000000）。节选时 `IN`、`OUT` 为源片整数秒；完整时 `IN=0, OUT=源片全长`。

```bash
N=10800
D=$(python -c "print(f'{$N/30:.6f}')")
IN=0
OUT=360

# 1) 视频：重采样为 30fps CFR、1080p、BT.709 8-bit 4:2:0；用 -frames:v N 精确锁定帧数
ffmpeg -y -hide_banner -i source.mp4 -map 0:v:0 \
  -vf "fps=30,scale=1920:1080:flags=lanczos,setsar=1,format=yuv420p" \
  -frames:v "$N" -an \
  -c:v libx264 -preset slow -crf 16 -profile:v high -level 4.1 \
  -pix_fmt yuv420p -r 30 -fps_mode cfr \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  -movflags +faststart "work/seg_video.mp4"

# 2) 音频：按 IN/OUT 截取（完整时 IN=0, OUT=原长），两遍响度归一，裁/补到恰好 D，AAC 立体声 48k
#    先用与上面 loudnorm 相同参数测“截取后”的源音频，填入 measured_*；linear=true 尽量保留动态。
ffmpeg -y -hide_banner -i source.mp4 -map 0:a:0 -vn \
  -af "atrim=start=${IN}:end=${OUT},asetpts=PTS-STARTPTS,loudnorm=I=-16:TP=-1.0:LRA=11:measured_I=<input_i>:measured_TP=<input_tp>:measured_LRA=<input_lra>:measured_thresh=<input_thresh>:offset=<target_offset>:linear=true,aresample=48000:async=1:first_pts=0,apad=whole_dur=${D},atrim=0:${D}" \
  -c:a aac -b:a 256k -ar 48000 -ac 2 -t "$D" "work/seg_audio.m4a"

# 3) 封装（copy，不再编码）；-t D 保持与帧数一致
ffmpeg -y -hide_banner -i "work/seg_video.mp4" -i "work/seg_audio.m4a" \
  -map 0:v:0 -map 1:a:0 -c copy -t "$D" -movflags +faststart "work/seg.mp4"

# 4) 逐段核验：解码帧数= N，流时长≈D；音频未提前结束
ffprobe -v error -count_frames -select_streams v:0 \
  -show_entries stream=nb_read_frames,r_frame_rate,avg_frame_rate,duration \
  -of default=nw=1 "work/seg.mp4"
ffprobe -v error -select_streams a:0 -show_entries stream=duration,channels,sample_rate -of default=nw=1 "work/seg.mp4"
```

注意：`-frames:v "$N"` 是视频精确帧数的**硬边界**；若源片比 N 短，会得到少于 N 帧 → 说明源不匹配，必须停止并退回，不得用冻结帧/重复帧凑数（除非该段本来就是组织者原创 filler 且设计如此，并记录）。`loudnorm` 两遍要先用同样 `atrim` 的音频测一遍再填 `measured_*`；不要拿整首原片响度去套节选。单段测量/校正后，最终成片仍要整体复测（段间响度可能不一致；必要时按段微调后再整体核验）。

### 6.3 合成 4 小时与最终验证

把所有段（节目 + filler）按 EDL 顺序做成同规格 `seg_*.mp4`，再无损拼接：

```bash
# concat.txt 每行一个文件；相对路径或绝对路径（-safe 0 允许绝对路径）
# file 'work/000-open.mp4'
# file 'work/010-w-xxxx.mp4'
# ...
ffmpeg -y -hide_banner -f concat -safe 0 -i work/concat.txt -c copy -movflags +faststart "work/final_candidate.mp4"

# 最终视频流：必须恰好 432000 帧、30/1 fps、时长 14400.000
ffprobe -v error -count_frames -select_streams v:0 \
  -show_entries stream=nb_read_frames,r_frame_rate,avg_frame_rate,duration,width,height,pix_fmt,color_space,color_transfer,color_primaries \
  -of json "work/final_candidate.mp4"

# 最终音频流：stereo、48 kHz、时长 ≈14400；整体响度/真峰值再测
ffprobe -v error -select_streams a:0 -show_entries stream=codec_name,sample_rate,channels,channel_layout,duration -of json "work/final_candidate.mp4"
ffmpeg -hide_banner -nostats -i "work/final_candidate.mp4" -vn \
  -af "loudnorm=I=-16:TP=-1.0:LRA=11:print_format=json" -f null -
```

**双账核对**：`audit_duration.py` 审计 JSON 账本通过 ≠ 文件正确；必须同时满足：
- 账本：`sum(duration_frames)=432000`，四幕各 108000，`sum(duration_seconds)=14400`；
- 文件：`nb_read_frames=432000`（解码计数），视频时长 14400.000 s，无丢帧/重复帧/VFR；`avg_frame_rate=r_frame_rate=30/1`；
- 逐段：解码帧数 = 账本 `duration_frames`（可对每段 `seg_*.mp4` 再跑 `ffprobe -count_frames`）；拼接后的总帧数=各段之和（若不等，定位到段重建，不在最后一段“裁几帧了事”）；
- 音频：整片 integrated −16 ±0.5 LUFS、TP ≤−1 dBTP；各幕/节目切换处无爆音、无静音长断；音画同步检查（首/中/尾）；音频覆盖至最后画面（容器音频时长不应明显短于 14400 s；AAC 编码填充允许在毫秒级，不得出现可感知尾部静音/截断）；
- 观感/安全：全片通看一遍（至少两人/两遍）；标出黑帧、卡顿、爆音、字幕错位、片尾被截；检查所有 filler 标识与节目单一致；检查没有未授权的广告/二维码/水印/联系方式；核对总帧数时间码（`03:59:59:29` 为最后一帧起点）。

**发布副本**：通过全部 QC 后，计算 `sha256sum final_candidate.mp4`，写入发布记录；上传到放映平台/对象存储后**下载回读**校验哈希/播放测试（至少两个播放器/一条完整播放路径）。放映当晚使用已验证的本地主备份 + 至少一个异地备份；不要只依赖 GitHub Pages 或单一平台。**最终成片**置于 MITNC-1.0（含组织者原创开场/串场等），详见 [CONTENT-LICENSE.md](../CONTENT-LICENSE.md)。

### 6.4 最终 QC 清单（建议逐项签字/记录）

- [ ] 冻结队列 SHA-256 与发行节目单 `works` 一一对应；每件作品授权（完整/节选）已核对；无未授权剪辑。
- [ ] 节目单 JSON 通过 `python scripts/audit_duration.py <playbill.json>`；保存审计输出与 `--edl` CSV。
- [ ] 每段解码帧数=账本帧数；每段 1080p30/CFR/bt709/yuv420p；全片 432,000 帧、14,400.000 s。
- [ ] 音频：立体声 48k AAC；整片 integrated −16±0.5 LUFS、TP ≤−1 dBTP；各段无明显爆音；人声可懂；音画同步；末尾不提前断。
- [ ] 内容：完整作品未被剪/未被替换；节选恰为授权长度且有源区间记录+作者确认；filler 全部标注、原创/授权、≤3,600 s；入选节目≥10,800 s、12–40 件。
- [ ] 画面：无黑屏/花屏/明显压缩块；字幕可读；无未授权台标/广告/二维码/隐私；片头片尾/字卡/片尾字幕与节目单一致。
- [ ] 放映：两个播放器测试；主/备播放链路；开始时间 20:00 +08 倒计时/放送流程；4h 自动播放不中断；断流应急垫片（原创）与说明。
- [ ] 归档：母版、mezzanine、EDL、节目单、QC 记录、SHA-256、发布公告；权限最小化；个人数据按需删除。

## 7. Go / No-Go 与“如果凑不出真四小时”

**必须走闸门的情形**：按最终合格作品的实际可排时长计算后，`work_count < 12` 或 `W < 10,800 s`（即 filler 会超过 3,600 s / 25%），或没有候选能填到 10,800 s；或四幕无法在不跨幕、不无授权修剪的前提下组成 3,600 s×4；或母版/权利/人员问题导致 2/3 前无法完成可靠排播。

**处理顺序**（按 [RULES.md](RULES.md) §8）：
1. **先补合格候补**：按最终名次顺延；只补资格有效、母版可交、授权清楚的候选；仍受 40 件/时长/四幕约束。不得把低质/未评分/未核验作品凑数。
2. **仍不足**：正式改为更短的特别版（例如 3 小时 / 2.5 小时，按实际可用真实节目总长定），或把放映改期（如 2027-02-06 或另行公告日期），**或**明确延期发布节目单。任何方案必须：
   - 最迟 **2027-02-03** 在仓库 `README.md`、`review/STATUS.md` 与站点发布正式公告（如更早确定也可更早公告）；
   - 写明原因（可用合格节目/总时长不足等，不点名羞辱作者）、新时长/新日期/新节目单版本；更新 `docs/BROADCAST.md`、`audit_duration.py` 的常量与测试（若目标改变）；不得声称仍是 4 小时而用串场/循环片段凑；
   - 不静默删/剪已承诺作品；入选与候补的变更说明与更正记录公开。
3. **1/17 首次盘点**：若届时有效投递量 <40 件，或已初核的可用完整总时长 <9,000 s，发布负责人应启动加强招募/联络作者；这是比公共门槛更早的**内部预警线**。公共硬门槛仍是 [RULES §8](RULES.md)：可用节目 <12 件或节目素材 <180 分钟即启动缩短/调整预案；1/30 做最终排播核验，最迟 2/3 公告。
4. **绝不**：伪造“四小时”；用 AI 生成假观众/假节目填时长；未经授权剪他人作品；把未入选/未授权素材放入 filler；把 filler 超 3,600 s 说成“节目”。四小时目标在宣传与条款中始终诚实表述为“目标时长 4:00:00；若排播核验后不得不调整，以 2/3 正式节目单为准”。

**风险预写**：4h 不是靠决心凑的，靠 120 个有效 PR 里真实可用的作品与组织者有限补位。若最终真实节目时长只够 2.5h，就办 2.5h 的特别版并说清楚；这是诚实，不是失败。

## 8. 今晚就能做的放映应急（2/5）

- 设计（尚未实测；平台/模式未选定）：主播放 MP4 本地/对象存储；备播放：同文件第二镜像/本地磁盘；再备：各段及 filler 独立文件按 EDL 顺序播放（不用现场重排）。
- 断流：预置 2–3 条原创应急垫片（版权自有；不计入正式节目/不冒充节目），主持人/文字公告说明恢复步骤；不得趁机偷偷改节目单。
- 页面离线：放映页不依赖 GitHub Pages 在线渲染；节目单与观看链接提前导出 PDF/图片/备份页；GitHub 仓库与 Pages 只作公开信息源，不是唯一播放基础设施。
- 时间控制：导播台用绝对时钟（20:00:00 +08）与帧账本双核对；如整体延迟，不剪切作品，改由原创过渡/公告吸收并记录实际起止时间。

## 9. 本仓库已实现 vs 仍需人工/未来（不夸大）

| 能力 | 现在在哪 | 状态 |
| --- | --- | --- |
| 表单格式/长度/URL/权利字段/节选校验、文件名与作者一致性 | `scripts/validate_entry.py` + tests | ✅ 已实现并测试（静态校验；不验证链接真的可公开访问） |
| 队列准入分类（截止/草稿/关闭/合并/重复/无效）与冻结队列 | `scripts/classify_pr.py`, `scripts/freeze_intake.py` + tests | ✅ 离线测试通过；2026-12-21 已用真实 GitHub API 做 dry-run 与独立临时目录实写彩排（未推送）；Actions 内到期冻结的真实写回与 push 仍待 2027-01-10 验证 |
| 冻结审计（不改队列） | `scripts/audit_frozen.py` + tests | ✅ 已实现；只读 GitHub |
| 节目单账本/EDL 校验 | `scripts/audit_duration.py` + tests | ✅ 已实现（离线算术/政策；不检测媒体） |
| 自动排播器（读取队列+时长→生成 playbill/filler/节选） | — | ❌ 未实现；由发布负责人/排播 QC 在 §5.2 规则下人工/表格执行，再用 audit 脚本验收 |
| 自动下载/转码/响度/帧计数 QC | — | ❌ 未实现；§6 的 ffmpeg/ffprobe 由播出 QC 人工执行并记录 |
| 自动上传母版归档/放映平台 | — | ❌ 由组织者选型并人工操作（隐私/成本/可用性评估） |
| 自动评分/AI 评委 | — | ❌ 明确不存在；3 人类评委 + 候补/仲裁 + 权利复核 |
| 每日冻结定时任务/Pages 部署 | `.github/workflows/` | ⚠️ Pages 已多次上线验证；冻结任务已有 00:00 主尝试 + 00:05/00:15/00:30 备份与截止前预检；首次到期冻结的 live run 仍未执行（2027-01-10） |
| 4 小时成片 | — | 计划/流程；依赖实际入选作品、母版与 1/30 核验结果，不能预先保证 |

> 修改任何 `SCREENING_START_UTC` / `SCREENING_START_LOCAL` / `TARGET_*` 常量都须同步改节目单版本、`docs/BROADCAST.md`、`docs/RULES.md` 的对外日期/时长表述、测试与公告；“改期/缩短”是正式变更，不是脚本参数。
