# 交节目：4 步，3 分钟

> 你交的不是视频文件，而是一张**公开报名表**。视频留在你自己的公开链接上；这个仓库只收文本。  
> 先读：[TERMS.md](../TERMS.md)（权利与许可，提交即同意）· [docs/RULES.md](../docs/RULES.md)（规则）· [submissions/_template.yml](_template.yml)（完整字段注释）。

## 4 步（GitHub 网页版，无需 git 命令）

**第 1 步｜打开模板，复制全文**  
登录你的 GitHub 账号，打开 [submissions/_template.yml](_template.yml)，点右上角复制按钮，把整页记下来。

**第 2 步｜在仓库里新建文件**  
回到仓库首页 <https://github.com/kanghelyu/open-gala-2027>，点 **Add file → Create new file**（或进入 `submissions/` 文件夹后点 Add file）。  
文件名必须**恰好**是：

```text
submissions/<你的GitHub登录名>.yml
```

例如 GitHub 用户名是 `octocat`，就填 `submissions/octocat.yml`。必须是你的**登录名（login）**，不是显示名、昵称、邮箱前缀；不要用中文/空格/大写 `.YAML`；不要放进子文件夹；不要改名 `_template.yml` 来投稿。

**第 3 步｜粘贴并填写**  
把模板全文粘贴进去，按注释修改。最少要改：`title`、`author.github`（= 你的登录名）、`author.display`、`declared_duration_seconds`、`video_url`；并逐条如实确认权利声明、未成年人、AI、第三方素材、节选授权。  
**不要改字段名、不要加自造字段、不要删除必填字段。** 文件须是 UTF-8 文本、不超过 64 KiB。视频**不要**上传到 GitHub（见下）。

**第 4 步｜提议新文件 → 开 PR → 不要合并**  
页面底部提交框：
- 切到 **Create a new branch for this commit and start a pull request**（不要选 “Commit directly to main”）；
- 点 **Propose new file**；
- 在下一页点 **Create pull request**，标题写 `报名｜《作品名》`；
- 等自动检查（约 1 分钟）。绿色通过后**保持 PR 开放、不要点 Merge**，由主办方处理；草稿（Draft）在冻结时不算有效。

> GitHub 的网页 “Create new file → Propose new file” 会为你自动创建分支/复刻并发起 PR，所以**不必先手动 fork**。若你已 fork 过，也可在自己仓库新建同名文件后向上游开 PR；同样只允许改这一个文件。

## 只允许改一个文件

有效投稿 PR **只能**新增或修改 `submissions/<你的 GitHub 登录名>.yml` 这一个文件，并同时满足：

- 文件路径里的 `<login>`、PR 作者 `user.login`、报名表 `author.github` 三者一致（**不区分大小写**，但请保持同一写法）；
- 不夹带其他文件：不改 README、规则、脚本、别人的报名表，不上传视频、封面、压缩包、图片或工作流；
- PR 必须 **Open、非 Draft、未合并、未关闭**；**不要自己 merge**；主办方也不会自动合并投稿 PR；
- 截止前可在**同一个 PR** 里改（点文件右上角铅笔 → 提交到该 PR 的分支）；不要复制开第二个 PR。

## 视频放哪？

- 视频**必须挂在你自己的公开链接上**：B 站、YouTube、Vimeo、个人站点/对象存储等，`https://`，**不用登录、不进付费墙、不设私密/仅自己可见/地区限制/过期时间**。
- 评委要能反复观看、下载/存档做评审；链接请至少保持有效到 **2027-04-30**。
- 可选 `download_url`：公开可下载的 `https://` 链接（方便审阅/QC）；没有就留空。不要填带账号密码、签名短期失效或网盘需要登录的链接。
- **入选后**才需要交母版（1080p30，具体规格见 [docs/BROADCAST.md](../docs/BROADCAST.md)），通过主办方归档渠道；不是在 PR 里上传。
- 不要用 GitHub Releases、Issue 附件、LFS 当视频托管/CDN：仓库只收文本，视频请外链。

## 提交前 6 问

1. **原创吗？** 这是你自己的原创/新作，不是搬运、切片或重传他人完整节目，也不是拿旧作只换个封面？
2. **时长对吗？** 完整节目 **30–900 秒**；`declared_duration_seconds` 是真实完整时长，不是精彩片段长度？
3. **每个素材都有权利吗？** 画面、音乐、录音、采样、字体、商标、肖像/声音、引用片段、AI 生成内容——要么原创，要么有许可/授权；`third_party_assets` 如实列出；没有未授权央视/总台台标、吉祥物或他人节目素材？
4. **能公开看吗？** `video_url` 在未登录/无痕窗口也能打开，不需要密码、付费、填表或加入群；手机/桌面都能播？
5. **涉及人/未成年人/AI/隐私吗？** 欢迎用 AI 做主要创作，也欢迎真人实拍/表演或混合制作；用了 AI 就如实填 `ai_assisted`（不因使用 AI 本身加减分）；如有未成年人出镜，监护人同意并如实填 `minors_appear` / `guardian_consent`；没有他人隐私、证件、住址、联系方式或未同意的人脸/声音素材？
6. **同意开放吗？** 作品按 CC BY-SA 4.0 开放；愿意完整作品参与排播（不授权节选就不剪）；接受最多 120 个有效 PR 进评审、最多 40 个节目入选、4 小时目标与可能的诚实调整？

## 时间与名额（只认 GitHub 服务器时间）

| 事项 | 时间（Asia/Shanghai，北京时间） |
| --- | --- |
| 征稿开放 | 2026-12-20 |
| **截止** | **2027-01-09 23:59:59**（= `2027-01-09T15:59:59Z`，含此秒） |
| 审核开始 / 冻结窗口 | 2027-01-10 00:00 |
| 结果 + 节目单 + 评分表 | 2027-03-01 |
| 线上放映（目标 4 小时） | 2027-04-01 20:00 |

- 资格时间只看你的 PR **GitHub 服务器 `created_at`**；不看本地时间、不看 `updated_at`、不看定时任务何时跑。晚 1 秒也不算。
- **最多 120 个有效 PR 进评审**：按 `created_at` 最早优先；无效/草稿/已关闭/已撤回的不占名额；候补只在评分开始前按顺序递补（最晚 2027-01-11 18:00）。
- **一个账号一份有效报名**：同账号后续 PR 不占第二个名额；请改原 PR，不要重开。
- 截止后不能新增或修改；定时任务可能延迟，但边界永远是 `created_at`。

## 常见错误与修正（自动检查）

| 常见错误 | 怎么修 |
| --- | --- |
| 文件名 / `author.github` / PR 作者不一致 | 文件名改成 `submissions/<PR作者登录名>.yml`，并把 `author.github` 改成同一登录名（大小写不敏感，建议完全一致） |
| 改了 `_template.yml` 或改了多个文件 | 关掉该 PR，从模板重新开一个只含你本人报名表的 PR；不要把模板本身当投稿 |
| `declared_duration_seconds` 不是 30–900 的整数 | 填真实完整秒数；不要写 `"3:00"`、`180.5`、`true` |
| `video_url` 是 `http://`、`localhost` 或需登录 | 换成公开可访问的 `https://` 链接；`download_url` 没把握就留空 |
| `excerpt_permission: true` 但没填长度 / 填了 ≤0 或超过完整时长 | 不授权就 `false` + `null`；授权就填 30 到 `declared_duration_seconds` 的整数 |
| `minors_appear: false` 却 `guardian_consent: true` | 如实填写：没有未成年人就都填 false；有就都填 true |
| `ai_assisted.used: false` 但 tools/details 有内容 | 未用 AI 就都留 `""`；用了就 `used: true` 并如实写工具与用途；不要用 AI 但隐瞒 |
| `license` 写成 `MIT` / `CC-BY-SA-4.0` 加别的版本 | 固定 `"CC-BY-SA-4.0"`；代码才是 MIT，内容必须 CC BY-SA 4.0 |
| 有未知字段、重复键、YAML 缩进错误 | 对照模板删掉多余字段；缩进用 2 个空格；不要用 Tab |
| 文件超过 64 KiB | 精简 `content_notes` / 素材说明；报名表不承载视频或大段文案 |

本地可先自检（需 Python 3.11+ 与 PyYAML）：

```bash
python scripts/validate_entry.py submissions/你的登录名.yml --path submissions/你的登录名.yml --pr-author 你的登录名
```

自动检查只校验**格式、路径与声明完整性**；不验证视频是否真的能播、不验证权利真伪、不评分、不构成入选。**机器通过 ≠ 合规保证**，评委仍会做权利/可播性复核。发现规则问题请开 Issue（不要公开敏感材料）。

## 需要帮助？

- 规则疑问 / 页面打不开 / 不确定自己是否算原创：开一个 [Question Issue](https://github.com/kanghelyu/open-gala-2027/issues/new/choose)，写清楚你的 GitHub 用户名与问题；**不要贴身份证、住址、电话、私人邮箱、未打码的未成年人信息**。
- 发现安全/隐私/侵权紧急问题：仓库 **Security → Report a vulnerability**（不公开）。
- 活动不是央视/总台春晚，与央视/总台无合作或授权关系；请勿使用其台标、吉祥物或未授权素材。
