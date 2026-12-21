# GitHub 平台边界与设计后果 · GITHUB-LIMITS

> 版本 1.0｜复核日期：2026-12-20（Asia/Shanghai）
> 说明：平台限额/政策会变化，**以访问日的 GitHub 官方页面为准**；本文只记录与 2027 AI 村晚直接相关的边界与我们的应对。不是法律意见。

## 0. 一句话结论

**GitHub 是表单、规则、队列和静态页的“公共账本”，不是视频托管、CDN、云盘或定时任务保证器。** 投稿视频放作者自己的外部公开链接；最终母版进组织者受控归档；定时任务只是 best-effort 的透明记录工具，不能作为“到点必然执行”的承诺。项目自己的 81.0 秒邀请函仅作为一个约 8.6 MB 的 Release 附件方便下载，并在 Pages 说明页内嵌播放，不作为长期视频档案或 CDN。

## 1. 仓库与文件大小

官方文档：
- [About large files on GitHub](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)
- [About Git Large File Storage](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-git-large-file-storage)
- [GitHub Terms of Service](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service)

| 边界（官方文档口径） | 对本活动的设计后果 |
| --- | --- |
| GitHub 建议仓库保持较小、健康目标 **< 1 GB**；这不是硬性天花板，但超大会影响克隆/网页/维护，且平台可对滥用采取措施。 | 仓库只存文本：YAML、规则、脚本、JSON 队列、站点静态资源。**任何视频/音频母版/大图/压缩包一律不进 Git**；`review/anonymized/` 与母版工作目录写入 `.gitignore`。 |
| 单文件 **> 50 MiB** 推送会收到警告；**> 100 MiB** 会被直接阻止推送。 | 报名表上限 64 KiB（校验器强制）；评审产物用 JSON/CSV；站点图片用 SVG/小图。任何“临时传个视频再删”的提交都会进入历史并可能阻止推送，必须从开始就禁止。 |
| GitHub 网页上传单文件上限约 **25 MiB**（不同入口/功能可能变化）。 | 表单编辑完全够用；不要引导用户“把视频拖进 GitHub 网页 / Issue / PR 评论”。 |
| Git LFS 有每文件大小上限（约 2 GB）与**存储/带宽配额**（免费额度有限，超出需购买；具体以账单页/文档为准）；LFS 不是无限视频存储，克隆/下载也占带宽。 | **不用 LFS 存视频**；不启用 LFS；不把 LFS 当“反正能传”的后门。`.gitattributes` 不配置视频 LFS 跟踪。 |
| GitHub 不接受把仓库当通用文件托管/CDN；服务条款禁止侵权、恶意、滥用等行为，平台可删内容/停用。 | 报名表的视频外链须公开、合法、无恶意；组织者不代为托管未授权内容；发现强制违规可下架/取消资格并保留记录。最终母版另存于组织者控制的基础设施，遵守当时适用法律与平台条款。 |

**报警线**：仓库体积 > 500 MB 或单文件 > 20 MB 时，发布负责人应在 24 小时内排查 `git status`/历史；不得继续叠加。视频只允许出现在外部链接字段里。

## 2. Releases、Issues、PR 附件与评论

官方文档：[About releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)

| 边界 | 设计后果 |
| --- | --- |
| Release 单个附件资产上限约 **2 GiB**；每个 release 最多 **1,000 个附件**；Release 是软件发布页，**不是 CDN/流媒体服务**；下载会计入平台带宽，附件可被删除/替换，不能当长期档案。 | 不把 Release 当作参赛视频托管或正式成片的大包分发渠道：投稿视频仍放作者自己的外部公开链接，正式节目母版进组织者归档。`v1.3.2` 只放一份约 8.57 MB 的**邀请函**成片方便下载与核对（并在 Release 页写明 SHA-256）；另可在正式发布时用 Release 存档文本包，但**同时**保留仓库文本。如果以后要放正式 4 小时节目母版，应评估更合适的平台与备份，不以 Release 替代。 |
| PR 评论、Issue 附件的大小/数量/格式限制随账号类型、权限、计划与界面变化；GitHub 可限制或移除大附件；附件不是稳定、可索引、可审计的档案。 | 表单只提交 YAML 文本；不通过 Issue/PR 评论上传视频/音频/大截图。问题咨询用文字/小截图；权利材料通过组织者指定的私有渠道，不贴公开 Issue 隐私。 |
| PR 可改文件数/单文件 diff 展示有限；大型 diff 可能截断；文件页/API 内容读取有限制。 | 每份投稿 PR **只允许一个新增/修改的 `submissions/<login>.yml`**，≤64 KiB；不夹带图片/字体/网页/脚本。需要多文件的作品主页请外链托管。 |
| PR 的 `created_at` 是 GitHub 服务器不可变时间；`updated_at` 可变；强制 push/重开等不改变 `created_at`（但关闭/草稿状态在冻结时决定资格）。 | 截止判定只认 API `created_at ≤ 2027-01-09T15:59:59Z`，从不使用本地时间、提交时间、运行时间、`updated_at`。冻结脚本使用 REST 分页拉取，不依赖单页最多 100 的默认返回。 |

## 3. Actions 与定时任务（scheduled workflow）边界

官方文档：
- [Events that trigger workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)
- [Secure use reference](https://docs.github.com/en/actions/reference/security/secure-use)
- [GitHub Terms of Service](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service)

| 边界 | 设计后果 |
| --- | --- |
| `schedule` 事件**只是 best effort**：高峰/维护/平台紧张时可能延迟，甚至被丢弃；不保证准点执行；cron 使用 UTC。 | 截止边界永远是 PR 的 `created_at`，**不是** workflow 运行时间。即使任务 1/10 00:00 未跑、01:00 才跑，仍只接受 `created_at ≤ 截止` 的 PR。workflow 同时提供 `workflow_dispatch` 手动补跑；发布负责人在 1/10 00:00 后人工检查/触发。 |
| 公开仓库 60 天无活动后，scheduled workflows 可能被自动禁用（文档口径；以 Events 文档/仓库实际为准）。 | 12/20 报名开放至 1/10 冻结间隔仅约 3 周；1/9 16:00 UTC = 1/10 00:00 CST 的冻结在 60 天窗口内。但需保持仓库活跃（持续维护/提交/手动 dispatch），并在 1/10 由人确认运行结果，不假设计划一定执行。冻结后不再依赖每日写入。 |
| 定时任务在默认分支最新提交上运行；fork 的定时任务不会触发上游仓库；工作流文件必须在默认分支。 | `scheduled-review.yml` 合并到 `main` 后才生效；不能只放在功能分支。若 1/10 前未合并/未启用，手动运行同样要求已在 `main` 上。 |
| Fork PR 的 `pull_request` 工作流：`GITHUB_TOKEN` **只读**、不能访问 secrets；来自 fork 的代码不受信任。`pull_request_target` 运行在 base 上下文、可拿到写 token/secrets；若再检出/执行 PR 代码，会使恶意 PR 获得特权。 | `validate-pr.yml` 只用 `pull_request`（不用 `pull_request_target`）；**显式 checkout base SHA** 并只运行 base 分支里的脚本；将 PR 编号从事件元数据传给脚本，由脚本通过只读 API 拉取 PR 文件与 YAML。不执行 PR 里的任何 Python/YAML/脚本/链接；`yaml.safe_load` + 自定义 loader 禁止任意对象构造。 |
| 具有写权限的冻结工作流只应由受信任的 default-branch 代码运行；它需要 `contents: write`、`pull-requests: read`；Fork PR 的只读权限不应传给需要 token 的脚本。 | `scheduled-review.yml` 仅 `schedule` + `workflow_dispatch` 触发，运行 `main` 上的 `scripts/freeze_intake.py`；不检出/不执行任何 PR 分支代码。`GITHUB_TOKEN` 默认权限收窄为 workflow 文件中的最小集合；环境不使用额外 PAT。 |
| Actions 运行分钟/存储/并发有限额；公开仓库 standard runners 通常有免费额度，但滥用/超限会失败；日志/产物有保留期（默认 90 天，可配置）。 | 工作流只做轻量校验/冻结/审计，不跑视频转码/大矩阵；长任务不放在 Actions。`review/` 文本结果入 Git；日志/artifact 不当永久档案。 |
| GitHub API：未认证约 60 请求/小时；认证后约 5,000 请求/小时（以文档/头为准）；分页、次速率、条件请求需处理；API 失败不能默认放行。 | 冻结脚本用 token；`Link` 头分页、失败重试/限速等待由脚本处理；API 拉取失败时绝不生成“残缺冻结”；运行失败可手动重跑（若 manifest 未写）。PR 文件只拉候选 PR；120 个有效名额内规模小，API 压力可控。 |
| `workflow_dispatch` 在冻结前只能 dry-run；1/10 00:00 之前不能写冻结文件。 | `freeze_intake.py` 使用真实当前 UTC 时间校验：早于 1/10 00:00 直接退出不写；只有 `--dry-run`/显式 `--now` 可在测试/预演。首次成功写入 manifest 后**不可覆盖**；审计脚本只读。 |
| GitHub Pages 有独立限额（见 §4）。 | Pages 仅发布静态信息页，不承载视频/直播；页面数据以仓库 `review/queue.json` 为准，但 fetch 失败不影响规则阅读。 |

**安全边界再强调**：
- PR 表单是数据，不是代码。不 `eval`、不 `exec`、不 `subprocess` 运行用户输入、不按用户提供的 URL 下载并执行文件。`video_url` 只做静态形状校验（https、非内网、无 userinfo），**不证明**公开可访问/无恶意；运行期人工/平台抽检，强制问题交权利/合规复核。
- 冻结脚本拉取 YAML 用可信的 GitHub 原始内容端点构造 URL，**不跟随** PR 内容里的 URL；不把 PR 作者给的 `download_url` 当抓取源。若 fork 仓库已删除/不可读 → 无法取得表单 → 记无效原因，不猜内容。
- 不打印 token；工作流日志不输出 secrets；不在 Issue/PR 中要求用户提供密码/验证码/身份证。

## 4. GitHub Pages 限额与站点设计

官方文档：[GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)

| 边界（官方口径，软限制/会变） | 设计后果 |
| --- | --- |
| 已发布站点大小建议 ≤ 1 GB；月带宽软限制约 100 GB；每小时构建软限制约 10 次；部署/构建有超时；不适用于主要商业/SaaS 用途。 | 站点是纯静态、自包含 HTML/CSS/JS + inline SVG，**无视频、无外部字体 CDN、无重型库、无统计 SDK**；全部资源合计控制在几百 KB 级。视频观看/直播走外部平台/组织者播放页，不占 Pages 带宽。 |
| GitHub Pages 可能因用量/条款/配置/仓库可见性等原因暂时不可用；不提供可用性 SLA。 | 不把 Pages 当唯一真相/唯一入口：规则以仓库文本为准；放映页/节目单/入口至少有一份离线/异地备份；README 与站点互相链接；页面加载 `review/queue.json` 失败时展示静态说明与仓库链接（“以仓库文件为准”）。 |
| Pages 需要 `pages: write` 与 `id-token: write` 权限、`configure-pages`/`upload-pages-artifact`/`deploy-pages`；部署来源需设为 GitHub Actions（仓库设置，首次由人配置）；fork PR 不应触发部署。 | `pages.yml` 仅 `push` 到 `main` 的 `site/**`/`.github/workflows/pages.yml` 与 `workflow_dispatch` 触发；不监听 PR；权限限定；并发组避免重叠。**已上线**：2026-12-20 通过 REST `POST repos/kanghelyu/open-gala-2027/pages` 设置 `build_type=workflow`；2026-12-21 v1.3.2 的站内链接更新提交 `ab01374` 触发 Pages run **50746417844** 完成且成功，随后实测线上首页 HTTP 200、引用资源均 200；同日补传 4:3 封面并放大「AI 村晚」品牌字后，提交 `a5a6b41` 再触发 Pages run **50751049566** 完成且成功，线上首页含封面下载入口且封面资源 200。此前 v1.3.1 的 Pages run 50742829775、v1.3.0 的 Pages run 50717926227、v1.2.0 的 pages run 50656273385、50656778488 均为历史记录。 |
| 自定义域名/HTTPS 证书需要额外配置，非必需。 | 实际情况：账号已配置自定义域名 `kanghelyu.org`，新建 project Pages 返回 `html_url=https://kanghelyu.org/open-gala-2027/`、证书 approved；我们没有手写 CNAME 或改 DNS，路径由 GitHub Pages 托管。canonical、OG 图、README 与文档链接使用实际地址 `https://kanghelyu.org/open-gala-2027/`；`https://kanghelyu.github.io/open-gala-2027/` 会重定向到该地址（仍可工作）。 |

**Pages 地址现状（2026-12-20 23:37 +08 上线后实测）**：`https://kanghelyu.org/open-gala-2027/` 返回 HTTP 200，`https://kanghelyu.github.io/open-gala-2027/` 跟随重定向后同样 200；站点 CSS/JS/海报与 `main` 上的 `review/queue.json` raw 地址均返回 200。`https://github.com/kanghelyu/open-gala-2027` 为公开仓库，Issues 开启；Discussions、Wiki 关闭。

## 5. 设计后果清单（代码/流程如何落地）

| 风险/边界 | 已落实的设计 | 仍需人工/未来 |
| --- | --- | --- |
| 视频太大不能进 GitHub | YAML 只有 `video_url`/可选 `download_url`，无二进制字段；模板/规则/README 反复说明；`.gitignore` 排除媒体/匿名副本/虚拟环境 | 外链平台可用性、地区/登录限制需人工抽检；GitHub 无法替作者托管视频 |
| 表单恶意/畸形 | strict schema、64 KiB 上限、UTF-8、`safe_load` + 重复键拒绝、未知字段拒绝、仅静态 URL 检查、无网络/无代码执行；错误不反射原始敏感值 | 需持续跑单元测试；REST 拉取需在 live 首次验证 |
| Fork PR 提权 | 校验 workflow 用 `pull_request` + 显式 base checkout；冻结 workflow 只跑 `main` 上的可信代码；`pull_request_target` 一律不用 | 合并前由 root 按 GitHub 安全清单复审 workflow YAML 与仓库 Actions 设置 |
| 定时任务漏跑/延迟 | 截止只认 `created_at`；工作流可 `workflow_dispatch`；冻结逻辑幂等且不覆盖；1/10 后人工检查；冻结后 `audit_frozen.py` 只读核对 | v1.3.2 上线后已在 head `ab01374` 上手动 `workflow_dispatch` 预检，run **50746607909** 完成且成功，全部 steps 成功，截止前 no-op、未产生冻结提交；此前 v1.3.1 的预检 run 50742906889（head `b598213`）、v1.3.0 的预检 run 50718072067（head `61aad30`）、v1.2.0 的预检 run 50656409760（head `a5b7911`）为历史记录。**真实截止线冻结要到 2027-01-10 00:00 后由 schedule 触发或人工补跑**；DSH 会话定时任务 active，2027-01-10 00:05 +08 触发，只作辅助值守，不把提醒当项目自动化依赖 |
| 60 天无活动自动禁用 | 报名期仅约 3 周；活动期持续更新；1/10 后不再依赖每日写库 | 仓库需保持活跃；首次上线/合并后人工确认 schedule 存在 |
| Release/附件当 CDN | 明确不作为投稿视频的托管/CDN；本项目自己约 8.57 MB 的邀请函作为单个 Release 资产，投稿视频仍只留作者外链与组织者归档 | 邀请函 v1.3.2 发布后实测下载；归档基础设施尚未选型/未搭建；需预算/权限/备份；不放在本仓库 |
| 仓库膨胀 | 纯文本资产、每文件限额、`review/anonymized/` 忽略、`work/` 忽略；发布负责人定期 `git count-objects -vH` 检查 | 若误提交大文件需 BFG/重写历史，需谨慎并公告；当前无大文件 |
| API 失败/限流 | 冻结脚本只读候选、失败即退出不写；`audit_frozen.py` 只读；测试用 fake client 离线跑 | 真实 API 认证、分页与 120+ 候补规模需 live 验证；限流时手动重试/收紧范围 |
| Pages 不可用/站点静态过时 | 静态内容自包含；动态队列 fetch 失败有降级文案；关键规则在仓库 Markdown；站点内嵌说明片用 Release 链接，不把 Pages 当视频 CDN | 已于 2026-12-20 上线并验证实际地址；仍属无 SLA 的免费托管，放映需要异地/离线备份；时刻表与站点更新由发布负责人校对 |

## 6. 官方参考清单（访问日期 2026-12-20）

1. GitHub Docs, *About large files on GitHub* — https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github
2. GitHub Docs, *About Git Large File Storage* — https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-git-large-file-storage
3. GitHub Docs, *About releases* — https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases
4. GitHub Docs, *Events that trigger workflows* — https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows
5. GitHub Docs, *Secure use reference* — https://docs.github.com/en/actions/reference/security/secure-use
6. GitHub Docs, *GitHub Pages limits* — https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits
7. GitHub, *Terms of Service* — https://docs.github.com/en/site-policy/github-terms/github-terms-of-service

> 以上为官方文档入口；本文件中的具体数值/软限制会随 GitHub 更新而变化，发布负责人在 2027-01 冻结前和 2027-03 发布前各复核一次，若变化则在 `review/STATUS.md`/Changelog 记录。
