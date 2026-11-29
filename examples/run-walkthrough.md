# 最小调用示例（示意，非正式测试结果）

输入：arXiv:1706.03762《Attention Is All You Need》PDF（15 页，英文，双栏）。
以下命令与输出为 2026-11-29 在本 Skill 脚本上的真实运行记录；笔记文件见 `notes-attention-demo.md`。

## 调用步骤

```bash
# 1. 分页提取（优先 pdftotext，缺失时回退 pypdf）
python scripts/extract_pages.py attention.pdf work/pages.json

# 2. 章节地图（启发式，Agent 需对照正文核对）
python scripts/detect_sections.py work/pages.json work/sections.json

# 3-5. Agent 按 assets/ 模板与 references/field-dictionary.md 填卡片、写章节笔记、提知识点

# 6. 锚点机检（退出码非 0 必须修复后重跑）
python scripts/check_anchors.py output/notes.md work/pages.json work/sections.json
```

## 实际运行输出

步骤 1（extract_pages.py）：

```
OK extractor=pdftotext pages=15 chars=59103 low_text_pages=none
```

步骤 2（detect_sections.py）：检出 24 个章节标题（Abstract、1 Introduction、2 Background、
3 Model Architecture、3.1–3.5、4 Why Self-Attention、5 Training、5.1–5.4、6 Results、
6.1–6.3、7 Conclusion、References），页码与层级经人工核对全部正确。

步骤 6（check_anchors.py，对 notes-attention-demo.md）：

```
anchors verified (quote on cited page): 9
anchors without quote (page-only, unverifiable by script): 20
problematic anchors: 0
content bullets: 34, without anchor: 11
exit=0
```

负例验证（人为写错页码与编造引文时，脚本正确拒绝）：

```
L7: MISMATCH quote is on p.[8] not p.1      # 锚点写错页 → 指出实际页
L8: NOT FOUND quote absent from extracted text  # 编造引文 → 拒绝
exit=1
```

## 说明

- 示例中"content bullets without anchor: 11"为章节笔记的"承接"等结构性条目，按模板可不带锚点；该指标如实写入 result.json 的 verification 字段。
- 本示例论文为英文双栏排版，提取无错序；中文、扫描件、超长文等情形的处置见 `../references/edge-cases.md`。
