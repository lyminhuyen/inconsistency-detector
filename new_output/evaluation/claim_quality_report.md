# Claim Quality Report

Scope: lọc `numerical_claims.jsonl` để chọn claim đủ sạch cho bước inject synthetic error giai đoạn đầu.

## Summary

| Metric | Value |
| --- | --- |
| input_claims | 1999 |
| usable_claims | 946 |
| rejected_claims | 1053 |
| input_papers | 170 |
| papers_with_usable_claims | 160 |
| claims_with_linked_tables | 319 |
| usable_claims_with_linked_tables | 203 |
| papers_with_usable_linked_tables | 98 |

## Source Distribution

| Source | Input claims | Usable claims |
| --- | --- | --- |
| latex_parsed_results_section | 1473 | 936 |
| latex_table_results_section | 526 | 10 |

## Rejection Reasons

| Flag | Rejected claims |
| --- | --- |
| dangling_fragment | 31 |
| model_version_noise | 5 |
| no_metric_keyword | 615 |
| structural_numbers_only | 29 |
| too_many_values | 716 |
| too_short | 106 |

## Example Usable Claims

- `2109.01951v3_0002` | paper `2109.01951v3` | values=['128', '140', '48', '34.2', '39', '30.8']
  - First, we present results comparing the standard QA span-selection fine-tuning framework (BART) and our proposed fine-tuning framework (FewshotBART) that uses an input-output an...
- `2109.01951v3_0001` | paper `2109.01951v3` | values=['5000', '17000']
  - We follow and choose the datasets sampled from the MRQA shared task for our few-shot experiments. We also use the same train and test splits provided in for fine-tuning and eval...
- `2109.01951v3_0004` | paper `2109.01951v3` | values=['16', '61.2', '31.6', '10.9', '128', '32', '64']
  - (a) Our best large model (FewshotBARTL) outperforms all other models by a big margin. Specifically, in a 16 example setting, it provides gains upto 61.2 F1 points in comparison ...
- `2109.01951v3_0006` | paper `2109.01951v3` | values=['32.96', '2', '64']
  - FewshotmBART outperforms XLM-Roberta-large by an average of 32.96 absolute F1 points for training data sizes spanning from 2 to 64 examples.
- `2109.05897v2_0005` | paper `2109.05897v2` | values=['1', '0.455', '0.582', '0.664', '0.417', '0.576', '0.561', '0']
  - Average F1-Scores for factual, procedural and location-based questions on test set of S10 QA Dataset
- `2109.05897v2_0001` | paper `2109.05897v2` | values=['90', '1', '5', '10', '0.533', '0.911', '0.934']
  - Results: We evaluate Hits@ K that is, the fraction of the number of times the section relevant to a question appears in the top K sections for the baselines and (TF-IDF+T5) and ...
- `2109.13984v1_0003` | paper `2109.13984v1` | values=['2.03', '1.74']
  - Table [ref:tab:results-RoBERTa-base] illustrates the results for the RoBERTa_ Base model. We observe an increase of 2.03\% in Exact Match and 1.74\% in F1 when fine-tuning it wi...
- `2109.13984v1_0004` | paper `2109.13984v1` | values=['2.04', '1.33']
  - Table [ref:tab:results-RoBERTa-large] illustrates the results for the RoBERTa_ Large model. Similar to RoBERTa_ Base , we observe an increase of 2.04\% in Exact Match and 1.33\%...
- `2109.13984v1_0002` | paper `2109.13984v1` | values=['380', '128', '64', '30', '1', '10', '-5', '0.01']
  - For both RoBERTa_ Base and RoBERTa_ Large , we use a maximum sequence length of 380 , a stride of 128 , a maximum query length of 64 , and a maximum answer length of 30. We use ...
- `2211.02483v1_0007` | paper `2211.02483v1` | values=['0.23', '0.53', '0.88', '1.58']
  - As in Table [ref:tab:experimental results entailment], on test set the average F1 score of the textual entailment reformulation with labels as hypotheses is 0.23\% lower than th...

## Example Rejected Claims

- `2109.01951v3_0003` | flags=['dangling_fragment'] | values=['406']
  - Next, we present detailed experimental results (Table [ref:tab:fewshot_results]) obtained with our FewshotBART, FewshotBARTL, FewshotT5 models on several few-shot configurations...
- `2109.01951v3_0005` | flags=['no_metric_keyword', 'structural_numbers_only'] | values=['9']
  - Here, we describe the results of applying FewshotmBART described in Section to a multilingual corpus TydiQA . TydiQA consists of question answering datasets from 9 languages (Ar...
- `2109.05897v2_0003` | flags=['no_metric_keyword'] | values=['1', '0']
  - Examples of question-answer pairs from the Samsung S10 QA Dataset and predictions by EMQAP (sentence-wise classification) and baselines with remarks, explaining the predictions.
- `2109.05897v2_0004` | flags=['no_metric_keyword'] | values=['1', '0']
  - Examples of question-answer pairs from the Samsung S10 QA Dataset and predictions by EMQAP and two variants (sentence-wise classification in AR model), with remarks, explaining ...
- `2109.05897v2_0002` | flags=['too_many_values', 'no_metric_keyword'] | values=['1', '5', '10', '0.033', '0.1', '0.156', '0.222', '0.422']
  - Unsupervised Information Retrieval Methods evaluated on S10 QA.
- `2109.08585v1_0001` | flags=['too_many_values'] | values=['220', '12', '768', '3072', '300', '60', '10', '3']
  - The backbone pre-trained model we adopt is T5-base . T5-base contains a total of about 220M parameters, including 12 layers of transformer, and each layer has 768 hidden dimensi...
- `2109.08585v1_0002` | flags=['too_many_values', 'no_metric_keyword'] | values=['103', '4', '3.24', '17', '20833', '2316', '781265', '166']
  - Statistical analysis of datasets: | L_i | is the number of all labels in the hierarchy. Depth denotes the maximum level of the label hierarchy. Avg( | L_i | ) and Max( | L_i | )...
- `2109.08585v1_0003` | flags=['too_many_values'] | values=['236334', '20523', '11850', '23211', '15161', '2923', '1160', '842']
  - Statistics of the average number of each label’s occurrence at each level: level_i denotes the level in the label hierarchy. In general, lower-level labels are more sparse.
- `2109.13984v1_0001` | flags=['no_metric_keyword'] | values=['2']
  - We perform a dataset-based ablation study, experimenting with multiple variants of input datasets for each model. Firstly, we finetune the model on the SQuAD and the Simple-SQuA...
- `2109.13984v1_0005` | flags=['too_many_values', 'too_short', 'no_metric_keyword'] | values=['0.47', '0.787', '0.863', '0.786', '0.866', '0.799', '0.876', '0.803']
  - Benchmarking Results for RoBERTa_ Base
- `2109.13984v1_0006` | flags=['too_many_values', 'too_short', 'no_metric_keyword'] | values=['0.47', '0.835', '0.905', '0.852', '0.917', '0.838', '0.907', '0.836']
  - Benchmarking Results for RoBERTa_ Large
- `2211.02483v1_0003` | flags=['too_many_values'] | values=['0.8602', '0.8391', '0.8754', '0.8595', '2', '0.8809', '0.8555', '0.8931']
  - F1 score comparison between our proposed CTM models and the baseline model.
- `2211.02483v1_0004` | flags=['too_many_values'] | values=['3', '0.8602', '0.8391', '0.8754', '0.8595', '0.8568', '0.8395', '0.8605']
  - Class F1 scores and Average F1 scores for entity typing and textual entailment model with labels / dictionary explanations as hypotheses on test set and novel entity set.
- `2211.02483v1_0005` | flags=['too_many_values'] | values=['4', '0.8809', '0.8555', '0.8931', '0.8770', '0.8808', '0.8575', '0.8836']
  - Class F1 scores and Average F1 scores for CTM and CTM without prompt tuning to evaluate the contribution of prompt tuning. All the results are evaluated on the test set.
- `2211.02483v1_0010` | flags=['too_many_values'] | values=['4', '0.8809', '0.8555', '0.8931', '0.8770', '0.8776', '0.8587', '0.8871']
  - Class F1 scores and Average F1 scores for CTM and CTM without fusion embedding to evaluate the contribution of fusion embedding. All the results are evaluated on the test set.

## Notes

- `too_many_values` nghĩa là claim có hơn 8 số, tạm skip để tránh inject vào claim quá rối.
- `model_version_noise` hiện chỉ là flag mềm: claim vẫn có thể usable nếu không dính lỗi hard reject khác.
- File này chỉ lọc claim cho injection phase đầu, không xóa dữ liệu gốc.
