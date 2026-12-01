# 文献总结与结构化笔记

参赛 Skill 从真实材料生成按论文原章节组织的笔记。JSON 按 ID 关联主张、页码或段落和逐字证据，Markdown 用于阅读和核查。原文报告、作者解释和模型推断在笔记中有独立类型。

## 调用与自查

1. 参照 `SKILL.md` 读取案例及材料，按 `references/paper-note-template.md` 保存 `paper-note.json` 和 `paper-note.md`，文件放在同一输出目录。
2. 安装依赖并执行机检与装配。

```sh
python -m pip install -r requirements.txt
python scripts/validate_note.py /app/output/paper-note.json --check-files
python scripts/assemble_result.py /input/case.json /app/output/paper-note.json /app/output/result.json
python scripts/case_contract.py /input/case.json /app/output/result.json
```

案例字段与默认字段不同或需要进一步归纳时，把按原文补齐的业务字段写入 `case-fields.json`，用 `--fields` 参数重跑装配。核对案例定义的字段类型、状态与出处。自查流程见 [最小示例](examples/README.md)。

## 适用范围

输入可以是可读取的论文 PDF、附真实段落定位的文本或兼容的解析 JSON。PDF 读取依赖环境工具。扫描件、缺页及无法归属的图表需回看原页或标为不确定。机检能找到断开的引用和不符 Schema 的结构，数值是否照录、引文能否支持结论需要回查材料。

笔记 Schema 与校验器沿用已有 Scientific Reading Partner，参赛包新增案例入口和 `result.json` 装配器。

开发期复验保留了原论文笔记及其父包证据。删除节级归属、把直接观测的支撑证据改成只有背景关系，两种变更都会被发现。最终 `sources` 同时列出证据锚点和对应主张 ID。
