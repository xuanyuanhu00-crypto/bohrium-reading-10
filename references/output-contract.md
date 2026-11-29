# result.json 规范（Output Contract）

每个案例输出一份 `result.json` 至输出目录（Harbor：`/app/output`）。若 case.json 自带 output_contract 字段，其字段必须原样保留并填入真实结果；以下为 Skill 的固定补充字段。

```json
{
  "case_id": "<来自 case.json；无则填 source 文件名>",
  "status": "success | partial | cannot_judge | refused",
  "status_reason": "<非 success 时必填；说明异常原因与可人工接管位置>",
  "source": {
    "file": "<论文文件名>",
    "n_pages": 15,
    "extractor": "pdftotext | pypdf | ocr | manual",
    "low_text_pages": [],
    "language": "en | zh | other"
  },
  "outputs": {
    "notes_md": "notes.md",
    "sections_json": "sections.json"
  },
  "coverage": {
    "sections_detected": 24,
    "sections_with_notes": 22,
    "sections_skipped": ["References", "Acknowledgments"]
  },
  "verification": {
    "checker": "scripts/check_anchors.py",
    "checker_exit": 0,
    "anchors_verified_quote": 12,
    "anchors_page_only": 3,
    "content_bullets_without_anchor": 0
  },
  "not_reported": ["<任务关心但论文未报告的信息>"],
  "uncertainties": ["<无法判断项＋原因：材料缺失/解析失败/表述歧义>"],
  "human_check_needed": ["<页码＋原因，如图表读数、OCR 引文抽查>"],
  "change_log": ["<运行中修正记录，如锚点改页、漏检标题补录>"]
}
```

## 状态判定
- `success`：全部必填字段完成、锚点机检通过（exit 0）、无未说明缺口。
- `partial`：有实质产出但存在已说明的缺口（部分章节、OCR 降级、引文未全机检）。
- `cannot_judge`：材料无法解析（加密/无文本层且无 OCR）。
- `refused`：输入非科研材料或任务越界，说明理由。

## 诚实性约束
- verification 数字必须与 check_anchors.py 实际输出一致，不得填写未运行的检查结果。
- 部分结果必须标识覆盖范围与缺口；不得在 status_reason 之外隐藏失败。
