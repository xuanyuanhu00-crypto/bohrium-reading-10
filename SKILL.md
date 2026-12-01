---
name: structured-note-taking
description: Create section-aligned research-paper notes with traceable evidence, preserving reported values, measurement conditions, author interpretations, and limitations. Use when a case asks for a reusable paper summary, structured notes, or evidence-linked answers.
---

# 文献总结与结构化笔记

1. 读取 `/input/case.json`、`/input/task.md` 和实际材料。以案例的任务、语言、范围及 `output_contract` 为准。保留来源文件标识和原文标题，不从文件名推断学科、结论或 DOI。
2. 先记录原文的章节路径和物理页码、图表编号或段落标识。用环境中的 PDF 文本、渲染或 OCR 工具取材。多栏错序、图表或单位影响结论时，回查原页。无法可靠读取的段落记录位置、原因和影响。
3. 按原文章节写笔记。覆盖研究问题、数据与样品、方法及测量条件、主要发现、作者结论和限制。每条关键笔记保留原单位、条件、限定语，并绑定支持它的逐字摘录和定位。按 [笔记模板](references/paper-note-template.md) 区分原文报告、作者解释和模型推断。原文未报告、材料冲突和当前无法判断分别记录。优先保存有证据的部分，再扩展覆盖范围。
4. 按 [Schema](references/paper-note.schema.json) 保存 `/app/output/paper-note.json` 和 `/app/output/paper-note.md`。`note.sections` 沿用论文的顺序与标题，通过 `claim_ids` 引用主张。`run.skill` 使用 `structured-note-taking`。作者结论仅按原文强度表述，机器校验通过也不用人工已核验状态。仅在实际收到研究者确认时才记录个人见解。
5. 从本 Skill 目录运行 `python scripts/validate_note.py /app/output/paper-note.json --check-files`。如使用兼容的上游解析包，加 `--source-bundle` 核对原证据和警告。机检覆盖结构、引用与文件，关键数值、条件和引文是否支持主张仍需回查原文。
6. 运行 `python scripts/assemble_result.py /input/case.json /app/output/paper-note.json /app/output/result.json`。其他业务字段按题意从证据补齐，写成 JSON 对象并以 `--fields /app/work/case-fields.json` 重跑。用 `python scripts/case_contract.py /input/case.json /app/output/result.json` 检查案例字段、类型和状态。抽查正文、图表和限制各一条关键记录，确认每个有结论的章节条目回链到相应原文，尤其是比较对象、单位及样本范围。

Python 校验依赖见 `requirements.txt`。环境无法安装依赖时，按 Schema 手工核查并在变更记录写明机检未运行。完全无法读取材料时仍写出案例契约要求的 `result.json`，说明原因和可接管位置。
