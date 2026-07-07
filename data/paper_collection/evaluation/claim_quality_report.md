# Claim Quality Report

Scope: lọc `numerical_claims.jsonl` để chọn claim đủ sạch cho bước inject synthetic error giai đoạn đầu.

## Summary

| Metric | Value |
| --- | --- |
| input_claims | 5026 |
| usable_claims | 2321 |
| rejected_claims | 2705 |
| input_papers | 434 |
| papers_with_usable_claims | 411 |
| claims_with_linked_tables | 809 |
| usable_claims_with_linked_tables | 528 |
| papers_with_usable_linked_tables | 242 |

## Source Distribution

| Source | Input claims | Usable claims |
| --- | --- | --- |
| latex_parsed_results_section | 3724 | 2302 |
| latex_table_results_section | 1302 | 19 |

## Rejection Reasons

| Flag | Rejected claims |
| --- | --- |
| blank_table_or_figure_ref | 1 |
| dangling_fragment | 86 |
| model_version_noise | 13 |
| no_metric_keyword | 1570 |
| structural_numbers_only | 77 |
| too_many_values | 1818 |
| too_short | 265 |

## Example Usable Claims

- `1701.08229v1_0001` | paper `1701.08229v1` | values=['9,300', '6,829', '2,644', '1,656', '1,010', '98', '427']
  - From our annotated dataset of Twitter tweets (n=9,300 tweets), we conducted two feature studies to better understand the predictive power of several feature groups for classifyi...
- `1909.07755v4_0006` | paper `1909.07755v4` | values=['5', '1.1', '4', '2.8', '2.6']
  - Table [ref:table:state_art] shows the test set evaluation results for the three datasets. We report the average over 5 runs for each dataset except ADE. SpERT consistently outpe...
- `1909.07755v4_0009` | paper `1909.07755v4` | values=['1', '10.5', '4', '9.7', '100']
  - We also study the effect of the number and sampling of negative training examples. Figure [ref:fig:neg_sampling] shows the F1 score (relations and entities) for the CoNLL04 and ...
- `1909.07755v4_0010` | paper `1909.07755v4` | values=['84.4', '4', '4.3']
  - For relation classification, we also assess the effect of using weak instead of strong negative relation samples: Instead of using the entity classifier as a filter for entity c...
- `1909.07755v4_0012` | paper `1909.07755v4` | values=['-34', '35', '-50', '50', '57.3', '44.9', '38.5']
  - Figure [ref:fig:localized_context] also displays results with respect to the sentence length: We split the CoNLL04 development set into four different parts, namely sentences wi...
- `1909.07755v4_0014` | paper `1909.07755v4` | values=['69.2', '44.8', '80.3', '68.2', '3.8', '2.8']
  - Finally, we investigate different options for the entity span representation e (s) other than conducting a max pooling over the entity's tokens, namely a sum and average pooling...
- `1909.07755v4_0002` | paper `1909.07755v4` | values=['4']
  - We evaluate SpERT on both entity recognition and relation extraction. An entity is considered correct if its predicted span and entity label match the ground truth. A relation i...
- `1909.07755v4_0011` | paper `1909.07755v4` | values=['71.0', '65.8', '63.9']
  - We evaluate the three options on the CoNLL04 development set (Figure [ref:fig:localized_context]): When employing SpERT with a localized context, the model reaches an F1 score o...
- `1909.07755v4_0007` | paper `1909.07755v4` | values=['2.4', '4.4', '40.51', '36.82', '38.57']
  - the DyGIE++ model of Wadden et al. by about 2.4 \% using SciBERT as a sentence encoder. When BERT is used instead, the performance drops by 4.4 \%, confirming that in-domain lan...
- `1909.07755v4_0008` | paper `1909.07755v4` | values=['120', '-0.4', '65', '54']
  - On the ADE dataset, SpERT achieves an improvement of about 2 \% (SpERT (without overlap) in Table [ref:table:state_art]) F1 compared to the Relation-Metric model by Tran and Kav...

## Example Rejected Claims

- `1701.08229v1_0002` | flags=['too_many_values'] | values=['185', '16,935', '16,954', '16,946', '16,950', '16,832', '-35', '-43']
  - By ablating each feature group from the full dataset, we observed the following count of features - sans lexical : 185, sans syntactic : 16,935, sans emotion : 16,954, sans demo...
- `1701.08229v1_0004` | flags=['too_many_values'] | values=['87', '864', '59', '30', '1,728', '55', '39', '3,168']
  - In Figure 2, we observed optimal F1-score performance using the following top feature counts: no evidence of depression: F1: 87 (15th percentile, 864 features), evidence of depr...
- `1701.08229v1_0003` | flags=['no_metric_keyword'] | values=['17,000', '5,761', '5 percent', '5']
  - The initial matrices of almost 17,000 features were reduced by eliminating features that only occurred once in the full dataset, resulting in 5,761 features. We applied Chi-Squa...
- `1909.07755v4_0004` | flags=['too_many_values'] | values=['5', '-5', '0.1', '2', '25', '20', '0.4', '100']
  - We use the Adam Optimizer with a linear warmup and linear decay learning rate schedule and a peak learning rate of 5e -5 , a dropout before the entity and relation classifier wi...
- `1909.07755v4_0015` | flags=['no_metric_keyword'] | values=['84.0382782807985', '70.98481070981288', '67.06030686520602', '41.57574335102769', '50.84065134898433', '25.220059214696562', '4']
  - Effect of BERT pre-training on entity and relation extraction (CoNLL04 development set). A fully pre-trained BERT model significantly outperforms two BERTs in which the self-att...
- `1909.07755v4_0003` | flags=['no_metric_keyword'] | values=['12', '768', '110', '0', '0.02']
  - For most of our experiments we use the BERT _ BASE (cased) model using 12 layers, 768-dimensional embeddings, 12 heads per layer, resulting in a total 110M parameters. as a sent...
- `1909.07755v4_0005` | flags=['too_many_values', 'dangling_fragment', 'no_metric_keyword'] | values=['3', '-5', '6', '-8', '9', '4', '2018', '83.61']
  - Test set results CoNLL04, SciERC and ADE. Our model SpERT outperforms the state-of-the-art in both entity and relation extraction by up to 2.6\% (CoNLL04). (metrics: micro-avera...
- `1909.07755v4_0001` | flags=['too_many_values', 'no_metric_keyword'] | values=['4', '1,153', '288', '20', '500', '2,687', '1,861', '275']
  - CoNLL04: The CoNLL04 dataset contains sentences with annotated named entities and relations extracted from news articles. It includes four entity (Location, Organization, People...
- `1909.07755v4_0016` | flags=['no_metric_keyword'] | values=['84.0382782807985', '70.98481070981288', '80.25535077591576', '68.16252726255951', '69.20729693966761', '44.746487372845266', '4']
  - Investigation of different entity span representations e
- `2008.00702v1_0004` | flags=['too_many_values', 'dangling_fragment'] | values=['-2', '96.2', '69.4', '66.1', '74.0', '96.5', '71.3', '71.1']
  - F1 scores for punctuation prediction using various acoustic features and two different fusion techniques; NP: No punctuation; FS: Fullstop; QM: Question mark;
- `2008.00702v1_0009` | flags=['too_many_values'] | values=['-2', '1', '2', '49.7', '49.8', '43.9', '44.3', '29.7']
  - F1 scores for punctuation on varying data sizes.
- `2008.00702v1_0001` | flags=['no_metric_keyword'] | values=['348', '42', '27']
  - We conduct our experiments on English Fisher corpus . The training data consists of 348 hours of conversational telephone speech where as the dev and test sets each consists of ...
- `2008.00702v1_0005` | flags=['too_many_values'] | values=['4', '128', '6', '768', '5', '256', '0.00002', '0.1']
  - Our primary baseline model is a 4-layer BLSTM based on the work of Zelasko et. al. with each layer having 128 weights in each direction. We also train another lexical only model...
- `2008.00702v1_0002` | flags=['too_many_values', 'no_metric_keyword'] | values=['-2', '2,962', '489', '80.58', '70,927', '11.83', '362,166', '6.26']
  - Distribution of punctuation classes in Fisher corpus.
- `2010.12871v1_0018` | flags=['no_metric_keyword'] | values=['7', '5', '0.956']
  - Table [ref:tab:eurolex57k:bert] presents the results for BERT on the additional datasets with Top Terms (TT), Micro-Thesauri (MT) and Domains (DO) labels inferred from the EuroV...

## Notes

- `too_many_values` nghĩa là claim có hơn 8 số, tạm skip để tránh inject vào claim quá rối.
- `model_version_noise` hiện chỉ là flag mềm: claim vẫn có thể usable nếu không dính lỗi hard reject khác.
- File này chỉ lọc claim cho injection phase đầu, không xóa dữ liệu gốc.
