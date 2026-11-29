# 论文卡片：Attention Is All You Need（示例，非正式测试结果）

> 阅读范围：全文　提取器：pdftotext　核验状态：已机检
> 页码口径：PDF 物理页序（arXiv:1706.03762v7，共 15 页）
> 说明：本文件为 Skill 最小调用示例的示意输出，展示字段与锚点格式，不代表平台固定案例的结果。

## 1. 题录
- 标题：Attention Is All You Need [p.1]
- 作者：Vaswani, Shazeer, Parmar, Uszkoreit, Jones, Gomez, Kaiser, Polosukhin [p.1]
- 出处：NeurIPS 2017（arXiv:1706.03762）[p.1]

## 2. 研究问题
序列转导模型均基于循环或卷积结构，存在顺序计算难并行、长程依赖路径长的固有缺陷；作者提出完全基于注意力机制、摒弃循环与卷积的架构是否可行。 [p.1-2 §1]

## 3. 数据与材料
- WMT 2014 英德（约 4.5M 句对）与英法（36M 句对）翻译基准，byte-pair 编码 [p.7 §5.1]
- 英文成分句法分析（Wall Street Journal，约 40K 句），小数据设定 [p.9 §6.3]

## 4. 方法条件
- 架构：编码器-解码器各 6 层，d_model=512，前馈内层 2048 维 [p.5 §3.3]｜引文："The dimensionality of input and output is dmodel = 512, and the inner-layer has dimensionality"
- 多头注意力 h=8，每头 d_k=64 [p.5 §3.2.2]｜引文："In this work we employ h = 8 parallel attention layers, or heads."
- 正则化：残差 dropout P_drop=0.1；标签平滑 ε_ls=0.1 [p.8 §5.4]｜引文："we employed label smoothing of value"
- 训练：8×P100 GPU 单机；base 模型 10 万步 / 12 小时；big 模型 30 万步 / 3.5 天 [p.7 §5.2]｜引文："trained the base models for a total of 100,000 steps or 12 hours."

## 5. 主要发现
- 英德翻译 28.4 BLEU（big 模型），超越此前最佳（含集成模型）2.0 BLEU 以上 [p.1]｜引文："achieves 28.4 BLEU on the WMT 2014 English-"
- 英法翻译 41.8 BLEU，单模型新纪录，训练成本仅为此前最佳的一小部分 [p.1]｜引文："establishes a new single-model state-of-the-art BLEU score of 41.8"
- big 模型训练仅 3.5 天 / 8×P100 [p.8 §6.1]｜引文："Training took 3.5 days on 8 P100 GPUs."
- 成分句法分析任务上（小数据）亦具竞争力，表明架构通用性不限于翻译 [p.9 §6.3]

## 6. 结论与主张强度
- 完全注意力架构可行且在质量与训练成本上均优（表明，有基准实测支持） [p.10 §7]
- 作者展望将其推广到文本以外的模态（展望，无实验支持） [p.10 §7]

## 7. 局限与未报告项
- 作者自述（推断）：小数据场景下架构优势受限，原文承认 "models have not been able to attain state-of-the-art results in small-data regimes" 的既有结论 [p.9 §6.3]
- 未报告：长文档（>句级）上的注意力复杂度对照实验；位置编码可学习替代方案的系统消融

## 8. 术语表
| 术语/缩写 | 全称或定义 | 首现锚点 |
|---|---|---|
| Self-Attention | 同一序列内部位置间的注意力机制 | [p.1] |
| Multi-Head Attention | h 个并行注意力头拼接后线性投影 | [p.5 §3.2.2] |
| BLEU | 机器翻译自动评价指标 | [p.8 表2] |

## 9. 章节笔记（节选，完整版应对 24 个检测章节全覆盖）

### §1 Introduction [p.2]
- 目的：指出 RNN 顺序计算的并行化瓶颈，引出"完全注意力"提案。 [p.2 §1]
- 结论：提出 Transformer 设想（提案性质）。 [p.2 §1]
- 承接：承接摘要的主张，为 §2 相关工作的注意力先行研究铺垫。

### §3.2.2 Multi-Head Attention [p.5]
- 方法：Q/K/V 线性投影至 h=8 头，各头独立 scaled dot-product attention 后拼接。 [p.5 §3.2.2]
- 结果：总计算量与单头全维注意力相当 [p.5 §3.2.2]
- 承接：在 §3.2.1 单头注意力基础上引入多头，作为后续实验的核心组件。

### §6.1 Machine Translation [p.8]
- 结果：big 模型 28.4/41.8 BLEU 双新纪录，训练成本最低 [p.8 §6.1]｜引文："Training took 3.5 days on 8 P100 GPUs."
- 承接：以 §5 的训练配置为条件，给出主张的核心证据。

## 10. 知识点清单
- C1｜概念：Self-Attention＝同序列内部位置相互关注的注意力，替代循环实现并行化 [p.1]
- V1｜变量：h＝注意力头数，本文取 8 [p.5 §3.2.2]
- V2｜变量：d_model＝512（base/big 相同） [p.5 §3.3]
- M1｜方法：Scaled Dot-Product Attention＝QK^T/√d_k 后 softmax 加权 V [p.4 §3.2.1]
- F1｜结论：纯注意力架构可在两大 WMT 基准上同时刷新纪录且训练更快 [p.1]｜引文："establishes a new single-model state-of-the-art BLEU score of 41.8"

## 11. 不确定性与人工作核项
- 表 2、表 3 的逐格读数未提取（表格版面），需人工查看 p.8-9 页面图像。
- 印刷页码与 PDF 页序一致（本文 arXiv 版无独立印刷页码）。

## 12. 运行状态
- 状态：partial（章节笔记仅演示 3/24 节；表格读数未提取）
- 覆盖范围：题录、卡片全字段、3 节章节笔记示例、5 条知识点
