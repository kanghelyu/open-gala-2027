# 评分表字段说明（私有工作底稿 → 公开评分表）

> 模板见 [scorecard-template.csv](scorecard-template.csv)（可导入表格软件）。**这是工作底稿格式**；对外发布的是 3/1 由主办方汇总、脱敏的公开评分表。流程与分档定义见 [docs/REVIEW.md](../docs/REVIEW.md)。

## 私有底稿（每位评委一份；不公开身份对应关系）

每位评委使用独立文件 `review/private/scorecard-J1.csv` 等（`review/private/` 不入库）；不得查看其他评委分数。仲裁人使用 `A1`。

| 列 | 说明 |
| --- | --- |
| `work_code` | 匿名作品码，如 `W001`；不含作者/PR 信息 |
| `judge_code` | `J1`/`J2`/`J3`/`J4`（候补）/`A1`（第四仲裁）；真实身份由协调人保密至 3/1 公开 |
| `role` | `judge` 或 `arbitrator` |
| `round` | `initial`（三位初评）或 `arbitration`（第四仲裁） |
| `conflict_declared` | `true` 表示已申报利益冲突；`false` 表示无已知冲突 |
| `recused` | 若为 `true`，不应对该作品打分；该行分数应留空，并由协调人另指定合格评委或记录无法完成 |
| `content_creativity_30` | 内容创意维度分，0–30 整数 |
| `finish_av_25` | 完成度与视听，0–25 整数 |
| `humor_resonance_20` | 幽默、共鸣与年味，0–20 整数 |
| `open_original_15` | 开放与原创，0–15 整数 |
| `compliance_10` | 合规与可播，0–10 整数（只评作品呈现与可播性，强制资格问题走复核标记） |
| `total_100` | 自动应为五个维度之和（0–100 整数），不得自行加总不一致 |
| `needs_fourth_arbitrator` | 初评人若观察到应触发仲裁的情况可标 `true` 并说明；最终是否触发由协调人按公式复核 |
| `mandatory_flag_raised` | 发现强制取消资格线索（缺权利、非公开、违法/仇恨/隐私、恶意、母版不可用等）时标 `true`，同时立即报告；**不得用它替代评分或自行决定失格** |
| `mandatory_flag_status` | 通常留 `none`；若由权利/合规复核填写，取 `cleared` / `confirmed_disqualifying` / `unresolved` |
| `evidence_strengths` | 具体证据：时间码/镜头/台词/结构/声音/笑点/年味元素；≥1 条，不写空泛赞美或人身评价 |
| `evidence_concerns` | 具体扣分依据与改进建议；与分档对应；无则写“无明显问题” |
| `submitted_at` | 提交时间（UTC ISO-8601，如 `2027-02-14T10:30:00Z`） |

**填写规则**

- 五个维度必须独立按 [docs/REVIEW.md](../docs/REVIEW.md) 的 0–满分分档给分；先写证据再定分；自评/他评一致。
- 只评匿名副本内容；不要搜索或推断作者身份；发现身份线索立即报告，不据此加减分。
- 遵守强制取消资格清单：发现问题记录并上报，由权利/合规复核在仲裁前书面结论；不自行把违规作品用低分“淘汰”。
- 不把 AI 生成/辅助本身当加减分理由；看披露的真实性、授权与成片质量。
- 不讨论/协调分数；提交后由协调人锁定。

## 汇总与仲裁（由协调人执行，可用表格/脚本；仓库目前未附自动算分脚本）

设三位初评总分排序为 `a ≤ b ≤ c`：

- **未触发仲裁**：`max−min = c−a < 20`，且无未解决强制标记 → 最终分 = `(a+b+c)/3`。
- **触发仲裁**：`c−a ≥ 20`，或存在未解决的强制资格/权利标记 → 第四仲裁独立评总分 `d`；排序 `p ≤ q ≤ r ≤ s`，**去掉一个最高和一个最低**，最终分 = `(q+r)/2`。
- 若仲裁后强制标记仍未解决：不得入选/候补，状态 `unresolved_mandatory_flag`；若确认强制取消：不参与排名；若清除：按仲裁后最终分参与排名。
- 最终分可保留 2 位小数（仅在比较/公开时四舍五入；原始记录保留足够精度；不用浮点误差决定名次）。
- 同分依次比较：内容创意 → 完成度与视听 → 开放与原创 → 更早的合格 PR `created_at` → 公开记录的抽签（时间、地点/方式、种子/工具、见证人、结果）。
- 第 4 名仲裁人不得是已评该作品的 J1–J3，且须遵守同一回避规则；若无法找到合格仲裁人，公开说明并延期/调整，不私下降低标准。
- 最终入选最多 40 件；未入选但已评审合格者进入 fallback 候选池（按名次），供母版失败/退出时递补；候补（waitlist）只在 1/11 18:00 前且独立评分开始前递补，二者不同。

## 公开评分表字段（2027-03-01 发布）

建议一行一件作品：`work_code`、`title`、`author_credit`（公布时）、`declared_duration`、`excerpt_permission`、`excerpt_length_seconds`、`judge_scores`（三位初评各维度分/总分，或汇总）、`arbitration_triggered`（bool）、`arbitration_reason`（`spread_ge_20` / `mandatory_flag` / 无）、`arbitrator_total`（若触发，公开维度分与总分）、`final_score`、`rank`（作品名次）、`status`（`selected`/`fallback`/`not_selected`/`withdrawn`/`disqualified`/`unresolved`）、`disqualifier_category`（如适用，不披露不必要的隐私）、`public_evidence_summary`（脱敏、证据性、避免人身攻击）、`notes`。
另附：评委公开代号与简介、回避/替代记录、抽签记录（若有）、更正记录。不公开评委私人联系方式、投稿者私有邮箱、举报人信息、未同意的个人信息。

## 归档清单

冻结产物、评分底稿、匿名副本与哈希、映射表（封存）、仲裁记录、回避记录、抽签记录、公开评分表历史版本、节目单与 EDL、QC 日志、公告与更正。至少保存至 2028-04-01。
