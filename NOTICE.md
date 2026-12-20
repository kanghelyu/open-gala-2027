# 许可与权利分层说明（NOTICE）

**版本：v1.0｜生效日期：2026-12-20（Asia/Shanghai）**

本项目采用**按内容分层的开放许可**。请先看清你使用的是哪一层；不要误以为整个仓库（包括视频、规则文本和代码）都适用同一个许可。

| 内容 | 位置 | 许可 | 权利人 / 署名 |
| --- | --- | --- | --- |
| 代码（校验、冻结、审计、站点脚本、工作流配置等） | `scripts/`、`site/` 中的 HTML/CSS/JS、`.github/`、`tests/` | **MIT**，全文见 [LICENSE](LICENSE) | 2027 开源村晚 contributors |
| 投稿作品（节目视频及其中的原创内容） | 外部视频链接；作者保留著作权 | **CC BY-SA 4.0**（对已发布副本不可撤销） | 各投稿作者（GitHub 登录名/显示名，以报名表和节目单为准） |
| 最终汇编 / 最终成片（含入选作品与主办方原创补位） | 放映与归档副本 | **CC BY-SA 4.0** | 2027 开源村晚 contributors 与各入选作者；署名以节目单/片尾为准 |
| 主办方原创开场、收尾、串场/转场、幕后、片尾字幕、原创补位 | 最终成片、仓库/站点素材 | **CC BY-SA 4.0**（另有标注除外） | 2027 开源村晚 contributors |
| 活动规则、说明与政策文本 | `README.md`、`TERMS.md`、`NOTICE.md`、`CONTENT-LICENSE.md`、`docs/`、`submissions/README.md`、`review/README.md`、`site/` 文案 | **CC BY-SA 4.0**（代码部分仍为 MIT） | 2027 开源村晚 contributors |
| 报名表数据与公开评分材料 | `review/queue.json`、`review/freeze-manifest.json`、评分表、节目单、EDL、审计记录 | 数据/事实性记录；其中作者原创文字仍归作者，公开评分表与节目单文本按 **CC BY-SA 4.0** 共享 | 各作者 / 评委 / 2027 开源村晚 contributors |
| 第三方素材（第三方音乐、字体、影像、开源组件等） | 作品内或站点/代码依赖 | **各自原许可**；投稿者负责披露并确保与本活动及 CC BY-SA 4.0 汇编兼容 | 各原权利人；见 `third_party_assets`、[docs/SOURCES.md](docs/SOURCES.md) 与 `THIRD-PARTY` 说明（如新增） |

**完整法律文本：**

- Creative Commons Attribution-ShareAlike 4.0 International：全文已存于 [LICENSES/CC-BY-SA-4.0.txt](LICENSES/CC-BY-SA-4.0.txt)（取自 <https://creativecommons.org/licenses/by-sa/4.0/legalcode.txt>，获取日期 2026-12-20；SHA-256 见文末）；摘要见 [CONTENT-LICENSE.md](CONTENT-LICENSE.md)，官方许可页 <https://creativecommons.org/licenses/by-sa/4.0/>。
- MIT License：全文见 [LICENSE](LICENSE)；SPDX 标识 `MIT`。
- CC BY-SA 4.0 的 SPDX 标识：`CC-BY-SA-4.0`。**注意：CC 许可不是软件许可，不适用于代码；MIT 也不适用于视频、文章或规则文本。**

## 权利范围与边界

1. **作者保留著作权。** 投稿者继续拥有其作品著作权，仅按 [TERMS.md](TERMS.md) 第 4 条向主办方授予非独占、全球、免费、免版税的必要许可，并按 CC BY-SA 4.0 向公众提供已发布的作品与最终汇编。作者不因投稿而失去署名权或其他不可转让的精神权利。
2. **最终汇编的开放许可。** 在取得投稿者必要授权的前提下，最终汇编整体按 CC BY-SA 4.0 发布；第三方素材如受其他许可约束，仍受其原许可限制（例如某些素材可能仅允许非商业使用或要求不同署名方式——此类素材须在报名表 `third_party_assets` 披露并取得主办方确认；无法与 CC BY-SA 4.0 兼容的素材不得进入最终汇编，除非另行取得书面许可并公开说明）。
3. **什么不是 CC BY-SA 4.0 的下属内容。** Licensee 的权利仅来自各原权利人；本项目不授予央视/总台、任何电视台、艺人、唱片公司、影视公司或平台的素材、商标、吉祥物、节目片段或音乐；本项目**不是**总台春晚，**与央视/总台无合作或授权关系**。不得使用“2027 开源村晚”名义暗示任何官方背书；活动名称与原创标识的使用限于指称本活动（合理引用/说明来源），不得冒充官方。
4. **MIT 代码不“传染”内容。** MIT 允许自由使用、修改、分发与再许可代码；CC BY-SA 4.0 的相同方式共享适用于投稿作品、最终汇编与标注为 CC BY-SA 的文档内容。站点中的评论/说明文字按 CC BY-SA 4.0，站点代码按 MIT；两者并存。
5. **自动生成/辅助内容。** 投稿者须按 `ai_assisted` 披露；AI 辅助不改变权利保证：投稿者仍须拥有或取得全部必要权利，并对 AI 生成/改编内容负责。主办方不以 AI 评委或 AI 评分替代人类评委。
6. **署名。** 转载、剪辑、再分发时请保留：作者署名（GitHub 登录名/显示名与作品标题）、作品名、来源链接、许可名称与链接、是否修改的说明。最终汇编建议署名格式：“《2027 开源村晚》最终汇编，2027 开源村晚 contributors 与各入选作者，CC BY-SA 4.0”。正式节目单发布后以节目单/片尾署名为准。
7. **不构成法律意见。** 本说明与许可文本供活动公开透明使用；在正式大规模运营、商业使用或涉及较大权益前，请主办方与参与者各自咨询有资质的律师，核查肖像/声音/音乐/字体/AI/未成年人/数据等具体法域问题。

## 与 TERMS 的关系

本 NOTICE 是 [TERMS.md](TERMS.md) 第 4 条与第 6 条的配套范围说明；如与完整许可法律文本冲突，以 [LICENSES/CC-BY-SA-4.0.txt](LICENSES/CC-BY-SA-4.0.txt) 与 [LICENSE](LICENSE) 的正式文本为准。任何限制性说明仅用于澄清范围，不意图缩减 CC BY-SA 4.0 赋予公众的权利。

## 文件校验

- `LICENSES/CC-BY-SA-4.0.txt`：20,138 字节；SHA-256：`28a9529c7d0bb4dc51f4bf5c116a3d16ef247a052f7591466768ddf563fd1cf5`；来源 <https://creativecommons.org/licenses/by-sa/4.0/legalcode.txt>；获取日期 2026-12-20（Asia/Shanghai）。
- 如未来更新官方文本，将保留历史并记录新旧哈希与日期。

## 联系与更正

许可/署名问题请通过仓库 Issues 提出（不要公开敏感个人信息）；安全或隐私紧急问题使用 Security → Report a vulnerability。
