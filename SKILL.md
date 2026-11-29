---
name: paper-notes
description: 把真实科研论文 PDF 转成章节对齐、字段齐备、带证据锚点且可机检复核的结构化笔记（论文卡片＋章节笔记＋知识点清单）。当用户要求文献总结、论文阅读笔记、章节摘要、知识点提取、文献对比整理，或输入为论文 PDF/全文文本并要求解析、翻译、问答、提取时使用。不适用于：凭记忆脱离原文回答、撰写新综述正文、非论文类材料（专利/网页/报告按 references/edge-cases.md 的边缘情况处理）。
---

# paper-notes：文献总结与结构化笔记

将一篇真实论文转化为四类产物：**论文卡片**（统一字段）、**章节笔记**（与原文骨架对齐）、**知识点清单**（可检索条目）、**核验报告**（锚点机检结果）。设计目标对应四个问题：对得上（章节对齐）、留得住（字段完整含前提条件）、找得回（逐条锚点回链）、用得上（可检索可复用可机检）。

## 工作流程（必须按序执行）

### 0. 识别输入与任务边界
- 读取任务说明（Harbor 运行时为 `/input/task.md` 与 `/input/case.json`；交互使用时为用户直接给出的 PDF 与要求）。
- 确认：论文文件路径、任务要求的输出字段（output_contract）、语言、篇幅。**不要凭文件名或领域标签假设内容**，以实际提取的文本为准。
- 若 case.json 含 output_contract，其字段必须原样出现在最终 `result.json` 中。

### 1. 提取分页文本
运行 `scripts/extract_pages.py <论文.pdf> <work/pages.json>`（Harbor 下工作目录为 `/app/work`）。
- 优先 pdftotext（-layout），缺失时回退 pypdf；两者都不可用 → 状态记 `partial`，原因写明。
- 检查输出统计：`low_text_pages` 超过总页数 1/3 → 判定疑似扫描件，转 OCR 工具或将状态记为 `partial` 并说明（详见 references/edge-cases.md）。
- 加密/权限受限无法提取 → 状态 `cannot_judge`，说明原因，不编造内容。

### 2. 建立章节地图
运行 `scripts/detect_sections.py <work/pages.json> <work/sections.json>`。
- 该脚本给出启发式结果，**必须人工（Agent）对照正文核对**：补漏检标题、删误判（表格行、页眉）、确认层级与页码。
- 双栏错序导致标题位置异常时，以版面页码为准并在笔记中注明（edge-cases.md）。
- 超长文（>40 页或提取字符 >20 万）按章分批处理，每批完成后即时落盘，避免上下文溢出（edge-cases.md）。

### 3. 填写论文卡片
以 `assets/paper-card.template.md` 为骨架，字段定义与填写规则见 `references/field-dictionary.md`。要点：
- 每个事实性条目必须带锚点，格式见 `references/anchor-format.md`。
- 关键数值（性能指标、样本量、条件参数）必须同时带逐字引文 `｜引文："…"`，引文自 pages.json 复制，不得改写。
- 论文未报告的内容写"未报告"，不得留空或推测填补；主张强度沿用原文措辞层级（证实/表明/初步表明/展望）。

### 4. 撰写章节笔记
以 `assets/section-notes.template.md` 为骨架，**按论文自身章节顺序**逐节提炼目的—方法—结果—结论，并用一句话保留节间承接关系（"承接上节…"）。禁止脱离原文结构套用通用摘要模板。

### 5. 提取知识点清单
按概念/变量/方法/结论四类拆成可检索条目（模板同 paper-card 第 9 节）。规则：术语首次出现给全称＋缩写；同义表述归并为一个条目并列出别名；条目间矛盾不得并存，须并置出处与差异。

### 6. 机检锚点
运行 `scripts/check_anchors.py <笔记.md> <work/pages.json> [work/sections.json]`。
- 退出码非 0 → 逐条修复 MISMATCH（改锚点到实际页）与 NOT FOUND（引文不逐字则改为逐字，或删除引文并降级该条可信度），直至通过。
- 报告中的覆盖率（无锚点条目数）写入 result.json 的 verification 字段。

### 7. 输出与状态
- 产物写入输出目录（Harbor：`/app/output`；交互使用：用户指定目录）：`notes.md`（卡片＋章节笔记＋知识点）、`sections.json`、`result.json`。
- `result.json` 结构见 `references/output-contract.md`；状态取值 `success / partial / cannot_judge / refused`，并附原因、未报告项、不确定性、需人工确认项。

## 诚实性硬规则
1. 未报告 → 写"未报告"；无法判断 → 写明原因；材料冲突 → 并置双方及出处。三者不得写成事实。
2. 引文必须逐字来自提取文本；机器核验未通过的锚点不得宣称"已核对"。
3. 部分完成也必须产出可用的部分结果，并标明覆盖范围与缺口。
4. 不编造软件状态、文献元数据、数值或图表内容；图表无法提取时写"图 N 内容未提取，需人工查看原 PDF 第 N 页"。

## 异常处理速查
扫描件、加密文档、双栏错序、图表/公式缺失、超长文、非中英文论文、综述 vs 研究论文的字段适配：见 `references/edge-cases.md`。

## 资源清单
- `scripts/extract_pages.py`：分页提取 PDF 文本（stdlib＋pdftotext/pypdf）。
- `scripts/detect_sections.py`：启发式章节标题检测（中英文）。
- `scripts/check_anchors.py`：锚点页码与引文逐字机检。
- `assets/paper-card.template.md`、`assets/section-notes.template.md`：笔记模板。
- `references/field-dictionary.md`：字段字典（机器可判 vs 需人工确认）。
- `references/anchor-format.md`：锚点语法规范。
- `references/edge-cases.md`：异常与边缘情况处置。
- `references/output-contract.md`：result.json 规范。
- `examples/`：完整调用示例（非正式测试结果）。
