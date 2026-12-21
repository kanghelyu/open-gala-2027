# 2027 AI 村晚

> **缺的不只是 AI，还有你。** 四小时，最多四十个节目，就差你这一道菜。

**当前状态：🟥 征稿中** ｜ 征稿开放：2026-12-20 ｜ 截止：**2027-01-09 23:59:59（Asia/Shanghai，含此秒）** ｜ 审核开始：2027-01-10 00:00 ｜ 队列状态：[review/STATUS.md](review/STATUS.md)

**一句话的承诺**：你提交一份原创视频（视频留在公开外链，仓库只收一张 YAML 报名表），人类评委认真看完，我们尽力把它放进一台 **2027-02-05 20:00（Asia/Shanghai）** 线上放映、“目标 4:00:00”的独立村晚。

> **先说清楚**：这是社区发起的独立线上活动，**不是总台春晚，与央视/总台没有合作或授权关系**；不出现、不使用央视台标、吉祥物或素材。2027-02-05 是除夕，我们的独立线上放映在 **同一天 20:00**——与总台春晚同一开播时刻，但不是同一台晚会。目标时长 4:00:00；若排播核验后不得不调整，**以 2/3 正式节目单为准**——不静默注水，也不假装凑满。

<p>
  <a href="https://github.com/kanghelyu/open-gala-2027/new/main/submissions"><strong>→ 去 GitHub 交报名表</strong></a>
  &nbsp;·&nbsp;
  <a href="docs/RULES.md">先读规则</a>
  &nbsp;·&nbsp;
  <a href="submissions/_template.yml">看报名表模板</a>
  &nbsp;·&nbsp;
  <a href="https://kanghelyu.org/open-gala-2027/">说明页（含 81 秒邀请函）</a>
</p>

> 说明页 [kanghelyu.org/open-gala-2027](https://kanghelyu.org/open-gala-2027/) 由 GitHub Pages 从本仓库 `site/` 部署。账号启用了自定义域名，旧地址 `kanghelyu.github.io/open-gala-2027/` 会自动跳转到此；站点和说明片均不需要登录，第三方视频托管若不可用，以本仓库文件为准。

## 先看邀请函：缺的不只是 AI，还有你。

[![观看 81 秒邀请函：缺的不只是 AI，还有你。](site/assets/film-poster.jpg)](https://github.com/kanghelyu/open-gala-2027/releases/download/v1.3.2/open-gala-2027-call.mp4)

**81.0 秒，曼波配音，正常语速，1920×1080 / 30fps，中文字幕已烧录。** [在线播放 / 下载 MP4（约 8.6 MB，8.17 MiB）](https://github.com/kanghelyu/open-gala-2027/releases/download/v1.3.2/open-gala-2027-call.mp4) · [下载 4:3 封面（1600×1200，419 KB）](https://github.com/kanghelyu/open-gala-2027/releases/download/v1.3.2/open-gala-2027-cover-4x3.jpg) · [Release v1.3.2 说明](https://github.com/kanghelyu/open-gala-2027/releases/tag/v1.3.2) · [在说明页直接看](https://kanghelyu.org/open-gala-2027/#film)

**B 站已发布（2026-12-21）**：[不会拍不会剪也能上春晚？AI村晚在线征稿！](https://www.bilibili.com/video/BV1hUUfzsEcW/) · 观看、转发、评论区提问都欢迎。B 站平台已给视频添加「含 AI 生成内容」声明；平台显示片长 82 秒（取整/转码），本地母版为 81.000 秒。

> **v1.3.2（2026-12-21）**：只重新混音，让配乐在说话时也听得见——旧混音复算时，语音窗口里的伴奏实际比人声低 20.71 dB；新混音把伴奏提高 9.22 dB，实测低 11.49 dB，句间低 9.01 dB。片长仍是 81.000 秒，19 句曼波配音、7 场画面、字幕、海报和规则都不变。配乐仍是项目发起人提供的《Spring Festival Gallop》（原 MP3 的 ID3 注释带 `made with Suno`；不是本项目原创，不按 MITNC 或 CC0 授权），取原曲 29.227–110.227 秒裁成 81.000 秒，不改调、不改速。v1.3.1 已撤回；v1.3.0 的片名统一为「2027 AI 村晚」、去二维码、许可统一 MITNC-1.0 等改动全部保留。

所以今年别光在评论区安排了。会写歌、会配音、会做动画，欢迎；自己拍的、演的、剪的，也欢迎。30 秒不嫌短，15 分钟不嫌长；把节目放上公开链接，来 GitHub 提个 PR。最多 **120 个有效 PR** 进入评审，最终 **40 个节目**一块儿凑一场 **4 小时（14,400 秒 = 432,000 帧）云春晚**。截止和评分这些硬规则片中只说人话版，完整条款在下面。本活动是独立线上村晚，与总台没有合作或授权关系。

制作选用本机已有的 Video Studio 渲染引擎与 **MamboTTS v2.0.0（GPT-SoVITS，MIT）默认曼波音色**，编码用 FFmpeg、排版用 Pillow；画面为原创设计，未使用任何央视素材。完整可行性、技术比较、限制与发布验证见 [docs/LAUNCH.md](docs/LAUNCH.md)。

## 这是什么

不是“专业人做给专业人看”的晚会。是一口大家一起支起来的灶：

- **AI 来整活，真人也欢迎**：不论你是用 AI 写歌、配音、做动画、做数字人，还是自己拍、自己演、自己剪，或者人和 AI 一起整活——只要是你自己的原创/新作，30–900 秒，都可以来。你出点子，AI 打下手；用了 AI 如实写，不因为用了 AI 本身加减分。
- **评审像人，不像榜**：3 名人类评委匿名、独立打分；分差太大或权利问题未解决，就请第 4 位仲裁；**没有公开投票，没有播放量加权，没有 AI 创意评分**。
- **账算在明处**：120 个有效 PR、最多 40 个节目、目标 4 小时 / 14,400 秒 / 432,000 帧；冻结快照、候选名单、评分表、逐段帧数都会留下可查的记录。
- **视频仍归你**：你保留著作权，只授权我们评审、归档、汇编、放映和推广；你的视频不用搬进 GitHub。

**直接开始** → [怎么交（3 分钟）](#怎么交3-分钟) · [视频放哪？](#视频放哪) · [提交前 6 问](#提交前-6-问) · [规则 RULES](docs/RULES.md)

## 快速链接

| 想了解 | 去哪 |
| --- | --- |
| 81 秒邀请函（19 句文字稿）、制作方案与上线记录 | [docs/LAUNCH.md](docs/LAUNCH.md) · [Release v1.3.2](https://github.com/kanghelyu/open-gala-2027/releases/tag/v1.3.2) |
| 完整规则、资格、撤回、更正 | [docs/RULES.md](docs/RULES.md) |
| 法律条款（v1.1，2026-12-21 生效） | [TERMS.md](TERMS.md) |
| 权利范围、许可说明 | [NOTICE.md](NOTICE.md) · [CONTENT-LICENSE.md](CONTENT-LICENSE.md) |
| 人类评委怎么评、仲裁、评分表 | [docs/REVIEW.md](docs/REVIEW.md) |
| 4 小时怎么排、母版与 QC | [docs/BROADCAST.md](docs/BROADCAST.md) |
| 可行性、风险、团队、Go/No-Go | [docs/PLAN.md](docs/PLAN.md) |
| 每一步谁做什么（执行清单） | [docs/CHECKLIST.md](docs/CHECKLIST.md) |
| 2026-12-21 上线后复核：哪些已验证、哪些还没准备好 | [docs/READINESS.md](docs/READINESS.md) |
| 数据、引语与官方文档出处 | [docs/SOURCES.md](docs/SOURCES.md) |
| GitHub 的限制与我们的取舍 | [docs/GITHUB-LIMITS.md](docs/GITHUB-LIMITS.md) |
| 报名表怎么写 | [submissions/README.md](submissions/README.md) · [submissions/_template.yml](submissions/_template.yml) |
| 队列与冻结产物 | [review/README.md](review/README.md) · [review/STATUS.md](review/STATUS.md) · [review/queue.json](review/queue.json) |
| 提问 / 纠错 / 权利投诉 | [新建 Issue](https://github.com/kanghelyu/open-gala-2027/issues/new/choose) |

## 硬数字

| | | | |
| --- | --- | --- | --- |
| **120** 个有效 PR | **40** 个节目上限 | **30–900** 秒 / 个节目 | **4:00:00** 目标时长 |
| 进入评审的硬上限；按合格 PR 的 `created_at` 最早优先，多余进公开候补 | 最终最多选 40 个；可少于 40；完整作品优先，不静默剪短 | 每个节目 30–900 秒；节选仅限作者明确授权的长度（至少 30 秒） | 14,400 秒 = **432,000 帧 @ 30fps**；目标时长，以 2/3 正式节目单为准 |

- **20 天**征稿：2026-12-20 至 2027-01-09 23:59:59 +08；**3 名**人类评委 + **1 名**仲裁（按需）；**100 分**评分制。
- **一个 GitHub 账号 = 一份报名表**；仅看 PR 的 GitHub 服务器 `created_at`，不看本机时间、不看工作流运行时间、不接受“我早就想交了”。
- 最终节目单在 **2027-02-03** 发布，公开评分表同日发布；放映 **2027-02-05 20:00**；归档窗口至 **2028-02-05**。

## 怎么交（3 分钟）

模板在 [submissions/_template.yml](submissions/_template.yml) —— 直接复制，不用从零写。更细的字段说明见 [submissions/README.md](submissions/README.md)。

1. **打开仓库**：到 [kanghelyu/open-gala-2027](https://github.com/kanghelyu/open-gala-2027)，登录你的 GitHub 账号（还没号就先注册，免费）。
2. **新建一个文件**：点 **Add file → Create new file**。如果 GitHub 提示要先 Fork，就点 **Fork**，在你自己的仓库里继续同一路径。文件名必须是 `submissions/<你的GitHub用户名>.yml`（例如 `submissions/alice.yml`，注意是 `.yml` 不是 `.yaml`）。**不要改其他任何文件，不要上传视频。**
3. **粘贴模板并改**：打开 [submissions/_template.yml](submissions/_template.yml)，复制全部内容，填上标题、时长、公开视频链接、原创/权利声明、AI 披露、第三方素材、节选授权等。用户名、文件名与 PR 作者三者要一致；想匿名显示可以只填 `author.display`。
4. **Propose new file → Create pull request**：GitHub 网页的 “new file” 流程本身就会通过 **Propose new file** 发起 PR；在 PR 标题/描述里写一句简介即可（模板会自动带出检查清单）。如果 PR 是 Draft，记得点 **Ready for review**。
5. **等自动校验变绿**：`validate-pr` 会检查格式、路径、作者、时长、许可、链接形状等。红了就按提示直接改**同一个 PR / 同一个文件**；截止前可以反复改，不用重开。保持 PR **Open + Ready for review**，直到冻结完成（见下）。

> **截止以 `created_at` 为准**：PR 必须在 **2027-01-09 23:59:59 +08（= 2027-01-09T15:59:59Z，含此秒）** 或之前由 GitHub 创建。晚一秒都不行，即使定时任务还没跑、即使内容完美。审核开始后首次成功的可信运行会冻结队列；**冻结可能晚于 1/10 00:00，请在那之前保持 PR 开放、非草稿、Fork 公开**。草稿、关闭、合并、重复、逾期、格式/作者不一致的投稿不会进入评审；更早的无效 PR 不占账号名额。详见 [RULES §4–§5](docs/RULES.md)。

### 报名表里有什么

| 字段 | 要求 |
| --- | --- |
| `version: 1` · `terms_version: "1.1"` | 版本锁定；`terms_version` 请加引号，避免 YAML 把它读成小数 `1.1` |
| `title` · `author.github` · `author.display` | 标题 1–80 字符；GitHub 用户名必须 = 文件名 = PR 作者（大小写不敏感）；显示名 1–40 字符，可用昵称 |
| `declared_duration_seconds` | 整数秒，**30–900**；须与你最终交付的完整作品一致 |
| `video_url` · `download_url` | `video_url` 必填，公开可访问的 **https** 链接；`download_url` 可选；不接受 http、localhost、内网地址、带账号密码的 URL |
| `language` · `license` | `zh` 或 `other`；`license` 必须是 `MITNC-1.0` |
| `original_work` · `rights_affirmed` · `no_unauthorized_third_party` · `privacy_affirmed` | 四个声明必须为 `true`。不是点个勾就没事：虚假声明会按规则取消资格 |
| `minors_appear` · `guardian_consent` | 未成年人出镜须如实填 `true` 并取得监护人同意；无未成年人则都为 `false` |
| `ai_assisted` | `used: false` 时 `tools`/`details` 留空字符串；用了 AI 就如实写工具与用途 |
| `third_party_assets` | `[{name, source, license}]` 列表，没有写 `[]`；用了不列按未如实披露处理 |
| `excerpt_permission` · `excerpt_length_seconds` | **默认 `false` + `null` = 不允许任何节选**；改为 `true` 时必须给整数 `30 ≤ 节选长度 ≤ 声明时长` |
| `content_notes` · `contact_email` | 可选。内容提示 ≤500 字；**不建议写邮箱**（PR 是公开的），用 GitHub 联系即可 |

## 视频放哪？

**视频不放进这个仓库。** GitHub 不是视频托管，也不是 CDN；我们只收文本报名表。

- 把成片发布到**任何可公开访问、无需登录/付费/订阅的 https 页面**（例如你自己的网站、B 站/YouTube/Vimeo 等公开视频页；具体可播性受平台条款与地区限制影响）。
- `video_url` 填公开观看页；`download_url` 可填直链/下载页（可选，建议有）。冻结后到下映后的归档期（建议保留到 **2028-02-05**）都要保持可访问。
- 最终入选者需要按通知**另行交付可用母版**（私有归档，不上传公开仓库）。推荐：**1920×1080、30fps CFR、H.264 视频 + AAC 音频的 MP4**，精确时长与声明一致；交付规格与 QC 见 [docs/BROADCAST.md](docs/BROADCAST.md)。
- 提交前自己用无痕窗口/退出登录试打开一次；确认不是“仅自己可见”、不是会员专享、不是地区锁。静态校验**不会**验证链接真实可播。B 站/YouTube 等外链失效、被删或改权限会导致资格复核失败或改用备选。

## 提交前 6 问

1. **是我的原创/新作吗？** 不搬运、不重传他人完整节目，不冒充他人作品；引用片段/音乐/字体/商标/声音/肖像均须有权并披露。AI 当主创、让 AI 打下手、真人实拍或混合制作都欢迎；用了 AI 就如实写进 `ai_assisted`，没隐形门槛。
2. **视频现在公开能看吗？** 用无痕窗口确认无需登录/付费；留一份母版，别把唯一副本交给会过期或删稿的平台。
3. **时长在 30–900 秒吗？** `declared_duration_seconds` 是整数秒，必须与完整作品一致；排练/花絮/片尾都算进时长。
4. **有未成年人、他人隐私或第三方素材吗？** 有未成年人须监护人同意并如实填；不拍未同意的个人信息、住址、证件、聊天记录；第三方素材逐项列出名称、来源、许可。
5. **三个名字对得上吗？** 文件名 `submissions/<login>.yml` = `author.github` = 开 PR 的 GitHub 账号；PR **只改这一个文件**；没有视频/压缩包/其他改动。
6. **PR 状态对吗？** Open、**Ready for review**（不是 Draft），截止 2027-01-09 23:59:59 +08 前创建。冻结完成前别关闭、别合并、别删除 Fork。想授权节选就设 `excerpt_permission: true` 并填精确长度；不授权完全不影响评分。

> 拿不准？先开一个 PR 用校验器问，或[开 Issue](https://github.com/kanghelyu/open-gala-2027/issues/new/choose) 问；**不要**在公开 Issue 里贴未公开的个人联系方式、他人隐私或未公开素材。

## 评审怎么评（100 分）

| 维度 | 分值 | 我们在意什么（简版） |
| --- | ---: | --- |
| 内容创意 | **30** | 有没有自己的东西：新鲜的角度、真实的生活、敢不敢不一样；不是“技术越贵越好” |
| 完成度与视听 | **25** | 作为一支可播短片/节目，讲清楚了吗？剪辑、声音、画面是否服务内容；在现有条件下完成得如何 |
| 幽默、共鸣与年味 | **20** | 有没有让人会心一笑、被戳中或想家的时刻；“年味”可以是团圆、乡愁、灶台、回家路上的任何真实感受，不等于央视式的宏大 |
| 开放与原创 | **15** | 是否公开、可复用、可追溯；对开放素材/工具/方法的诚实使用；原创与授权是否交代清楚（AI 不自动加分/扣分） |
| 合规与可播 | **10** | 权利、隐私、未成年人保护、平台可播性、母版可交付；这是底线，不是创意加分项 |

- 3 名人类评委**独立评分**；某作品三评委总分 `max − min ≥ 20`，或存在未解决的强制资格/权利标记 → **第 4 位仲裁评委**独立评分；最终分 = 去掉最高、最低后中间两个的均值；否则 = 三人总分算术平均。
- **并列时**：内容创意 → 完成度与视听 → 开放与原创 → 更早的合格 PR `created_at` → 记录的公开抽签。
- **强制取消资格**（不因分数高低而豁免）：缺权利、视频非公开、仇恨/骚扰/人肉/隐私、违法内容、垃圾/欺诈、入选后不交可用母版。
- **没有 AI 评委、没有自动创意分、没有公开拉票/刷播放量**。完整分档、回避、证据表与评分表字段见 [docs/REVIEW.md](docs/REVIEW.md)。
- 2027-02-03 公布正式结果与公开评分表；分数和评委证据摘要可查，申辩走公开 Issue 的事实复核。

## 4 小时怎么排？

目标 **14,400 秒 = 432,000 帧 @ 30 fps**。这不是把 40 条视频用播放列表拖够时长就算：

- 先按评审排序选最多 **40** 个节目；**完整作品优先**，按四幕（各 3,600 秒）逐件排入，节目不跨幕。
- 只有作者明确 `excerpt_permission: true` 且只用**恰好 `excerpt_length_seconds`** 的连续节选，才可能替代完整作品；默认 `false` 意味着**不许剪**。
- 放不下的完整作品不剪、不加速、不换配乐、不去水印；按 fallback/候补顺位继续找能放下的候选，并在节目单里说明。
- 编导原创的片头、片尾、串场、幕后、字幕/致谢只为真正剩下的时间服务，**不能冒充节目，不能靠无限拉长串场凑 4 小时**（硬上限：组织者原创补位 ≤ 全片 25%）。每个镜头/段落在账本里有帧数，逐段合到 432,000 帧。
- **诚实调整**：1/17 首次素材盘点、1/30 最终排播核验；若节目素材不足（低于 180 分钟或少于 12 个可用作品），按预案缩短、改形式或改期，**最迟 2027-02-03 与正式节目单一起公告**。目标口径始终是：“目标时长 4:00:00；若排播核验后不得不调整，以 2/3 正式节目单为准”。
- 细节（母版规格、`-16 LUFS`、`-1 dBTP`、ffmpeg/ffprobe 命令、账本 schema）见 [docs/BROADCAST.md](docs/BROADCAST.md)。

## 关键日期（Asia/Shanghai）

| 日期 | 发生什么 |
| --- | --- |
| **2026-12-20** | 征稿开放；开始接收 PR（TERMS v1.1 自 2026-12-21 生效） |
| **2027-01-09 23:59:59** | **投稿截止**（含此秒；只看 PR 的 GitHub `created_at`） |
| **2027-01-10 00:00** | 审核开始；可信定时任务在此后首次成功运行时**冻结队列**（可能延迟；之后不再接受新投稿/修改） |
| 2027-01-11 18:00 前 | 仅限冻结后退出/取消资格造成的空缺，按候补顺位递补并公开记录；之后不再递补 |
| 2027-01-17 | 组织者第一次可播素材盘点（内部 Go/No-Go 检查点，不改变投稿截止） |
| 2027-01-12 – 01-20 | 3 名人类评委独立评分（内部截止 1/20 23:59） |
| 2027-01-21 – 01-23 | 汇总、≥20 分差/强制标记仲裁；形成最多 40 件初选名单 |
| 2027-01-23 | 发出母版交付通知（初选不等于最终播出） |
| 2027-01-26 23:59 | 入选作品母版交付截止 |
| 2027-01-27 – 01-30 | 母版 QC、响度/帧率统一、节目单锁定、内部试播；**1/30 最终排播核验** |
| **2027-02-03** | **发布正式节目单、公开评分表、最终时长与任何调整公告** |
| **2027-02-05 20:00** | **线上放映**；目标 4:00:00 |
| 至少保留至 2028-02-05 | 归档窗口（保留视频/材料可访问；这是最短保留期，不是删除截止日） |

> 2027-02-05 是农历除夕；本活动的独立线上放映在 **同一天 20:00**，与总台春晚同一开播时刻，但不是同一台晚会、不借央视名义。时间线全部按 **Asia/Shanghai（UTC+8，无夏令时）**。

## 流程图

```mermaid
flowchart TD
    A["写报名表 submissions/你的GitHub用户名.yml<br/>并在 2027-01-09 23:59:59 +08 前开 PR"] --> B{"PR 校验：单文件、作者一致、<br/>30–900 秒、权利声明、公开 https 链接"}
    B -->|"格式/资格不合格"| X["按规则不进入评审<br/>（截止前可修改同一个 PR）"]
    B -->|"看起来合格，等待冻结"| C["1/10 00:00 后首次成功的可信运行<br/>冻结快照；只看 GitHub created_at"]
    C -->|"逾期 / 草稿 / 关闭 / 合并 / 无效 / 重复"| Y["不占 120 名额；逾期永不进入评审"]
    C -->|"有效且去重后按 created_at 前 120"| D["匿名评审副本 → 3 名人类评委独立评分"]
    C -->|"有效但排在第 120 之后"| W["公开候补 waitlist<br/>仅在 1/11 18:00 前有空缺时依次递补"]
    D --> E{"三评委总分 max−min ≥ 20<br/>或存在未解决的强制资格/权利标记？"}
    E -->|"是"| F["第 4 位仲裁评委独立评分<br/>最终取去掉最高最低后的中间两均分"]
    E -->|"否"| G["三评委总分算术平均"]
    F --> H["按总分排序；并列按内容创意 → 完成度与视听 → 开放与原创 → 更早 created_at → 公开抽签"]
    G --> H
    H --> I["最多 40 个节目；四幕排播与素材盘点<br/>1/23 初选 → 1/26 母版 → 1/30 最终核验"]
    I --> J{"可用节目 ≥ 12 个且节目素材 ≥ 180 分钟？"}
    J -->|"是"| K["2/3 正式节目单 + 公开评分表<br/>目标 4:00:00 / 432,000 帧"]
    J -->|"否 / 仍不足"| L["启动预案：缩短版 / 调整形式 / 改期<br/>最迟 2/3 公开说明；不静默注水"]
    K --> M["2027-02-05 20:00 线上放映"]
    L --> M
```

## 可行吗？可能在哪翻车？

**能跑通的部分**：规则、表单校验、PR 分类、冻结/候补、账本校验已经写进仓库并带离线测试；GitHub 的公开 PR 足以承载文本报名（2026-12-21 已实跑通过、失败、再通过的 PR 校验）；3 名主评委 + 候补/仲裁储备（本轮准备目标 2 名）、四幕排播和帧数账本都有可执行的定义。

**必须诚实说的部分**：
- **冷启动不是自动的**。2026 总台春晚的公开传播数据（境内全媒体总触达 230.63 亿次）只说明注意力很大；媒体评论里对机器人、广告过密、“失去人味”的讨论只是**公开意见**，不是民调，也不能证明“大家一定来看村晚”。投稿要靠主动、持续、不骚扰的 outreach。详见 [PLAN §2、§4、§8](docs/PLAN.md) 与 [SOURCES](docs/SOURCES.md)。
- **一个人办不完**。本轮建议按 **8 个独立角色**准备：1 名发布负责人、3 名主评委、2 名候补/仲裁储备（1 名主候补 + 1 名备用仲裁）、1 名权利/合规复核、1 名播出 QC。TERMS v1.1 的正式最低是 3 名主评委 + 1 名候补评委，另设权利/合规复核与播出 QC；多备 1 名备用仲裁是本轮内部就绪目标，不是已发布的条款要求。可部分兼任，但评委回避、仲裁独立与双人复核不能省，兼任须记录。没有这些角色时，正确做法是缩小或改期，见 [PLAN §13](docs/PLAN.md)。
- **4 小时不是许愿**。如果到 1/17 或 1/30 可用素材 < 180 分钟或 < 12 个节目，就按预案缩减/改期/改形式并公开；不用未授权素材、不把落选作品塞进串场、不剪片、不假称 4 小时。风险表见 [PLAN §11](docs/PLAN.md)。
- **法律与平台**。条款与许可是公开规则，不是法律意见；正式大规模征集、商业合作、未成年人或第三方素材请让有资质的律师审阅。平台（GitHub、视频托管、放映平台）是否接受/持续可访问不由我们保证。GitHub Actions 定时任务可能延迟、漏跑，公开仓库 60 天无活动可能停用 schedule；我们用 `created_at` 边界、`workflow_dispatch` 手动补跑和人工值守兜底。见 [GITHUB-LIMITS](docs/GITHUB-LIMITS.md)。
- **外部链接与内容**：自动校验只检查“像不像一个公开 https URL”，不能证明视频可播、无恶意、无版权问题；这些靠人工复核与权利流程。我们不会点击可疑链接或执行投稿内容。

**仓库已实现 vs 仍需人工/未来**的完整对照见 [PLAN §10](docs/PLAN.md)；逐日操作见 [CHECKLIST](docs/CHECKLIST.md)。

> **2026-12-21 上线后复核**：技术链路（三类真实 PR 校验、备份 cron、冻结读取与写盘彩排）已验证；但团队、法律审阅、播出平台/模式仍未落实，结论是“有条件可行”，不是“4 小时已经稳了”。详见 [docs/READINESS.md](docs/READINESS.md)。

## 仓库地图

```text
.
├── README.md                  ← 你在这里
├── TERMS.md                   ← 投稿法律条款 v1.1（2026-12-21 生效）
├── NOTICE.md, CONTENT-LICENSE.md, LICENSE
├── submissions/               ← 报名表模板与说明（投稿只改这里的一个文件）
├── review/                    ← 队列、状态、冻结清单、评审模板
├── docs/                      ← 规则、评审、排播、计划、清单、来源、GitHub 限制
├── scripts/                   ← 纯标准库 + PyYAML 的校验/冻结/审计工具
├── tests/                     ← 离线单元测试（不联网）
├── site/                      ← 原创静态说明页
└── .github/                   ← PR 模板、Issue 表单、校验/定时/Pages 工作流
```

- **报名表**：[submissions/_template.yml](submissions/_template.yml) · [submissions/README.md](submissions/README.md)
- **队列与冻结**：[review/queue.json](review/queue.json)（当前为**尚未冻结**的占位状态）· [review/STATUS.md](review/STATUS.md) · [review/README.md](review/README.md) · 评分表模板 [review/scorecard-template.md](review/scorecard-template.md) / [.csv](review/scorecard-template.csv)
- **工具**：`scripts/validate_entry.py`（单表校验）· `scripts/validate_pr.py`（PR 校验）· `scripts/classify_pr.py` + `scripts/freeze_intake.py`（冻结与候补）· `scripts/audit_frozen.py`（只读完整性审计）· `scripts/audit_duration.py`（4 小时账本审计）
- **工作流**：`.github/workflows/validate-pr.yml`（fork PR 只读校验）· `scheduled-review.yml`（每日 + 手动冻结/审计）· `pages.yml`（部署静态站）
- **测试**：见下节。

## 本地验证与测试

需要 Python 3.11+ 与 PyYAML（`pip install -r requirements.txt`）；全部单元测试离线运行，不访问网络、不写仓库冻结文件。

```bash
python -m unittest discover -s tests -v
python scripts/validate_entry.py submissions/_template.yml --path submissions/your-github-login.yml --pr-author your-github-login
python scripts/audit_frozen.py --output-dir .
```

- 交付时测试记录：**2026-12-20 运行 `python -m unittest discover -s tests -q`：62 项全部通过（约 0.17s）**，其中新增 2 项回归测试，确认 PR 文件名中的 Markdown/HTML 不能注入可信校验机器人写的 Step Summary；另做了 Python 编译、工作流/模板 YAML 解析、`site/assets/app.js` 语法与纯函数冒烟检查、HTML 结构/锚点/本地资源与 Markdown 相对链接检查。
- 校验器只做静态校验：**不**请求 `video_url`、不打开视频、不评判创意。所有投稿字段都按不可信数据处理（`yaml.SafeLoader` 子类 + 重复键拒绝；无 `eval`/`exec`；PR 校验不检出、不运行 PR 代码）。
- 站点本地预览：`python -m http.server 8000 --directory site` → <http://localhost:8000/>（浏览器里的 GitHub/队列/Release 链接仍需联网）。

## 许可与独立声明

- **代码**（`scripts/`、`tests/`、工作流及站点代码）：[MITNC-1.0](LICENSE)，版权行 `Copyright (c) 2026 2027 AI 村晚 contributors`。
- **投稿内容、视频、最终汇编成片**：在作者有权许可的范围内按 [MITNC-1.0](LICENSE) 授权；**作者保留著作权**，并授予组织者评审、归档、汇编、放映、广播、分发与推广所需的非独占、全球、免费许可。完整范围与例外（第三方素材、无需授权的引用、平台条款、不是法律意见）见 [NOTICE.md](NOTICE.md) 与 [CONTENT-LICENSE.md](CONTENT-LICENSE.md)。
- 本项目**不是总台春晚，与央视/总台无合作或授权关系**；不使用其台标、吉祥物、素材，也不声称官方背书。活动为独立社区发起，无门票、无“付费保入选”；如未来引入赞助将提前公开且不影响评审。
- 问题、纠错与一般权利投诉请走 [GitHub Issues](https://github.com/kanghelyu/open-gala-2027/issues/new/choose)；涉及隐私、安全或敏感证据时不要公开贴出，可用已启用的 [GitHub 私密漏洞报告](https://github.com/kanghelyu/open-gala-2027/security/advisories/new)（仓库 Security → Report a vulnerability）。

> 目标时长 4:00:00；若排播核验后不得不调整，以 2/3 正式节目单为准。**这口锅，咱自己颠。**
