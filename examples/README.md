# 最小调用示例

以下合成文本只展示接口。假定 `source.txt` 第一行为 `Results`，第二行为 `At 25 °C the measured voltage was 2.0 V.`。案例文件为 `{"case_id":"demo","output_contract":{"sections":"array","claims":"array"}}`。

按 Schema 写出笔记。原章节标题是 `Results`，主张保留 `25 °C` 的条件和 `2.0 V` 的结果，来源指到 `source.txt` 第 2 行并照录该句。将主张记为原文报告，缺失的测量方法或样本数列为未报告。

```sh
python scripts/validate_note.py paper-note.json --check-files
python scripts/assemble_result.py case.json paper-note.json result.json
```

下面是示例输出摘录。

```json
{
  "case_id": "demo",
  "status": "success",
  "sections": [{"title": "Results", "claim_ids": ["C1"]}],
  "sources": [{"evidence_id": "E1", "quote": "At 25 °C the measured voltage was 2.0 V.", "locator": {"kind": "markdown_line", "line_start": 2, "line_end": 2}}]
}
```
