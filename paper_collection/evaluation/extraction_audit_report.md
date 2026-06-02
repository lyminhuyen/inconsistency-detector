# Extraction Audit Report

Scope: `paper_collection` 200-paper candidate set hiện tại sau khi fix ref/table evidence V1.

## Summary

| Metric | Value |
| --- | --- |
| candidate_papers | 200 |
| parsed_json_for_candidates | 200 |
| total_numerical_claims | 1999 |
| papers_with_claims | 170 |
| papers_with_zero_claims | 30 |
| claims_with_referenced_labels | 545 |
| claims_with_linked_tables | 319 |
| papers_with_linked_tables | 112 |
| min_claims_per_paper | 0 |
| max_claims_per_paper | 50 |

## Parse Status

| Status | Papers |
| --- | --- |
| no_results_like_section | 13 |
| parse_failed_no_sections | 12 |
| results_found_but_no_claims | 5 |
| usable_claims_extracted | 170 |

## Source Type

| Source type | Papers |
| --- | --- |
| latex_source | 182 |
| pdf_text | 18 |

## Claim Sources

| Claim source | Claims |
| --- | --- |
| latex_parsed_results_section | 1473 |
| latex_table_results_section | 526 |

## Automatic Quality Flags

| Flag | Count | Meaning |
| --- | --- | --- |
| blank_table_or_figure_ref | 0 | Refs còn bị strip thành `Table ,` |
| short_claim_text | 292 | Claim quá ngắn, có thể thiếu context |
| dangling_text_fragment | 33 | Text kết thúc bằng ký tự lửng |
| model_version_number_noise | 43 | Số trong tên model/version có thể bị xem nhầm là metric |
| many_values_in_one_claim | 634 | Một claim chứa >=10 số, dễ khó inject/check chính xác |

## Zero-Claim Papers

| paper_id | status | sections | results_like | tables | numbers | title |
| --- | --- | --- | --- | --- | --- | --- |
| 2305.11790v3 | no_results_like_section | 2 | 0 | 0 | 2 | Prompting with Pseudo-Code Instructions |
| 2505.00422v1 | no_results_like_section | 13 | 0 | 0 | 64 | Toward Automated Regulatory Decision-Making: Trustworthy Medical Device Risk ... |
| 2508.13796v1 | no_results_like_section | 10 | 0 | 1 | 33 | A Fully Transformer Based Multimodal Framework for Explainable Cancer Image S... |
| 2509.12496v2 | no_results_like_section | 1 | 0 | 0 | 2 | Localized Region Guidance for Class Activation Mapping in WSSS |
| 2511.20020v1 | no_results_like_section | 2 | 0 | 0 | 406 | ACIT: Attention-Guided Cross-Modal Interaction Transformer for Pedestrian Cro... |
| 2602.11007v1 | no_results_like_section | 1 | 0 | 0 | 0 | LaSSM: Efficient Semantic-Spatial Query Decoding via Local Aggregation and St... |
| 2603.02477v1 | no_results_like_section | 1 | 0 | 0 | 6 | E2E-GNet: An End-to-End Skeleton-based Geometric Deep Neural Network for Huma... |
| 2604.17555v2 | no_results_like_section | 1 | 0 | 0 | 5 | CoSearch: Joint Training of Reasoning and Document Ranking via Reinforcement ... |
| 2604.24547v1 | no_results_like_section | 9 | 0 | 0 | 115 | Dialysis Risk Prediction and Treatment Effect Estimation for AKI patients usi... |
| 2605.24079v1 | no_results_like_section | 16 | 0 | 1 | 56 | TRACER: A Semantic-Aware Framework for Fine-Grained Contamination Detection i... |
| 2605.26029v2 | no_results_like_section | 12 | 0 | 12 | 16 | CausaLab: A Scalable Environment for Interactive Causal Discovery Toward AI S... |
| 2605.28224v1 | no_results_like_section | 3 | 0 | 0 | 6 | When Does Memory Help Multi-Trajectory Inference for Tool-Use LLM Agents? |
| 2605.29428v1 | no_results_like_section | 26 | 0 | 0 | 1089 | DELOS: Detecting Shallow Transits in Kepler Photometry Using a Contrastive-Le... |
| 2206.10298v1 | parse_failed_no_sections | 0 | 0 | 0 | 0 | ViralBERT: A User Focused BERT-Based Approach to Virality Prediction |
| 2510.03245v2 | parse_failed_no_sections | 0 | 0 | 0 | 0 | Frequency-Aware Model Parameter Explorer: A new attribution method for improv... |

## Example Linked Table Claims

- `2109.01951v3_0002` | paper `2109.01951v3` | refs=['tab:alignment_results'] | evidence=['s008_t001']
  - claim: First, we present results comparing the standard QA span-selection fine-tuning framework (BART) and our proposed fine-tuning framework (FewshotBART) that uses an input-output and an objective that is aligned with pre-training framework. We choose BART, two ...
  - table: `tab:alignment_results` caption: Comparison of F1 scores across all datasets for the standard QA fine-tuning objective (BART) vs the proposed aligned fine-tuning objective (FewshotBART). The value after
- `2109.01951v3_0003` | paper `2109.01951v3` | refs=['tab:fewshot_results'] | evidence=['s008_t002']
  - claim: Next, we present detailed experimental results (Table [ref:tab:fewshot_results]) obtained with our FewshotBART, FewshotBARTL, FewshotT5 models on several few-shot configurations across multiple datasets. For FewshotBARTL, the base model in FewshotBART is re...
  - table: `tab:fewshot_results` caption: F1 scores across all datasets and training set sizes. Bold indicates the best result. FewshotBARTL's results are colored blue as it has many more parameters (406M) than Splinter (110M). FewshotBART has a comparable number of parameters (130M). Fews...
- `2109.05897v2_0001` | paper `2109.05897v2` | refs=['table_unsup_IR'] | evidence=['s016_t001']
  - claim: Results: We evaluate Hits@ K that is, the fraction of the number of times the section relevant to a question appears in the top K sections for the baselines and (TF-IDF+T5) and report the results in the Table [ref:table_unsup_IR] for the test set of 90 ques...
  - table: `table_unsup_IR` caption: Unsupervised Information Retrieval Methods evaluated on S10 QA. Hits@1 | Hits@5 | Hits@10 InferSent | 0.033 | 0.1 | 0.156 Jaccarrd Sim | 0.222 | 0.422 | 0.467 Count Vec Sim | 0.333 | 0.6 | 0.633 GloVe Sim | 0.256 | 0.567 | 0.711 fasttext\_sim | 0.3...
- `2109.13984v1_0003` | paper `2109.13984v1` | refs=['tab:results-RoBERTa-base'] | evidence=['s011_t001']
  - claim: Table [ref:tab:results-RoBERTa-base] illustrates the results for the RoBERTa_ Base model. We observe an increase of 2.03\% in Exact Match and 1.74\% in F1 when fine-tuning it with SQuAD followed by Simple-SQuAD, in contrast with the model when trained on on...
  - table: `tab:results-RoBERTa-base` caption: Benchmarking Results for RoBERTa_ Base Model | Input | Exact | F1 RoBERTa_ Base | SQuAD | 0.787 | 0.863 RoBERTa_ Base | Simple-SQuAD | 0.786 | 0.866 RoBERTa_ Base | Simple-SQUAD SQuAD | 0.799 | 0.876 RoBERTa_ Base | SQuAD Simple-SQuAD | 0.803 | 0.878
- `2109.13984v1_0004` | paper `2109.13984v1` | refs=['tab:results-RoBERTa-large'] | evidence=['s011_t002']
  - claim: Table [ref:tab:results-RoBERTa-large] illustrates the results for the RoBERTa_ Large model. Similar to RoBERTa_ Base , we observe an increase of 2.04\% in Exact Match and 1.33\% in F1 when fine-tuning it with Simple-SQuAD when compared to model when trained...
  - table: `tab:results-RoBERTa-large` caption: Benchmarking Results for RoBERTa_ Large Model | Input | Exact | F1 RoBERTa_ Large | SQuAD | 0.835 | 0.905 RoBERTa_ Large | Simple-SQuAD | 0.852 | 0.917 RoBERTa_ Large | Simple-SQUAD SQuAD | 0.838 | 0.907 RoBERTa_ Large | SQuAD Simple-SQuAD | 0.836 ...
- `2211.02483v1_0007` | paper `2211.02483v1` | refs=['tab:experimental results entailment'] | evidence=['s010_t002']
  - claim: As in Table [ref:tab:experimental results entailment], on test set the average F1 score of the textual entailment reformulation with labels as hypotheses is 0.23\% lower than the average F1 score of the general entity typing task and the average F1 score of...
  - table: `tab:experimental results entailment` caption: Class F1 scores and Average F1 scores for entity typing and textual entailment model with labels / dictionary explanations as hypotheses on test set and novel entity set. Dataset | Model | Brand | Product | Feature | Average 3 * Test Set | Entity T...
- `2211.02483v1_0006` | paper `2211.02483v1` | refs=['tab:general'] | evidence=['s010_t001']
  - claim: sec:4.3 Table [ref:tab:general] exhibits the F1 score performance comparison between our proposed CTM models with different fusion methods and prompt initialization and the baseline entity typing model. Any version of our CTM model has better model performa...
  - table: `tab:general` caption: F1 score comparison between our proposed CTM models and the baseline model. Hypotheses / Initialization | Model | Brand | Product | Feature | Average - | Entity Typing | 0.8602 | 0.8391 | 0.8754 | 0.8595 2 * Class Labels | CTM (add) | 0.8809 | 0.85...
- `2211.02483v1_0008` | paper `2211.02483v1` | refs=['tab:experimental results'] | evidence=['s010_t003']
  - claim: For prompt tuning, as in Table [ref:tab:experimental results] when class labels are used for textual entailment hypotheses and prompt initialization, prompt tuning helps increase average F1 score by 0.30\% using addition as fusion method and increase averag...
  - table: `tab:experimental results` caption: Class F1 scores and Average F1 scores for CTM and CTM without prompt tuning to evaluate the contribution of prompt tuning. All the results are evaluated on the test set. Hypotheses / Initialization | Model | Brand | Product | Feature | Average 4 * ...

## Example Problematic Claims

- `short_claim_text` | `2109.05897v2_0002` | paper `2109.05897v2` | values=['1', '5', '10', '0.033', '0.1', '0.156', '0.222', '0.422', '0.467', '0.333']
  - Unsupervised Information Retrieval Methods evaluated on S10 QA.
- `short_claim_text` | `2109.13984v1_0005` | paper `2109.13984v1` | values=['0.47', '0.787', '0.863', '0.786', '0.866', '0.799', '0.876', '0.803', '0.878']
  - Benchmarking Results for RoBERTa_ Base
- `short_claim_text` | `2109.13984v1_0006` | paper `2109.13984v1` | values=['0.47', '0.835', '0.905', '0.852', '0.917', '0.838', '0.907', '0.836', '0.908']
  - Benchmarking Results for RoBERTa_ Large
- `dangling_text_fragment` | `2109.01951v3_0003` | paper `2109.01951v3` | values=['406']
  - Next, we present detailed experimental results (Table [ref:tab:fewshot_results]) obtained with our FewshotBART, FewshotBARTL, FewshotT5 models on several few-shot configurations across multiple datasets. For FewshotBARTL, the base model in FewshotBART is replaced with the larg...
- `dangling_text_fragment` | `2502.02391v1_0005` | paper `2502.02391v1` | values=['1', '5', '10']
  - Figure [ref:fig:config_comparison] compares the entity recognition accuracy (F1 score) across different configurations for the 5 languages. The configurations vary in the number of support examples (1-shot vs. 5-shot) and the number of entity classes (5-way vs. 10-way). \\ Key...
- `dangling_text_fragment` | `2502.07138v1_0003` | paper `2502.07138v1` | values=['0.848', '9.9']
  - Table [ref:hatemm_table] presents the results of our experiments on the HateMM dataset. Our best model HCC1 achieves SoTA F1 of 0.848 , a significant improvement of 9.9 \% points over the best previously reported results . This improvement can be attributed to three key factors:
- `model_version_number_noise` | `2305.14336v5_0005` | paper `2305.14336v5` | values=['002', '4', '3.5', '13', '6', '-7']
  - In Table [ref:tab:test], we compare different LLMs, leading to two principal observations. First, code models show strong performance on Schema-Driven IE. This is evident from several key comparisons, such as the performance similarity between code-davinci-002 and GPT-4, the s...
- `model_version_number_noise` | `2305.14336v5_0006` | paper `2305.14336v5` | values=['-11', '3.5', '63.8', '4']
  - Subsequently, we compare three task formulations: , TableQA, and Function Calling, which is a feature provided by the OpenAI API. https://platform.openai.com/docs/guides/function-calling In Function Calling, the schema is formatted as function definitions with attributes servi...
- `model_version_number_noise` | `2305.14336v5_0004` | paper `2305.14336v5` | values=['60.0', '91.7', '-8', '74.5']
  - Despite a noticeable gap compared to API-based LLMs, open-source models show promising results across several domains. For example, CodeLlama-instruct-13B achieves 60.0 Table-F 1 and 91.7 Page-F 1 on ML tables and SWDE, respectively. Llama3-8B achieves 74.5 Table-F 1 on chemis...
- `many_values_in_one_claim` | `2109.05897v2_0002` | paper `2109.05897v2` | values=['1', '5', '10', '0.033', '0.1', '0.156', '0.222', '0.422', '0.467', '0.333']
  - Unsupervised Information Retrieval Methods evaluated on S10 QA.
- `many_values_in_one_claim` | `2109.08585v1_0001` | paper `2109.08585v1` | values=['220', '12', '768', '3072', '300', '60', '10', '3', '-4', '0.1']
  - The backbone pre-trained model we adopt is T5-base . T5-base contains a total of about 220M parameters, including 12 layers of transformer, and each layer has 768 hidden dimensions, 3072 intermediate sizes and 12 attention heads. T5 is fine-tuned on relevant datasets before we...
- `many_values_in_one_claim` | `2109.08585v1_0002` | paper `2109.08585v1` | values=['103', '4', '3.24', '17', '20833', '2316', '781265', '166', '8', '7.6']
  - Statistical analysis of datasets: | L_i | is the number of all labels in the hierarchy. Depth denotes the maximum level of the label hierarchy. Avg( | L_i | ) and Max( | L_i | ) denote average and maximum number of labels in each sample.

## Initial Conclusion

- Ref/table evidence V1 đã hoạt động: claim có thể giữ `[ref:...]` và link sang table theo label.
- Vẫn cần parse table row tốt hơn cho bảng phức tạp; một số `table_text` chỉ có caption hoặc chưa đủ rows.
- Dataset hiện đã có subset khả thi cho text-table mismatch thử nghiệm, nhưng cần inject rule riêng dùng `evidence_tables`.
