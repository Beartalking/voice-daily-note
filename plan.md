# Voice Daily Note — Project Plan

## 2026-11-30：refine 接上个人语境词表

- 问题：语音日记里 zero 一直没改成 Xero。refine 用的是 `refinement_prompt.py` 里写死的 5 词术语表，`31_Speaking/个人语境.md`（speaking / 字幕在用，第一行就是 zero → Xero）从来没被读过，两张表各管各的。
- 改法：5 个词并进 `个人语境.md`，代码里的术语表删掉。`refinement_prompt.build_system_prompt()` 每次运行现读那张表（只取表格行），附一段规则：上下文对得上才改，数字 zero、真 cloud 这类不改，拿不准就留原文加 `〔?写法〕`。`refine.py`（录音）和 `text_inbox.py`（文字口述）都走它。路径在 `config.PERSONAL_GLOSSARY_PATH`，读不到就打 ⚠ 退回不带表的 prompt。
- 测试：`test_glossary_prompt.py` 6 条。实测一句「在 zero 工作……用 Vigma……zero bug」→ Xero、Figma 改了，zero bug 没动。
- 已知：`test_share_skip_title.py` 改前就是 3 failed，与此无关，没修。
- 下一步（待 Bear）：转写阶段给 whisper / Buzz 加 initial prompt，先拿几条旧录音 A/B 再定。
- 未提交。

## Overview

One-command pipeline that turns voice memos and captured text into polished daily
Markdown notes in Obsidian, and syncs tagged reading and viewing notes onto the
bookshelf. Publishing lives elsewhere: see the note on pipeline B below.

```
Recording/*.wav → transcripts/*.txt → refine → Obsidian Daily Notes
                                        ↓ (#Convo entries)
                                   auto-append structured summary
                                        ↓ (#Book / #Movie entries)
                                   bookshelf_sync → 40_Books / 41_Movies
```

`#Share` 条目**不再由本仓处理**。2026-08-24 起走
`content-publisher` 的 `social_publisher.py import-share`，见下方「流水线 B 搬去
content-publisher」。`share_to_social.py` 还在仓里但不要再跑。

---

## Completed

### 长录音本地转写进 23_Meetings，不再靠 Plaud 转录（2026-10-27）

Bear 定：Plaud 免费版每月只有 300 分钟转录，不想再靠在 App 里点「转录」来分流对话。没点的长对话以前会被当口述
扔进 capture/，日记 refine 超时把当天口述一起卡住（10-23 Bernadett 那次）。

- `plaud_sync.choose_route()`：有 Plaud transcript → `meeting`（不变）；没有且时长 ≥ `PLAUD_LOCAL_MEETING_MINUTES`（10）→
  `local-meeting`；其余 → `audio`（口述，不变）
- `local-meeting`：音频下到 `archive/<日期>/`（随 7 天清理），whisper（`WHISPER_MODEL_SIZE`，`fp16=False`）按 segment 转成
  `[h:mm:ss] 文本` 逐行，`build_meeting_note(..., local=True)` 写进 23_Meetings，`source: plaud-local-whisper`，摘要位写明「本地转写、
  不分说话人、没有摘要」。下载逻辑抽成 `_download_m4a()`，口述路径共用
- `run_plaud_sync.sh` 加 `caffeinate -i`，长转写时不睡眠
- 验证：新增 `test_plaud_route.py`（路由边界 + 时间戳格式）；`test_plaud_age.py` 无回归；真实 whisper 跑 10-27 一段 2 分钟口述，
  含模型加载 17 秒，推算 80 分钟约 6–8 分钟
- 没解决：活动日被 Plaud 切成多段、每段不到 10 分钟的录音仍走口述路径（10-16 Hackathon 那种），看到 refine FAILED 仍按旧办法处理

### 写日记不再覆盖已有笔记（2026-10-11）

`refine.py` 的 `append_mode = output_path.exists() and bool(processed_files)`：某天第一条语音转写
（ledger 里还没这天）遇上已存在的笔记，走新建分支整篇覆盖。2026-10-04 的笔记由 morning-pages 在
4 Oct 建好，6 Oct 21:16 被 refine 覆盖，Morning Pages 区块整块消失（morning-pages 重跑已补回）。
9/1、9/5 那两次漏落多半也是它。修在共享的 `daily_note_writer.write_daily_note`：文件存在就一律追加，
`append` 参数保留但不再能触发覆盖。回归测试 `test_daily_note_no_clobber.py`（旧代码跑会失败）。

### 逐个归档，漏下的留在 capture/（2026-10-08）
- 起因：10-08 09:00 那次 10 段里第 1 段转写失败（Buzz 超时 → whisper 兜底时 ffmpeg 报 `Interrupted system call`），旧逻辑「有失败就整批不归档」把成功的 9 段也压在 `capture/` 里。手动重跑几秒就转好了，偶发
- 改为**逐个判断**：`pipeline.split_finished()` 按「transcript 存在，且空白或已进 refine ledger 当天名单」算完成，完成的归档，其余原地留下并打印 `Kept in capture/ (not finished): <文件>`。Bear 定的口径：**打开 capture/ 看到的就是漏下的**。`refine.py` 补了 `load_refined_ledger()` / `is_blank_transcript()` 两个公开函数
- 失败仍 exit 1、仍弹 Basso 通知，没变
- 验证：新增 `test_archive_partial.py`（成功 / 转写失败 / 精修失败 / 空白 / ledger 日期不对 五种）；6 个旧测试无回归；`--dry-run` 跑通。capture 当时是空的，真实归档路径首次在 10-08 21:00 跑
- **决定不改**（Bear 2026-10-08）：日志跑完才落盘（09:00 那次跑了 80 分钟，中途看着像没跑）、Buzz 超时后 CPU whisper 一段可拖半小时。理由：一天两次，偶尔看一眼不会漏
- 顺带查清：10-07 晚上 20:30 / 21:00 没跑是因为晚间排程 21:45 才装上，不是故障

### 早晚各跑一次（2026-10-07）
- Plaud **08:30 / 20:30**，capture **09:00 / 21:00**（两个 plist 的 `StartCalendarInterval` 改成数组）。晚上定 8 点多是 Bear 定的：那时电脑基本开着，有通知也不算太晚
- **Plaud 截止规则改了**：原来是「今天以前」，晚上跑会把当天的全部压住，等于空跑；现在是「录完满 `PLAUD_MIN_AGE_HOURS`（2）小时」，结束时间 = `start_at` + `duration`（`1m51s` / `1h2m3s` 格式，解析不了按 0 算）。20:30 那次接住 18:30 以前录完的。代价：会议录完 2 小时内没在 App 里点转录，就会被当口述转录进日记
- capture 晚上那次**成功不弹通知**（Glass 那条只在 12 点前弹），失败和文件名被跳过照弹
- 验证：新增 `test_plaud_age.py`；三个旧测试无回归；真实 `--dry-run` 在 21:45 把当天 10 条全部判为可拉、ledger 未动；`launchctl print` 确认两个任务各挂两个触发点

### 流水线 A 每日定时（2026-10-06）
- `run_capture.sh` + `~/Library/LaunchAgents/com.bear.voice-capture.plist`，每天 **09:00** 跑 `pipeline.py`（Plaud 08:30 之后、text inbox 09:30 之前）。只自动化 `/capture` 的第 1 段；voice-capture 分诊要 Claude + Reminders MCP，仍由 Bear 手动 `/capture` 触发（那时音频已清空，第 1 段自然跳过）
- **并发锁**：Backlog 里那条「流水线 A 也有同样的并发缺陷」随之修掉。flock 抽成 `run_lock.py` 的 `exclusive_lock()`，`text_inbox._inbox_lock()` 改为调它；`pipeline.py` 整轮持 `.pipeline.lock`，抢不到打印 `[LOCKED]` 并 exit 0；`--dry-run` 不拿锁。`plaud_sync.py` 里还有第三份同样的 flock 代码（7be41b0 提交），没动，以后可以顺手改成调 `run_lock`
- **退出码**：`pipeline.py` 以前恒 exit 0，现在 transcribe / refine / text inbox 任一失败即 exit 1，wrapper 靠它弹失败通知
- **通知**三种：失败（Basso）、有录音被写进日记时提醒去跑 `/capture` 分诊（Glass）、有文件名认不出时间戳被静默跳过（Basso，对应全下划线文件名那个坑）
- wrapper 的 PATH 补了 `/opt/homebrew/bin`：whisper 兜底要调 ffmpeg，launchd 默认 PATH 里没有
- 日志：`~/Library/Logs/voice-daily-note/capture.log`（业务）+ `capture.out.log`（launchd stdio）
- 验证：新增 `test_pipeline_lock.py`（锁竞争、SIGKILL 不留死锁、dry-run 不被挡、退出码透传）；两个旧测试无回归；临时 launchd 探针确认 Buzz CLI 在 launchd 下能转写（合成中文语音 12 秒出稿，探针已卸载）；`launchctl kickstart` 端到端跑通，exit 0，无写入

### Plaud 同步（2026-10-06）
- `plaud_sync.py` + `run_plaud_sync.sh` + `~/Library/LaunchAgents/com.bear.voice-plaud-sync.plist`（每天 08:30；2026-10-07 起加 20:30，见上节）
- 分流看 `plaud file` 的 `transcript:` 字段：unavailable → 下音频转 m4a 进 `~/Desktop/capture/PLAUD_YYYYMMDD_HHMMSS_<名称>.m4a`（09:00 起由 pipeline A 的定时任务接走，见上节）；available → transcript + `summary --all` 写进 `23_Meetings/YYYY-MM-DD - Plaud - <名称>.md`
- 只处理本地日期早于今天的录音（2026-10-07 起改为录完满 2 小时）；`.plaud_sync_ledger.json` 去重；回看 14 天兜住关机漏跑；exit 2 = Plaud 登录过期，弹通知
- 实测出来的坑：音频是 Ogg Opus（pipeline A 不认，用 afconvert 转）；下载链接签名只有 3600 秒，CLI 却说 24 小时；`start_at` 是 UTC；没 transcript 时 `plaud transcript` 也 exit 0；`recent -d` 上限 365（seed 改用 `files` 分页）
- 首跑前 `--seed` 把账户里已有的 10 条（测试 + Plaud 示例）全部记为已处理
- 前提：Plaud App 关掉自动转录，否则口述也会有 transcript，全部走会议路径

### Core Pipeline (v1.0)
- `config.py` — constants, CLI argument parsing, `.env` support
- `transcribe.py` — Buzz CLI primary + whisper Python fallback, dual filename pattern support
- `refine.py` — date grouping, Claude API with retry, YAML front matter output
- `pipeline.py` — orchestrator: transcribe → refine → archive with summary
- `run-overnight.sh` — caffeinate + nohup + macOS notification + log file
- Bilingual output: auto-detect language, preserve English + append Chinese translation
- `--force`, `--dry-run`, `--no-archive`, `--engine` CLI flags

### Obsidian Integration (v1.1)
- `OUTPUT_DIR` env var routes daily notes to Obsidian vault
- Daily notes land in Bear Vault/10_Daily/YYYY/MM/

### Share Pipeline (v1.2)
- `share_pipeline.py` — extract `#Share` entries from daily notes → Claude refinement → save individual posts to Bear Content Vault
- Support for multi-tag entries (`#Diary #Share`, `#Work #Share`)
- Per-post MD files saved to `Social Posts/drafts/manual/YYYY-MM/YYYY-MM-DD-title.md`

### Social Post Generation (v1.3 → v1.4)
- `share_to_social.py` — replaces `share_to_linkedin.py`
- 简化为仅生成 Twitter CN（全文中文，无字数限制）
- LinkedIn EN 和 YouTube Shorts 已移除
- Output saves directly to Bear Content Vault manual drafts folder

### Buzz CLI Fix
- Fixed Buzz CLI: added missing `add` subcommand (was launching GUI and timing out)
- Added output filename rename logic (Buzz appends timestamp; normalize to `stem.txt`)

### Writing Style Integration (v1.5)
- `share_to_social.py` prompt 从简化版升级为基于 `writing-style.md` 的完整写作风格
- 注入：声音定位、70/30 叙事比例、句式节奏、标志性词汇、情绪回收技术、禁止清单、Twitter 结构模板、中英文混合规则
- 任务从"润色口语"升级为"用 Bear 声音重写"
- `#Share` 标签匹配改为大小写不敏感（`#share`、`#Share` 均可）
- 新增 `_sanitize_output()` 后处理：自动清除破折号（`—`/`——` → `，`）

### Share 流水线简化 (v1.6)
- `share_to_social.py` 去掉 `sharing_input/` 中间目录，直接从 Obsidian Daily Notes 扫描 `#Share` 条目
- 保留 7 天窗口 + 按标题去重的幂等逻辑（v1.6.1 从按日期去重改为按标题去重，同一天新增 #Share 条目不再被跳过）
- 输出仍写入 `Social Posts/drafts/manual/`

### #Convo 对话摘要 (v1.7)
- `refinement_prompt.py` 新增 `#Convo` 标签，支持多标签组合（如 `#Work #Convo`）
- `convo_summary.py` 扫描精修笔记中的 `#Convo` 条目，调 Claude 生成结构化摘要（场景、参与者、要点、下一步行动）
- 摘要追加在原文下方，幂等：已有摘要自动跳过
- 缺少上下文时用 `[待补充]` 占位；录音开头/结尾有场景说明时自动提取
- `pipeline.py` Step 2 精修后自动执行 Step 2.5 Convo 摘要

### Append 模式 + Ledger 去重 (v1.8)
- `refine.py` 已有笔记不再跳过，改为 append 新内容（`---` 分隔），保留用户手写内容
- 新增 `.refined_ledger.json` 追踪已精修的 transcript 文件名，按 date 分组
- 只精修新增 transcript，已处理的自动跳过；`--force` 跳过 ledger 全量重跑
- 修复旧逻辑：之前已有笔记直接跳过，导致当天新录音内容丢失

### 流水线 D：书架同步 (v2.0)
- 新增 `#Book` / `#Movie` 标签（`refinement_prompt.py` 第 38–43、56、66 行）
- 新增 `bookshelf_sync.py`：扫 Daily Notes 带标签条目 → Claude 提取作品 → 模糊匹配 Books/Movies 现有文件 → 在目标文件 `## 后续笔记` 段末尾 append 新日期分节
- 独立 `bookshelf_sync_tracker.json` 做去重，键为 `{daily_note_path}#{timestamp}`
- 0 命中时自动调 `reader-library/add_book.py` 或 `movie-library/add_movie.py` 建档（游戏除外，需人工指定 Steam URL）
- 多命中时交互选择（`--batch` 模式跳过）
- 与流水线 B 并行工作，同一条笔记可同时带 `#Share #Book` 被两个流水线独立处理

### 流水线 A→B 衔接 + 可配置回溯 (v1.9)
- `share_to_social.py` 新增 `--days` 参数，回溯天数可配置（默认 7 天），替代硬编码
- 流水线 B 默认直接从 Obsidian vault 扫描，A 完成后 B 自动衔接，不再需要手动复制文件到 `sharing_input/`
- `--input-dir` 保留作为 override，但不再是主流程
- SKILL.md 文档同步更新

### 流水线 D 修复：按作品 type 分流 (v2.1)
- **Bug**：`bookshelf_sync.py` 用日记条目的标签（`entry["tag_type"]`）决定去 `40_Books/` 还是 `41_Movies/`，而不是用 Claude 提取出的每部作品自己的 `type`。后果：一条 `#Book` 笔记里顺口提到的电影会被 `add_book.py` 建进书库（2026-07-20《克拉拉与太阳》条目里提到的《人工智能》即中招）
- **修复**：`target_dir` 和 `auto_create()` 的分流点都下移到 work 循环内，按 `work["type"]` 判断，条目标签仅作兜底。一条笔记里书 / 电影 / 游戏混着提也能各归各库
- **同批发现的 TMDB 错配**：「后室」被译成 `The Backrooms` 后匹配到 *Into the Backrooms*（2019，12 分钟短片），真实片名是 `Backrooms`（2026，Kane Parsons，tmdb 1083381）。**译名多/少一个冠词就足以撞进同题材的另一部作品**，且光看片名核对不出来 —— 核对时要拿笔记里的具体情节去对 TMDB 简介（这次靠"家具店老板"对上 overview 里的 furniture showroom 才确认）
- 同类前科：commit 4d6bb0c（Chuck's Life 撞库）、`feedback_bookshelf_sync_chinese_title_hallucination` 记忆条目。**自动建档结果必须逐条核对，这条规矩不能省**
- 未动：「顺带提及也建档」的行为暂不收紧（Bear 决定先观察一轮），提取 prompt 保持原样

### 流水线 B：#Share 配图随帖同步 (v2.1.1, 2026-07-22)
- **Bug**：配图完全丢失。图片 markdown 混在正文里喂给 Claude，改写时被吃掉；`save_to_content_vault()` 又把 frontmatter 的 `images:` 写死为空
- `ShareEntry` / `SocialPost` 新增 `images` 字段
- 新增 `_extract_images_from_body()`：抠出 `![[...]]` 与本地 `![](...)`，按 Obsidian `attachmentFolderPath`（`./99_Assets`）解析绝对路径，兜底按文件名全库搜；同时把图片 markdown 从正文剥掉，**正文只留纯文字给 Claude 改写**
- 存 vault 时写进 frontmatter `images:` 块。跨 vault 必须用绝对路径，指向日记那侧的 `99_Assets`，发布前别移走或清理那些附件，否则路径断掉
- 下游 content-publisher 的 `_resolve_image` 负责发布时上传 Cloudinary
- 验证：3 条带图条目图片全解析到真实文件（含一条 2 张），正文无残留，跑两次幂等无重复
- *（本条 2026-08-24 补记：功能 2026-07-22 就上线了，SKILL.md 当时同步了，plan.md 漏记）*

### 流水线 D 修复：跳过 voice-capture 归档块 (v2.2, 2026-07-31)
- **Bug**：`bookshelf_sync.py` 读日记后直接 `split_blocks`，没剥掉 voice-capture 的折叠归档块。归档块里的已路由命令自带 `**标签**` 行，一条 `#Note #Book` 的提醒（2026-07-12「下载 Jim Dale 版哈利波特有声书」）因此被当成读书条目，且归属错到了它前面那个 `## ` 条目的标题上
- **后果**：每次运行都提取失败 → `all_ok=False` → 永不写 tracker → 30 天窗口内每跑一次白调一次 Claude
- **修复**：新增 `ROUTED_ARCHIVE_RE`，`extract_tagged_entries()` 读文件后先 sub 掉再切块。正则与 `insight-finder/note_utils.py` 的 `strip_routed_archive` 保持一致（两个项目各自独立仓，六行正则选择复制而非跨仓 import）
- **验证**：dry-run 命中数 11 → 10，误报条目消失，其余 10 条识别与匹配不受影响
- 同批同步：《一个故事的99种讲法》→ Books、《杀手》三部曲 → `Hitman Trilogy.md`。后者是多候选人工选的，Claude 把 Alan Wake 也列为候选 —— 又一次印证中文标题模糊匹配要人工把关

### 流水线 C 修复：并发锁 (v2.3, 2026-08-06)
- **Bug**：launchd 每天 09:30 跑流水线 C，同一分钟手动跑 `/capture` 会和它撞车。两个进程各自 `_load_ledger()` 读到同一份旧 ledger，谁都没看见对方的工作，同一个 inbox 文件被追加进日记两遍
- **实例**：`2026-08-04_220755.txt`（「ChatGPT 语音对话体验」）在 `2026-08-04.md` 里出现两次，已手工去重
- **修复**：`text_inbox.py` 新增 `_inbox_lock()`，用 `fcntl.flock(LOCK_EX | LOCK_NB)` 把整轮运行（discover → 处理 → 写 ledger → 移文件）串行化。原 `process_inbox()` 函数体改名 `_process_inbox()`，外层负责拿锁；拿不到就打印 `[LOCKED]` 返回 `(0,0,0)`，不抛异常，pipeline 汇总照常显示
- **为什么用 flock 而不是 PID 文件**：内核在进程退出时自动释放。崩溃/被 kill 的运行不会留下永久堵死后续每一次运行的死锁 —— PID 文件方案的典型失败模式是几个月后才发现管道悄悄停摆
- **锁文件位置**：`BASE_DIR/.text_inbox.lock`（本地磁盘，挨着它保护的 ledger），**不放** iCloud inbox 目录。flock 在同步路径上不可靠，且锁只需被本机进程看到。已加进 `.gitignore`
- **`--dry-run` 不拿锁**：它不写 ledger、不写笔记、不建锁文件，所以既不需要锁，也不应该有能力挡住排在后面的真实运行（符合「dry-run 绝不写任何状态文件」规则）
- **验证**：新增 `test_text_inbox_lock.py`（自包含脚本，无框架依赖，函数体 monkeypatch，不发网络请求也不碰真 vault）。四条断言全过：并发时第二个进程完全不执行函数体、SIGKILL 掉持锁进程后锁立刻可用、无竞争时正常拿放、dry-run 不被挡。已有 `test_text_inbox_skip.py` 仍通过（函数改名的回归点）

### 流水线 B：`--skip-title` 排除机制 (v2.4, 2026-08-24)

> **当天下午即随流水线 B 搬去 content-publisher，本节记录的是已退役脚本的历史。**
> 机制本身完整搬过去了，现在是 `import-share --skip-title`。下面的分析仍然成立，
> 尤其「删草稿 ≠ 排除」那条在新实现里同样适用。

- **背景**：排除一条不想发的 `#Share` 条目，此前唯一可靠的方式是回日记摘标签。踩了两次（2026-08-13、2026-08-20 的《深夜惊魂记》）后落地
- **为什么原来的两条路都不通**（现状确认，未改）：Step 1 无条件 `write_extracted()` 覆盖 `sharing_output/01_extracted.md`，且位置在 `--dry-run` 分支之前 → 手动编辑 `01_extracted.md` 删条目不起作用；去重维度只有「Content Vault drafts + published 里存在同名标题」→ **删草稿 ≠ 排除**，只要还在回溯窗口内就会被重抽
- **新增 `--skip-title TITLE`**：`action="append"` 可重复。命中即在提取阶段丢弃并打印 `Skipped by --skip-title: <标题>`，不静默
- 匹配走 `_matches_skip()`，复用 `_normalize_title()` 做归一化子串匹配 → 大小写、标点、空格不敏感，**打片段就够**（`深夜惊魂` 命中《深夜惊魂记》）
- 归一化后为空的 pattern 直接忽略。否则 `--skip-title ""` 会匹配所有标题，整批静默清空，排除机制自己变成新的丢内容事故
- **排除优先于 `--force`**：`--force` 只关去重，显式排除是更强的信号，两者叠加时排除仍生效
- **没有选「Step 1 在 `01_extracted.md` 已存在时跳过重写」那条路**：那会把一个中间产物变成隐式状态文件，和「dry-run 绝不写状态文件」的既定规矩气质冲突，也留下一个删了就复活的坑
- **验证**：新增 `test_share_skip_title.py`（自包含脚本，无框架依赖，fixture 日记在临时目录，monkeypatch 掉 `_collect_processed_titles`，不发网络请求也不碰真 vault）。五条断言全过：命中即排除且其余条目不受影响、片段匹配、大小写/标点不敏感、`--force` 下仍生效、不传参数时行为不变。真 vault 上 `--dry-run --days 14` 复现了《深夜惊魂记》被重抽，加 `--skip-title 深夜惊魂` 后消失；`test_text_inbox_skip.py` / `test_text_inbox_lock.py` 无回归

### 流水线 B 搬去 content-publisher (2026-08-24)

`#Share` 的提取和改写不再由本仓负责，改由 `content-publisher` 的
`social_publisher.py import-share` 承担。

**为什么搬**：`share_to_social.py` 里有一份写死的 130 行 `SOCIAL_SYSTEM_PROMPT`，
2 月手抄进去之后再没更新，而且**从来不读 `~/.claude/skills/writing/SKILL.md`**。
content-publisher 的 `voice.py` 是运行时读的。结果是改 writing skill 只有英文
LinkedIn 跟着变，中文 #Share 帖子一直在用 2 月的冻结副本，两份声音规格已经分叉。
新实现读 `voice.load_chinese_voice_baseline()`，跟英文那条路同源。

**搬过去时修掉的两处**（本仓的 `share_to_social.py` 仍有）：
- 不跳过 voice-capture 折叠归档块。归档块里的已路由命令自带 `**标签**` 行，会被当成
  真条目，就是 v2.2 修 bookshelf_sync 的那个 bug，本仓的流水线 B 从来没加这道防护
- 条目尾部的 `---` 分隔符被当成正文喂给模型（`maxsplit=1` 只切开头那个）

**对拍**：真 vault 上 `--dry-run --days 14`，新旧两条路抓到完全相同的 3 条，去重基数同为 843。

**`share_to_social.py` 暂未删除**，但**不要再跑了**，跑了会产生重复草稿而且用的是旧声音。
它不在任何 launchd 任务里（一直是手动跑的），所以没有自动重复的风险。
等 Bear 用新命令跑过一轮确认没问题，再决定删除还是留档。
当天早些时候给它加的 `--skip-title`（v2.4）已一并搬到新实现里。

### launchd 启动脚本纳管 + 流水线 C / D 归属评估 (2026-08-24)

**纳管**：`run_text_inbox.sh`（09:30，流水线 C）和 `run_bookshelf_sync.sh`（09:40，流水线 D）
此前一直是 untracked，也不在 `.gitignore` 里。每天靠它们跑，换机器或误删就没了，
而且没有任何地方记着它们的内容。已入仓。

这两个脚本的注释里存着两条硬教训，本身就值得进版本控制：

- `run_bookshelf_sync.sh` 完整记录了 `EX_CONFIG(78)` 那次静默死亡（日志放 Desktop 树下，
  文件会进入 xpcproxy 拒绝接受的每文件状态，job 在 spawn 前就被拒，什么都写不出来。
  这个任务因此从 2026-07-27 死到 08-03）。所以日志一律放 `~/Library/Logs/voice-daily-note/`
- 同一个脚本记着自动建档的撞名风险（中文标题可能撞同名英文作品，例：怒呛人生 → The Bear），
  并在有新建档时发通知提醒人工核对

两个脚本都用 `rc=$?` 在紧跟命令之后捕获退出码，失败时发 macOS 通知。
launchd 会吞掉静默失败，不发通知就等于没人知道。

**归属评估结论：流水线 C 和 D 都留在本仓，不搬。**

评估起因是流水线 B 刚搬去 content-publisher，Bear 问 C / D 是否也该搬。判据是
content-publisher 管的是「内容出门」（Content Vault → Buffer / Hashnode / Substack），
B 之所以该搬是因为它跨出去了。**C 和 D 全程在 Bear Vault 内部，一个字都不发出去，
所以两条都不属于 content-publisher。**

- **C 留下的理由很硬**：它不是独立脚本，是 `pipeline.py` 的 Step 2.6；并且和 `refine.py`
  共用 `daily_note_writer`（全仓只有这两个文件 import 它）。A 和 C 是同一件事的两个入口，
  进来的一个是录音一个是文字，出口都是同一天那篇日记，走同一个写入函数。拆它要把
  `daily_note_writer` 和 `config` 劈成两半跨仓 import，零收益
- **D 其实跟本仓关系很浅**：不在 `pipeline.py` 里，靠自己的 launchd 独立跑；从 `config`
  只拿了六个通用 API 管道常量，没有任何项目专属耦合；`VAULT_ROOT` / tracker 全自己定义；
  下游 `subprocess` 调 `reader-library/add_book.py` 和 `movie-notes/add_movie.py`。
  真正的引力在那两个仓。但**现状代价接近于零**（独立跑、独立记账、不拖累别人），
  搬它是整洁性收益不是止血，Bear 决定维持现状
- 仓名叫 "voice" 却在处理文字（流水线 C）和书影（流水线 D），这是**命名问题不是归属问题**，
  不作为搬迁理由

**未做**：两个 launchd plist 本身（`~/Library/LaunchAgents/com.bear.voice-*.plist`）仍未入仓。
调度时间和 label 已写在 wrapper 脚本的注释里，所以知识没丢，但重建环境还是要手写 plist。

---

## Backlog

- [x] ~~Plaud 同步首次定时运行待验收~~（2026-10-07 08:30 按点跑、exit 0；09:00 capture 同样正常）。还剩两件只能靠真实使用确认的事：
  1. 录音笔录完**不开手机 App**，录音会不会自己到云端（目前推断要开 App 才上传，未实测）
  2. exit 2（登录过期）只用假 plaud 测过，真过期时看通知有没有弹
- 注：2026-10-06 另装了 Plaud MCP（`npx @plaud-ai/mcp install`），非交互跑导致 Claude Desktop / Code / Codex / Cursor 全被配置、7 个 `plaud-*` skill 装进 `~/.claude/skills/`。MCP 管对话里临时查录音，每日拉取与分流仍归 `plaud_sync.py`，两者不冲突。Codex / Cursor 那两处 Bear 用不上可撤

- **⏳ 待 Bear 定（2026-09-27 W39 周复盘分发）：精修要不要改成更保留原始语意。** Bear 2026-09-25 语音日记：Mike 说他近期推文 AI 味太重，他想通了「原始语音的直接转录……从意图的角度来说，这应该是最精准的」，打算「重新改一下语音的转录和整理的要求，让它尽量保持原始的语意，而在整理发布那个过程呢，再用 AI 来做」。Typeless 继续用于和 AI 交流、下指令、回复他人。**只是意向，未定改法**。原文在 `10_Daily/2026/09/2026-09-25.md`「关于语音记录和AI工具的使用反思」

- [x] ~~**流水线 A 也有同样的并发缺陷**~~（2026-10-06 随定时任务一起修掉，见「流水线 A 每日定时」）：这次的锁只护 text inbox。音频那条（transcribe → refine，共用 `.refined_ledger.json`）两个进程同时跑同样会互相踩，只是这次没触发。修法同 C，把 `_inbox_lock()` 抽成共用工具即可（2026-08-06 Bear 决定先只修 C）

- [ ] Chunk long audio before transcription (support recordings > 30 min)

- [ ] Post-refinement character count validation with auto-retry if content shrinks > 15%

- [ ] iPhone Voice Memo `.m4a` filename pattern support（当前需手动重命名为 `YYYYMMDD-N.m4a` 格式）。2026-10-15 补充：Voice Memos 导出的 `Recording N.m4a` 被**静默跳过**（Step 1 只打一行 skipped），而且文件时间是导出时间，录制时间拿不到

- [ ] **单日 refine 超 max_tokens 会卡死整天**（2026-10-15 发现）：10-13 NZVC 的 5 段长活动转录留在 `transcripts/`，当天 refine 输出超过 64000 tokens，连挂 4 次，把同一天 3 段正常的 Plaud 口述也压在 capture 里。当天处理：长活动录音改走 `23_Meetings/` 会议笔记，已处理的转录挪进 `transcripts/_routed_to_meetings/`（refine 不递归扫描），重跑后 13 号正常写入。代码未改；可选修法是 refine 按 token 预算分批，或超长单段直接拒收并提示改走会议笔记

- [ ] **清死代码**（2026-08-24 开工检查发现）：`share_pipeline.py`（v1.2 的轻量版）和 `share_to_linkedin.py` 早在 v1.3 就被 `share_to_social.py` 取代，两个文件仍留在仓里；`README.md:147` 还把 `share_pipeline.py` 列为「从每日笔记存到 Content Vault（轻量版）」，会误导下一个来读的人（包括未来的 Claude）

- [x] ~~**两个 launchd 启动脚本没纳管**~~（2026-08-24 当天纳管）：见下方「launchd 启动脚本纳管」
