# plan-first

让 AI 编码助手从需求和验收出发，按风险选择规划深度，再分批设计、实现、测试和交付。每个已完成事项都能追到对应的成果与验证记录。

[v0.6.0 安装包](https://github.com/ztian11/plan-first/releases/download/v0.6.0/plan-first.zip) · [文档模板](./references/plan-template.md) · [完整示例](./examples/example-plan.md) · [变更记录](./CHANGELOG.md) · [MIT](./LICENSE)

**English overview** — plan-first is an instruction-based skill for coding agents. It scales planning to risk, connects requirements to design and tests, and tracks delivery evidence across iterations. Full plans are saved under the project’s `plans/` directory by default. Templates and examples are written in Chinese.

## 快速开始

1. 下载并解压 `plan-first.zip`，或使用对应版本的源码。
2. 按下方安装步骤，把包含 `SKILL.md` 的目录安装到宿主的 Skill 目录。
3. 在目标工程中调用 `plan-first`，给出要完成的事情和已有约束。
4. 查看生成的需求正文、待确认事项和计划文件路径，再按已确认范围实施。

在支持 `$` 调用的 Codex 客户端中，可以这样开始。

```text
$plan-first 为博客增加账号登录和评论功能。
面向博客读者，支持桌面 Chrome，先在开发环境验收。
请先给完整需求文档和实施计划，保存到 plans/。本次只交付计划。
```

## 工程实施流程

[ISO/IEC/IEEE 12207:2026](https://www.iso.org/standard/90219.html) 描述软件从构想到运行、维护和退役的生命周期过程，允许并行、迭代和增量应用。[IEEE SWEBOK](https://www.computer.org/education/bodies-of-knowledge/software-engineering/topics) 涵盖需求、架构、设计、构建、测试、运行、维护、配置管理和质量等知识领域。下表是本项目把这些活动用于编码助手的方式，按实际交付目标选择。

| 活动 | 需要回答的问题 | 可检查的结果 |
|---|---|---|
| 目标与现状 | 谁遇到什么问题，现有系统如何工作？ | 使用场景、代码或环境证据、范围和约束 |
| 需求与验收 | 正常、异常和边界情况下怎样算达标？ | 需求 ID、验收项、尚未确定的规则 |
| 设计与验证准备 | 哪些模块和契约会变，如何权衡，如何及早验证？ | 关键决定、测试方法、风险及恢复路径 |
| 拆解与评审 | 哪些任务能并行，什么条件下可以开始？ | 依赖、前置验证、里程碑、可行性结论及确认范围 |
| 实现与集成 | 这次增量是否可用，有没有影响原有行为？ | 实际变更、代码评审、测试和缺陷复测结果 |
| 验收与交付 | 哪个版本在什么环境通过，交给谁使用？ | 逐项证据、运行说明、遗留风险和交接记录 |
| 发布与维护 | 发布后如何发现问题、停止或恢复？ | 授权范围内的发布记录、观测结果和后续事项 |

发现问题就回到受影响的活动。需求、代码、依赖或环境变化时，保留旧证据并重验失效项。安全、兼容性和数据保护按风险贯穿设计、实现与验证。涉及生产发布、维护或旧版本退役时才安排相应操作。

以博客项目为例，迁移文件已更新到 r2。旧预演没有检查索引，不能放行新脚本。此时先在隔离副本验证 r2，暂停依赖它的评论迁移，注册页提示仍可继续开发。[查看示例](./examples/example-plan.md)

## 按风险选择规划深度

| 场景 | 处理方式 |
|---|---|
| 目标明确的单点小修 | 直接处理并验证 |
| 局部改动需要交代步骤或取舍 | 轻量规划，简述做法和验证 |
| 依赖清楚、可回退的常规功能 | 标准规划，用短列表写目标与验收、方案、依赖、风险和验证 |
| 新项目、复杂联动、迁移、对外契约变化或生产操作 | 完整规划，使用六节需求正文和工程附录 |

只请求 PRD、设计、计划或评审时，交付所需结果即结束。即使只改一行，只要涉及高风险操作也要评估实际影响。已明确的实施授权可沿用，前置条件未满足时只暂停受影响的工作。

## 调用时自动更新

从 `0.6.0` 开始，支持运行本地脚本的 Agent 在调用时检查[最新正式版](https://github.com/ztian11/plan-first/releases/latest)。首次使用需安装带有 `scripts/` 的新版。v0.5.0 及更早的副本缺少更新入口，需要手动升级一次。仅向仓库推送提交或发布预发行版不会让安装副本升级。

- 需要 Python 3.9+、网络和对安装目录及其父目录的写权限。部分 Windows Python 无法读取系统证书时，使用系统自带的 `curl.exe`。更新指令由加载技能的 Agent 执行，纯文本、只读、禁止运行脚本或禁止联网的宿主继续用本地版本。没有后台服务。
- 只在当前安装目录操作。不同 Agent 共用一个目录时共享结果，独立副本分别在调用时检查。若需要固定版本，在启动宿主前设置环境变量 `PLAN_FIRST_AUTO_UPDATE=0`。
- 仅信任 `ztian11/plan-first` 的 GitHub Release。更新器读取公开版本元数据，仅在版本更高时下载 `plan-first.zip`。核对 GitHub 提供的 SHA-256、包内文件清单和版本，不向 GitHub 上传项目文件或对话。启用此功能意味着信任该仓库后续发布的技能指令和脚本。
- 发现受管文件有本地修改、源码仓库、符号链接、并发写入或校验失败时跳过。更新前在安装目录旁保留旧版 `plan-first-*.backup.zip`。写入异常会尝试恢复，返回 `recovery_required` 时按报告的备份路径修复。需要回退时先禁用更新，备份当前副本，将备份包中的 `plan-first/` 还原到原路径，保留自行添加的文件。
- 更新成功后 Agent 按指令重读新版。宿主如缓存了技能，可能需重新加载。可在安装目录运行 `python3 -I -B scripts/update.py --check` 只查版本，去掉 `--check` 可直接检查并应用更新。Windows 可用 `python` 或 `py -3`。

## 安装与升级

当前 Codex 官方文档列出的用户级 Skill 目录是 `~/.agents/skills/`，项目级目录是 `.agents/skills/`。以下命令使用用户级目录。已有安装应沿用实际加载路径进行升级，避免产生同名副本。其他宿主使用各自的 Skill 发现目录，并核对模板可以读取。[Codex Skill 文档](https://learn.chatgpt.com/docs/build-skills)

进入源码或解压包中的 `plan-first` 目录，确认该目录直接包含 `SKILL.md`，再执行对应系统的命令。

### Windows PowerShell

```powershell
$ErrorActionPreference = 'Stop'
$skillSource = (Get-Location).Path
$skillTarget = Join-Path $env:USERPROFILE '.agents\skills\plan-first'

if (-not (Test-Path -LiteralPath (Join-Path $skillSource 'SKILL.md'))) {
    throw '请先进入包含 SKILL.md 的 plan-first 目录。'
}
if (Test-Path -LiteralPath $skillTarget) {
    throw '目标已存在，请按下方升级说明先比较本地改动。'
}

New-Item -ItemType Directory -Path $skillTarget -Force | Out-Null
foreach ($name in @('SKILL.md', 'references', 'examples', 'scripts', 'LICENSE')) {
    Copy-Item -LiteralPath (Join-Path $skillSource $name) -Destination $skillTarget -Recurse
}
```

### macOS / Linux

```bash
(
    set -eu
    skill_source="$PWD"
    skill_target="$HOME/.agents/skills/plan-first"

    if [ ! -f "$skill_source/SKILL.md" ]; then
        printf '%s\n' '请先进入包含 SKILL.md 的 plan-first 目录。' >&2
        exit 1
    fi
    if [ -e "$skill_target" ] || [ -L "$skill_target" ]; then
        printf '%s\n' '目标已存在，请按下方升级说明先比较本地改动。' >&2
        exit 1
    fi

    mkdir -p "$skill_target"
    cp "$skill_source/SKILL.md" "$skill_source/LICENSE" "$skill_target/"
    cp -R "$skill_source/references" "$skill_source/examples" "$skill_source/scripts" "$skill_target/"
)
```

安装后检查目标目录直接包含 `SKILL.md`、`references/plan-template.md`、`references/plan-files.md`、`scripts/update.py` 和 `scripts/manifest.json`。在宿主中确认已发现 `plan-first`，更新未出现时重新启动宿主。[Codex Skill 文档](https://learn.chatgpt.com/docs/build-skills)

### 升级已有安装

先下载并解压新版本，查看变更记录，再比较新旧 `SKILL.md`、`references/`、`examples/` 和 `scripts/`。本地定制内容先备份或合并，再更新同一安装目录中的这些文件。`LICENSE` 随版本一并更新。

本项目早期安装说明使用过 `~/.codex/skills/plan-first/`。升级时以宿主显示的实际加载路径为准，检查新模板和主指令属于同一版本。将备用副本放在 Skill 扫描目录之外。

## 产出内容

完整规划是一份 Markdown 文件，由六节需求正文和工程附录组成。

| 部分 | 内容 |
|------|------|
| 1. 项目概览 | 当前问题、项目目标和预期结果 |
| 2. 目标用户与使用场景 | 谁使用、关键操作路径、重要例外 |
| 3. 呈现方式与支持终端 | 网页、App、API、CLI 等交付形态，使用入口、客户端和交付环境 |
| 4. 本期需求与范围 | 带编号的需求、业务规则及本期边界 |
| 5. 交付物与验收 | 最终可使用或接入的成果，以及可判定的验收条件 |
| 6. 待确认事项 | 未决问题、暂用假设及其影响 |
| 工程附录 | 现状、技术方案、任务依赖、验证与交付策略、评审、建议、变更和执行证据 |

需求编号关联验收项和实施任务。API、库和批处理按调用方、入口和输入输出描述。工程附录只保留适用内容，已有结论通过编号引用。[模板](./references/plan-template.md) · [博客登录示例](./examples/example-plan.md)

## 计划保存在哪里

保存位置依次采用用户指定路径、项目明确约定的目录、项目根目录下的 `plans/`。新计划使用日期和任务名命名。

```text
your-project/
└── plans/
    └── 2026-11-14-blog-login.md
```

单仓库以 Git 仓库根目录为基准，monorepo 默认共用仓库根目录的 `plans/`。无 Git 的项目使用已明确的项目目录。跨仓库任务选定一个主保存位置，并在文档中记录涉及的仓库。

同一任务持续更新原文件，在文档内记录版本。新的同名任务使用文件名后缀。每次创建或实质更新后，助手返回计划的绝对路径，方便打开和交接。

恢复任务时，优先使用用户给出的文件或交接路径，其次在项目规划目录中查找与任务匹配的计划。候选有多份时确认目标计划，再核对成果与验收记录。已有计划保留原路径，新计划默认使用 `plans/`。

| 请求类型 | 交付与保存方式 |
|----------|----------------|
| 完整规划与实施 | 保存需求正文和工程附录，记录执行进度 |
| 只写 PRD | 默认在会话中交付正文，要求文件时保存 |
| 轻量或标准规划 | 默认在会话交付，要求文件或跨会话交接时保存 |
| 没有可写位置 | 会话中交付，并说明保存状态及恢复所需材料 |

## 更多使用方式

**只写需求草稿**

```text
$plan-first 只写需求文档。我们要给售后和仓储系统提供批量查询订单状态的 API，
交付测试环境。查询上限和权限模型待定，先出一份可评审的草稿。
```

**常规功能从设计做到验证**

```text
$plan-first 给库存列表增加“只看缺货”，缺货指可用数不大于 0。
和现有关键词筛选同时生效，不改接口。在会话中简要规划后直接实现并跑相关测试。
```

**接着已有计划实施**

```text
$plan-first 继续 plans/2026-11-14-blog-login.md。
先核对已完成任务的成果和验收记录，再推进依赖已满足的任务。
```

**限定本期范围**

```text
$plan-first 按已确认的 v2 方案实施。终端和交付环境沿用该版本，
新增范围先更新需求和评审结论，再让我确认。
```

具体行为见[主指令](./SKILL.md)和[计划文件的保存与定位](./references/plan-files.md)。

## 仓库结构与版本

```text
plan-first/
├── SKILL.md
├── references/plan-template.md
├── references/plan-files.md
├── examples/example-plan.md
├── scripts/update.py
├── scripts/manifest.json
├── tools/package.py（仅源码）
├── tests/（仅源码）
├── README.md
├── CHANGELOG.md
├── CONTRIBUTING.md
└── LICENSE
```

`main` 保存开发中的最新内容，带版本标签的发布页提供固定版本和安装 ZIP。既有计划沿用原文件和编号，按需要补充设计与验证记录。[发布记录](https://github.com/ztian11/plan-first/releases) · [变更记录](./CHANGELOG.md)

## 反馈与贡献

反馈时请附上 Skill 版本、宿主、最小请求、预期行为和实际结果。涉及保存路径时附上脱敏后的目录结构，便于复现。欢迎用真实场景改进触发、规划和恢复规则。[提交 Issue](https://github.com/ztian11/plan-first/issues/new) · [贡献说明](./CONTRIBUTING.md)

本项目采用 MIT 许可证。[LICENSE](./LICENSE)
