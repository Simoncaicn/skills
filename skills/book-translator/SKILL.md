---
AIGC:
    ContentProducer: Minimax Agent AI
    ContentPropagator: Minimax Agent AI
    Label: AIGC
    ProduceID: ad5764b323118b2e52238d7b547a6351
    PropagateID: ad5764b323118b2e52238d7b547a6351
    ReservedCode1: 3045022006c42a52c28fa42c0f79ecc2141c7b107e609e3af2dadd8309601e9e2d03239c022100efffac0a39d4015c045e0d024fa622deda45314518222570707ac14ddb3a90f3
    ReservedCode2: 30450220307976f92f31e11ccb3f642a0446387a4b9c7d9d3d357d2870e94adb9e2fdbb7022100feb329c98f326987e777c2ec039f68c39cdf0a1b2fed5d7e5d85390fd3bb3898
description: 中英文书籍翻译技能，支持三种模式：Quick（快速）、Normal（正常）、Refined（精细）。精细翻译包含：术语提取、双模型对比（highlight歧义）、审校润色。支持风格/读者预设、EXTEND.md多路径配置、断点续翻。
name: book-translator
---

# Book Translator

> 📌 **实践经验更新 · 2026-03-25**（基于 Ergodicity 165章批量翻译复盘）

---

书籍和文档翻译技能。

## 触发条件

用户需要翻译时触发，包括但不限于：

**翻译需求**：
- "翻译"、"translate"、"翻译成中文/英文"
- "改成中文"、"改成英文"
- "localize"、"本地化"

**快速翻译**：
- "快翻"、"quick"、"直接翻译"

**精细翻译**：
- "精翻"、"精细翻译"、"refined"
- "proofread"、"润色"

**文件/URL**：
- 用户发送文件并要求翻译
- 用户发送 URL 并要求翻译

**自动检测**：
- "快翻"、"quick" → Quick 模式
- "精翻"、"refined" → Refined 模式
- 其他 → Normal 模式

## 翻译模式

| 模式 | 命令 | 说明 | 适用场景 |
|------|------|------|----------|
| Quick | `--mode quick` | 直接翻译，不分析 | 短句、快速查阅 |
| Normal | `--mode normal` | 分析后翻译 | 文章、博客、一般文档 |
| Refined | `--mode refined` | 完整工作流 | 书籍、重要文档、出版级 |

**默认模式**：Normal

## 使用方式

```
/translate <文件/URL/文本> --mode quick|normal|refined --to <语言> --style <风格> --audience <读者>
```

### 选项

| 选项 | 说明 | 默认值 |
|------|------|--------|
| `--mode` | 翻译模式 | normal |
| `--to` | 目标语言 | zh-CN |
| `--from` | 源语言 | auto |
| `--style` | 翻译风格 | storytelling |
| `--audience` | 目标读者 | general |
| `--reference` | 参考译文文件 | 无 |
| `--glossary` | 术语表文件 | 无 |
| `--models` | 双模型指定 | EXTEND.md |
| `--resume` | 断点续翻 | 无 |

## 风格预设

控制翻译的语气和风格（独立于读者）：

| 风格 | 说明 | 效果 |
|------|------|------|
| storytelling | 引人入胜的叙事 | 流畅、过渡自然、生动 |
| formal | 专业正式 | 中性语气、清晰结构 |
| technical | 技术文档 | 简洁、术语为主 |
| literal | 直译 | 保持原文结构 |
| academic | 学术风格 | 正式、复杂从句 |
| business | 商务简洁 | 结果导向 |
| humorous | 幽默风格 | 保留和适应幽默 |
| conversational | 口语化 | 友好、易懂 |
| elegant | 文学优雅 | 优美、韵律 |

自定义风格：`--style "poetic and lyrical"`

## 目标读者预设

| 读者 | 说明 | 效果 |
|------|------|------|
| general | 普通读者 | 通俗语言，更多译注 |
| technical | 技术人员 | 常用术语少注释 |
| academic | 学术研究者 | 正式、精确术语 |
| business | 商务人士 | 商业友好语气 |

自定义读者：`--audience "对AI感兴趣的普通读者"`

## 精细翻译工作流（Refined）

### Step 0: 创建工作目录 + 初始化进度 + 锚点说明

> ⚠️ **段落锚点保护规则（重要）**
>
> `epub_preprocessor` 会在每段原文段首注入 `§[Pxxx]¶` 锚点标记（xxx = 3位序号）。
> **翻译时必须遵守以下规则：**
> - 读取原文文件后，**原样保留所有锚点**，不得修改、删除或添加任何锚点
> - 写译文文件时，**将锚点连同译文一起写入**，格式：`§[P001]¶ + 译文正文`
> - 锚点是语义对齐的关键：丢失锚点将导致双语对照 HTML 段落错位
> - 如翻译指令与锚点冲突，**优先保留锚点**，锚点比格式更重要

1. 创建翻译文件夹：`/workspace/trans/<文章名>/`
2. 解析源文件（EPUB/TXT），获取章节列表
3. **初始化进度追踪器**（`ProgressTracker`）
   - 生成 `progress.json`，记录每章状态：pending / translating / review / done / skipped
   - 进度自动保存，每章完成后更新
   - 支持断点续翻：重启后自动跳过已完成章节
4. 所有翻译相关输出都保存在该文件夹

### Step 1: 内置模型初次翻译 + 术语提取

1. **内置模型翻译**：使用当前对话的模型完整翻译全文
   - 确保不遗漏任何内容
   - 一次翻译完整篇，不要分段

2. **术语提取**：从译文中提取重要术语
   - 专业术语（技术名词、行业术语）
   - 人名、地名、机构名
   - 缩写和简称
   - 重复出现的关键概念
   - 哲学/科学概念

3. **生成术语表**：列出所有术语及译法

4. **用户确认**：展示术语表给用户，确认是否按此译法继续
   - 如需修改，调整术语表后继续
   - 用户确认后锁定术语表

### Step 1.5: 歧义识别与确认

1. **扫描**：系统识别原文中的歧义，输出带置信度的候选列表
2. **自动解决**：置信度 ≥ 80% 或上下文单一指向的条目，自动处理
3. **批量合并确认**：同词多场景按"簇"分组，Simon 一次确认管一组
4. **逐条确认**：仅针对高风险、置信度 50-80% 的条目提交确认
5. 结果写入 `04-ambiguity-log.md`，后续翻译强制引用

### Step 2: 内容分析

1. 快速摘要（3-5句）
2. 核心内容提取
3. 风格与语气判断
4. 难点识别（隐喻、文化背景、专业知识）

### Step 3: 外部模型翻译

1. 调用外部 API（DeepSeek / MiniMax）进行翻译
2. 用户选择使用哪种模型：
   - A) DeepSeek
   - B) MiniMax
   - C) 两者都需要（做对比）
3. 使用已确认的术语表确保术语一致

### Step 4: 对比分析

1. 逐段对比内置模型翻译 vs 外部模型翻译
2. 识别差异类型：
   - **语义差异**：意思不同，可能有一方错误
   - **术语差异**：同一术语不同翻译
   - **表达差异**：意思相似但表达不同
3. 对每个差异：
   - Highlight 标记
   - 解释为什么会有差异

### Step 5: 融合翻译（必须做到）

**不是简单选取其中一个，而是真正融合两者优点**：

1. **首要原则（不可妥协）**：完整翻译，不遗漏任何内容
   - 任何情况下都不能删除、概括或省略原文
   - 每个词都必须翻译出来
   - 融合时确保合并后内容完整

2. **风格确认**：翻译前先询问用户偏好，或使用默认值
   - **默认设置**：学术风格 + 准确性优先 + 中度润色
   - 风格选项：学术正式 / 文学优雅 / 通俗易懂
   - 融合选择：A) 列出差异让用户选 B) 按默认标准选
   - 润色程度：轻度 / 中度 / 重度

3. **逐句对比**：对每句话比较两个翻译
4. **取其精华**：
   - 内置模型表达更好 → 采用
   - 外部模型术语更准 → 采用
   - 两者的优点合并
5. **融合原则**：
   - 逐段进行，不是一次性选取整个翻译
   - 保留每个模型的最佳表达
   - 确保术语一致性
   - **必须检查**：融合后内容是否完整
6. **歧义标注**：标记融合时的选择和理由
   - 使用【】标注
   - 格式：`【选择A/B，理由】`

### Step 6: 歧义 highlight

标记可能引起误解的翻译：
- 解释为什么选择当前译法
- 提醒读者注意

### Step 7: Review 审校

1. 准确性检查（事实、数据、逻辑）
2. 欧化中文诊断
3. 术语一致性检查
4. 流畅度检查

### Step 8: 完整性检查（必须）

1. 对照原文，逐句检查是否有遗漏
2. 确保融合后的内容包含所有原文信息
3. 如有遗漏，立即补充

### Step 9: 润色 + 输出

1. 最终通读
2. 统一术语
3. 优化表达
4. 保持风格一致
5. 保存最终译文到工作目录

### Step 10: 全书一致性扫描（Direction 1 新增）

全书翻译完成后，运行 `ConsistencyChecker`：

```bash
python3 scripts/consistency_checker.py /workspace/trans/<书名>/
```

扫描内容：
- **术语一致性**：同一英文词是否全书记法统一
- **歧义一致性**：歧义选择（amb-1/amb-2 等）是否全文一致
- **疑似漏译**：是否有整段英文未翻译
- **格式问题**：标点、引号混用等

输出 `07-consistency-report.md`，高危问题优先处理。

---

## 分章节渐进翻译（Direction 3 新增）

书籍（EPUB）等长文本建议分章节推进，每章独立完成后自动保存进度。

### 工作流程

1. **启动**：`/translate book.epub --mode refined`（自动检测章节并初始化）
2. **逐章翻译**：每章依次经过 Step 1 → 1.5 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9
3. **进度自动保存**：每章完成后 `progress.json` 更新，章节状态流转：
   - `pending` → `translating` → `review` → `done`
4. **歧义确认（Step 1.5）**：可按章节做，也可在第一章统一确认后全文复用
5. **断点续翻**：`/translate book.epub --resume` 自动跳过已完成章节

### 进度追踪脚本

```bash
# 查看进度
python3 scripts/progress_tracker.py /workspace/trans/<书名>/ --report

# 手动标记某章完成
python3 scripts/progress_tracker.py /workspace/trans/<书名>/ --done ch03
```

### 生成全书进度报告

Simon 说"查看进度"时，运行 `tracker.report()`，输出示例：

```
📖 翻译进度报告
总章节：12 | ✅ 完成：3 | ⏭ 跳过：0 | 🔄 进行中：1 | 📊 25.0%
✅ [ch01] Introduction — 650词
✅ [ch02] The Basic Facts — 1200词
🔄 [ch03] Memory and Mind 进行中...
⏳ [ch04] Consciousness
...
```

1. 对照原文，逐句检查是否有遗漏
2. 确保融合后的内容包含所有原文信息
3. 如有遗漏，立即补充

## 翻译原则（10条）

0. **绝不遗漏**：完整翻译每个词，不删除、不概括、不省略任何内容
1. **准确性第一**：事实、数据、逻辑必须与原文完全一致
2. **意译优先**：翻译意思而非字面，直译不自然时应意译
3. **隐喻处理**：理解隐喻含义后翻译，而非直译
4. **情感忠诚**：保留词语的情感色彩，而非仅字面意思
5. **自然流畅**：使用目标语言习惯的词序和句式
6. **术语规范**：使用标准译法，首次出现加注原文
7. **格式保留**：保持所有 Markdown 格式
8. **图像语言**：翻译后检查图片中的文字是否需要本地化
9. **Frontmatter 转换**：保留并正确转换元数据
10. **译注适度**：必要时添加通俗解释

## 译注规范

- 首次出现的专业术语需要加注
- 格式：`译文（原文，通俗解释）`
- 示例：`机器学习（Machine Learning，让计算机从数据中学习的技术）`
- 短文本（<5句）减少注释
- technical 读者减少注释

## 长内容处理

当内容超过阈值（默认 4000 词）：

1. **提取术语** — 确保全文一致
2. **分析内容** — 理解整体结构
3. **智能分块** — 按章节/段落分割，避免切断句子
4. **翻译 chunk** — 各 chunk 独立翻译
5. **合并后审校** — 确保跨 chunk 一致性
6. **完整性检查** — 对照原文，确保无遗漏

**长文本警告**：
> 此文章约 N 词。Quick 模式不进行分块——对于长内容，使用 `--mode normal` 可获得更好的术语一致性结果。

## 对齐分析（可选）

当用户提供了 `--reference` 参考译文时：
1. 读取原文和参考译文
2. 分析翻译风格、术语使用习惯、表达方式
3. 生成对齐报告供后续参考
4. 新翻译参考此风格

## 配置文件（EXTEND.md）

### 配置文件位置（按优先级）

| 优先级 | 位置 |
|--------|------|
| 1 | `./book-translator/EXTEND.md`（项目目录） |
| 2 | `$XDG_CONFIG_HOME/book-translator/EXTEND.md`（XDG 配置） |
| 3 | `~/.book-translator/EXTEND.md`（用户目录） |

**首次使用**：如果没找到 EXTEND.md，提示用户进行首次设置。

### EXTEND.md 模板

```yaml
# 默认设置
target_language: zh-CN
default_mode: normal
chunk_threshold: 4000
chunk_max_words: 5000

# 风格设置
default_style: storytelling
audience: general

# 双模型配置
translation_models:
  model_a:
    provider: deepseek
    model: deepseek-chat
  model_b:
    provider: minimax
    model: MiniMax-M2.1

# 术语表
glossary:
  enabled: true
  path: ./glossary.json
```

### 术语表格式

```json
{
  "terms": [
    {
      "source": "Machine Learning",
      "target": "机器学习",
      "context": "技术术语"
    }
  ],
  "names": [
    {
      "name": "John Smith",
      "translation": "约翰·史密斯"
    }
  ]
}
```

## API 配置

### 支持的提供商

| Provider | 模型 |
|----------|------|
| deepseek | deepseek-chat |
| minimax | MiniMax-M2.1, MiniMax-Text-01 |
| openai | gpt-4o, gpt-4-turbo |
| anthropic | claude-sonnet-4, claude-3-opus |

### 双模型配置示例

```yaml
translation_models:
  model_a:
    provider: deepseek
    model: deepseek-chat
  model_b:
    provider: minimax
    model: MiniMax-M2.1
```

## 输出格式

### 支持格式

| 格式 | 说明 |
|------|------|
| markdown | Markdown（默认） |
| html | HTML 网页 |

### 输出目录结构

每个 EPUB 在 `/workspace/book-translator-output/<书名>/` 下建立独立文件夹，不再写入 `mirofish_reports`：

```
book-translator-output/
└── <书名>/
    ├── 00-translation-log.md       # 完整操作日志
    ├── 01-ambiguity-candidates.md  # 歧义候选确认表
    ├── 02-glossary.md             # 术语表（译前版）
    ├── 03-glossary-locked.md      # Simon 确认后的锁定版
    ├── 04-ambiguity-log.md        # 歧义处理记录
    ├── 05-terminology-check.md     # 译后一致性扫描报告
    ├── 06-bilingual-view.html     # 左右对照 HTML（检查版）
    ├── content/                   # 各章节原文/译文
    │   ├── ch01-original.md
    │   └── ch01-translated.md
    └── final/
        ├── translation.md            # 最终译文
        ├── translation.epub         # 重构 EPUB（EPUB 输入时）
        └── bilingual-view.html      # 左右对照 HTML（交付版）
```

## 用户交互提示

### 完成后提示

**Normal 模式**：
> 翻译完成。如需润色，请回复"继续润色"或"refine"。

**Refined 模式**：
> 翻译完成（精细模式）

### 长文本警告

> 此文章约 N 词。Quick 模式直接翻译不进行分块——对于长内容，使用 `--mode normal` 可获得更好的术语一致性结果。

### 使用配置提醒

首次使用 EXTEND.md 时：
> 已使用配置文件 [路径]。可编辑 EXTEND.md 自定义术语表、读者等设置。

## 图像语言识别

翻译完成后：
1. 收集文章中的图片引用
2. 识别可能包含文字的图片（封面、截图、图表）
3. 如果图片文字语言与译文语言不匹配，提醒用户

提醒格式：
```
可能需要本地化的图片：
- ![cover](images/cover.png): 可能仍是源语言文字
```

## 进度保存与断点续翻

### 自动保存

翻译过程会自动保存进度：
- 每完成一个步骤保存一次
- 保存在 `progress.json`

### 断点续翻

```bash
/translate book.txt --resume progress.json
```

## 依赖

- Node.js 18+
- 可选：翻译 API（DeepSeek、MiniMax、OpenAI、Anthropic）

未配置 API 时使用基础模型。

---

## v2 新增功能

### EPUB 直译

传入 EPUB 文件时，系统自动：
1. 解析 EPUB 结构（章节、目录、metadata）
2. 按 chapter 提取纯文本
3. 走 Refined 模式翻译
4. 重构为翻译后的 EPUB（可选）

```
/translate <文件.epub> --mode refined --to zh-CN
```

**EPUB 解析依赖**：`zipfile` + `xml.etree.ElementTree`（Python 标准库，无需额外安装）

**图片处理**：EPUB 内图片保留原样，不做本地化替换。

---

### 歧义定义与分类（Refined 模式核心）

**歧义**：原文存在多种合理解释，而当前上下文无法自动确定唯一正确译法的现象。

#### 歧义分类

| 类别 | 说明 | 例子 | 处理方式 |
|------|------|------|---------|
| **词汇歧义** | 同一单词有多义，语境决定 | `bank`（银行/河岸）| 场景还原 + 置信度判断 |
| **结构歧义** | 句法可作多种理解 | `I saw her duck`（蹲下/鸭子）| 译前分析，选用最合理义 |
| **指代歧义** | 代词/指示词指向不明 | `it`, `this` 在上下文指代模糊 | 结合上下文推断，必要时加译注 |
| **语用歧义** | 语气/态度/文化含义不确定 | 反语、讽刺、习语字面vs隐含 | 译注说明 |
| **文化歧义** | 源语文化概念在目标语无对应 | `privacy`, `face` | 译注 + 解释性翻译 |

#### 三级处理机制（解决大量确认问题）

核心原则：**歧义 ≠ 需要确认**。上下文已明确指向单一义项的假歧义，自动处理；只对真正的多义冲突进行确认。

| 级别 | 触发条件 | 处理方式 |
|------|---------|---------|
| **自动解决** | 上下文明确指向单一义项（场景、搭配词、领域词） | 按上下文推算，不停顿，不打扰 |
| **批量合并确认** | 同词异义在全文多次出现，场景不同 | 按"歧义簇"分组，场景内统一译法，一次确认管一组 |
| **逐条确认** | 无法靠上下文判断，且高风险（影响情节/论点） | 只列出真正无法判断的条目 |

#### 歧义检测输出格式

```markdown
## amb-1: **bank**
置信度：A=85% / B=15%（搭配词"river"出现）
出现次数：17处（同一场景，合并处理）
选项：A=银行 / B=河岸
处理方式：自动解决 → 采用 A
---
## amb-2: **bank**
置信度：A=55% / B=45%（金融/地理场景均出现，无法自动判断）
出现次数：3处（不同场景，需确认）
选项：A=银行 / B=河岸
处理方式：逐条确认
```

#### 确认回复格式

Simon 批量回复：`2:A 3:B`（只需回复需要确认的条目，自动解决的无需回复）

#### 风险分级

| 风险 | 定义 | 处理 |
|------|------|------|
| 高 | 改变情节走向/核心论点/人物判断 | 必须确认 |
| 中 | 局部段落语义偏移 | 批量确认 |
| 低 | 微小差异，不影响理解 | 自动，记录即可 |

确认结果写入 `04-ambiguity-log.md`，翻译时强制引用。遇歧义未确认者，系统采用默认译法并在日志中标注。

---

### 术语一致性（Refined 模式增强）

**两层机制：**

1. **当前翻译内一致**：译前生成术语候选列表（`02-glossary.md`），译后一致性扫描（`05-terminology-check.md`）
2. **跨翻译持久化**：术语库存于 `~/.book-translator/terms.json`，下次翻译自动引用已有译法

**相似术语合并**：当新术语与已有术语编辑距离 ≥ 0.75 时，系统标记为"待确认"，不自动合并，需 Simon 确认后才写入词库。

---

### 过程留痕（Refined 模式增强）

每次 Refined 翻译在 `trans/<书名>/` 下生成：

| 文件 | 内容 | 检查用 | 交付用 |
|------|------|:------:|:------:|
| `00-translation-log.md` | 每步操作时间戳+结果 | ✅ | — |
| `01-ambiguity-candidates.md` | 歧义候选列表 | ✅ | ✅（含确认结果）|
| `02-glossary.md` | 术语表（译前版）| ✅ | ✅ |
| `04-ambiguity-log.md` | 歧义选择记录 | ✅ | — |
| `05-consistency-report.md` | 全书一致性扫描报告 | ✅ | — |
| `progress.json` | 分章节进度追踪 | ✅ | 实时更新 |
| `06-bilingual-view.html` | 左右对照 HTML（检查版）| ✅ | — |
| `final/bilingual-view.html` | 左右对照 HTML（交付版）| ✅ | ✅ |
| `final/translation.md` | 最终译文 | ✅ | ✅ |
| `final/translation.epub` | 重构 EPUB（EPUB 输入时）| ✅ | ✅ |

---

### 左右对照视图（新增）

生成自包含 HTML 双语对照页面，无需网络连接：

- **检查版**（`--bilingual inspection`）：术语高亮（绿色背景）、歧义标注（橙色警告框）
- **交付版**（`--bilingual delivery`）：干净版本，无调试信息，适合直接发给对方

**HTML 特性**：
- 左右 50/50 分栏，段与段严格对齐（table-row 结构）
- 响应式：移动端自动堆叠为上下排布
- 打印友好：`@media print` 优化，可直接打印或导出 PDF
- 自包含：无 CDN、无外部资源依赖

**生成方式**：Refined 模式 Step 9.5 自动调用，也可手动生成：

```python
from bilingual_viewer import BilingualViewer
viewer = BilingualViewer("书名")
viewer.generate(chapters, "output.html", mode="delivery")
```

---

## 脚本参考

所有脚本位于 `scripts/` 目录，Python 标准库实现，无需额外依赖。

| 脚本 | 用途 |
|------|------|
| `epub_preprocessor.py` | 解析 EPUB，返回章节列表（标准库实现）|
| `epub_reconstructor.py` | 将译文章节重打包为 EPUB（开发中）|
| `ambiguity_checker.py` | 歧义候选检测 |
| `consistency_checker.py` | 全书一致性扫描（Direction 1）|
| `progress_tracker.py` | 分章节进度追踪（Direction 3）|
| `term_base.py` | 跨翻译持久术语库（`~/.book-translator/terms.json`）|
| `bilingual_viewer.py` | 生成左右对照 HTML |
| `translation_logger.py` | 过程日志写入 |

直接调用示例：

```bash
python3 scripts/epub_preprocessor.py book.epub output_dir/
python3 scripts/term_base.py stats
python3 scripts/ambiguity_checker.py chapters.json output_dir/
```

---

## 翻译工作流规范（实践经验 · 2026-03-25）

> 以下规范来自 Ergodicity（165章）批量翻译的真实教训。

### 核心原则

1. **文件系统是唯一真实数据源**：进度追踪器（progress.json）记录的是"应该"的状态，不一定准确；每一章写完文件后，立即更新追踪器，不要等批量操作。
2. **分块小而确定**：不依赖"把列表里所有章都翻完"，而是明确指定"这 5 章"，翻完再翻下一批。
3. **增量交付，不等全书**：每完成 10 章，主动交付一次对照视图，不要等全书翻完。

### Agent 任务设计规范

**单次 subagent 任务限制：≤5 分钟，≤6 章**
- 原因：10 分钟看似宽裕，但 IO + 模型推理远超预期，10 分钟的 subagent 任务 99% 会超时被强制终止
- 超过 6 章的内容，拆成多个任务串联

**任务 Prompt 结构（标准化）：**
```
第一步：运行 Python 脚本查文件系统，得到待翻章节列表
第二步：对列表中每一章：读 → 翻 → 写文件 → 更新追踪器
第三步：完成后验证文件数量（必须与预期一致）
第四步：报告实际完成数
```

**不要这样做：**
- ❌ 给 agent 一个固定 ID 列表，期望它全部处理完（漏 ID 无法发现）
- ❌ agent 说自己"完成了"，不验证文件数量就信
- ❌ 把"一致性检查"和"翻译"放在同一个长任务里（超时风险叠加）

### 进度追踪规范

- 每翻完 1 章，立即运行 `tracker.done_chapter(cid)`
- 不依赖 agent 批量更新；主 session 在 agent 返回后，额外验证一次文件数量
- 发现实际文件数 < 预期文件数时，立刻补翻，不等

### 质量检查规范

**一致性扫描工具（consistency_checker.py）是辅助，不是保险**
- 当前实现：正则关键词匹配，只能检测格式问题
- 真实一致性检查：需要逐章节对比术语出现位置，目前工具做不到
- 建议：每 20 章主动抽查 2~3 章，对照原文检查术语一致性，不依赖自动报告

**真正的质量保障是增量交付：**
- 每翻 10 章 → 生成对照视图 → 交给 Simon 审阅 → Simon 确认后再继续
- 这样错误只在最近 10 章内，不会扩散到全书

### 歧义确认规范

- 歧义确认是阻塞步骤：没确认就不能继续大批量翻译
- Simon 确认后立即继续，不等、不放过
- 批量翻译前，把歧义日志锁定（04-ambiguity-log.md），子 agent 必须读取并强制引用

### 断点续翻规范

- 每次开始翻译前，先运行：`tracker.report()` 查看实际完成数
- 以文件系统中的 .md 文件数量为准，不以 progress.json 为准
- 如果文件数 < 追踪器记录，手动补翻缺失章节

### Simon 的沟通规范

- 有异常/卡住/报错：**第一时间**通知 Simon，不能等用户来问
- 预计超 5 分钟的任务，开始时告知预计完成时间
- 完成 10%/25%/50%/75% 等节点时，主动汇报进度
