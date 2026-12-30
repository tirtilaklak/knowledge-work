# When the choice of clock changes the answer

An editor can revisit the first sentence while revising the last one. A timer attached to each sentence can include some of the same minutes twice. That matters to a manager dividing a known total among documents.

In the second dataset, the recorded document clock favored source word count by **0.60 percentage points** over word edits. Summing the sentence clocks favored edits by **1.88 points**. Both differences were below the illustrative five-point threshold. A half-and-half allocation had a smaller overall discrepancy than either rule under both clocks. Some individual accounts favored other rules.

## Reproduce

Use Python 3.9 or later with the standard library. From this directory, run the commands below. Use a new directory for the reproduced tables.

```sh
python3 -B fetch_inputs.py --data inputs
python3 -B check.py --divemt inputs/divemt.tsv --qe4pe inputs/qe4pe.csv --out reproduced
python3 -B clocks.py --out reproduced --qe4pe inputs/qe4pe.csv
python3 -B verify.py --out reproduced
```

The first command verifies the two pinned datasets. The third verifies 24 public logs in memory. For offline use, save the logs under the filenames listed in [sources.csv](sources.csv) and pass their directory with `--logs`. The inputs total 191,809,302 bytes. The final command checks all 11 CSV files byte for byte. Raw logs, source sentences and translations are excluded from this folder. Do not publish the input directory.

[The local analysis plan](EXTERNAL-PLAN.md) and [its recorded time](EXTERNAL-PLAN-TIME.txt) document the initial comparison. This was a secondary analysis of existing data. The raw clock reconstruction, interval union, earlier visits and worker omissions followed the initial result. An AI research agent wrote this separate implementation using the same protocol and data. It tests arithmetic and measurement choices. It supplies no independent human validation.

## What the comparison measures

An account gets its exact recorded time. For each document assign a fraction of that total equal to the document’s share of the account’s words or edits. A zero denominator gives equal shares. The 50/50 rule averages the two shares. For each rule, sum only the excess assigned above the recorded time on overallocated documents. The same amount is missing from underallocated documents because the total is fixed. Divide the excess across all accounts by all recorded time. This is the fraction that would have to move. All calculations use integer durations and exact rational numbers before display rounding. An allocation discrepancy is neither time saved nor money lost.

[Results](tables/comparisons.csv) contain fractions, so multiply a difference by 100 for percentage points. Negative values favor edits. The original DivEMT comparison uses milliseconds. The QE4PE comparisons use seconds unless a table explicitly says microseconds.

| Workload and clock | Recorded seconds | Source words | Word edits | Half each | Edits minus words |
|---|---:|---:|---:|---:|---:|
| DivEMT event clock, released edit count | 474,372.543 | 23.91% | 21.30% | 20.57% | −2.62 pp |
| DivEMT event clock, common edit count | 474,372.543 | 23.91% | 21.24% | 20.79% | −2.67 pp |
| QE4PE filtered document | 485,098 | 17.56% | 18.16% | 15.64% | +0.60 pp |
| QE4PE unfiltered document | 562,654 | 22.12% | 23.50% | 20.88% | +1.38 pp |
| QE4PE sum of filtered segments | 553,588 | 22.33% | 20.45% | 19.72% | −1.88 pp |
| QE4PE union of filtered segment intervals | 411,885 | 19.43% | 18.15% | 16.86% | −1.28 pp |

The common edit count splits each sentence at whitespace, preserves case and punctuation, and finds the minimum number of single-word insertions, deletions and replacements to transform the draft into the submitted string. It adds counts within a document. The source word count comes from each dataset. Word moves are not a separate operation. One word changed repeatedly can leave no trace in the final string.

### DivEMT

The [DivEMT paper](https://aclanthology.org/2022.emnlp-main.532/), [data](https://huggingface.co/datasets/GroNLP/divemt/tree/9abd1d1cea118ad7a9946e7f1f5a1a29c2a01762) and [analysis notebook](https://github.com/gsarti/divemt/blob/934c4106001adeaa982a882d063f33ce0a398217/notebooks/analysis.ipynb) come from Gabriele Sarti and colleagues. This check starts with 7,740 assignments and verifies the notebook’s 17 excluded item IDs against event durations of at least 45 minutes. The remaining 413 source sentences in six languages and two post-editing conditions give 4,956 records. We group by language and system, then by document. This yields 12 accounts and 107 document IDs. Each account spans multiple editors.

### QE4PE

Gabriele Sarti, Vilém Zouhar, Grzegorz Chrupała, Ana Guerberof-Arenas, Malvina Nissim and Arianna Bisazza report the [professional editing study](https://aclanthology.org/2025.tacl-1.64/). The [data card](https://huggingface.co/datasets/gsarti/qe4pe/blob/200f47f53685fd2e7bcb53c9a6f6a313bb383fbe/README.md) describes the released fields. The [task notes](https://huggingface.co/datasets/gsarti/qe4pe/blob/200f47f53685fd2e7bcb53c9a6f6a313bb383fbe/task/main/README.md) identify the repeated document 28 and truncations in 13, 17, 18 and 51. This analysis removes each affected document in full because its clock covers the whole document.

There are 8,100 segment assignments across 25 editor slots. We use the 24 slots with quality-assessed records, including their unassessed work. The extra Dutch slot has no such records. We use the presence of ratings to identify the balanced slots and draw no quality conclusion. The two languages and four highlighting conditions have three editors each. Each editor forms a separate account. Removing five documents leaves 288 segments and 46 documents per editor, or 6,912 records and 1,104 editor-document combinations. Two document timers read zero. Both remain in the main comparison. Ten retained documents contain deliberately inserted challenges. Removing all ten leaves a gap of +0.92 points. Excluding documents containing either zero timer gives +0.82. Including every editor and document gives +0.96. Using the released word-edit counts gives +0.59. Pooling editors within language and condition gives +1.59.

The studies have distinct editors, texts, tools, assignment structures and timers. The second exercise checks how far a choice of allocation rule travels. It cannot attribute the change to a particular population or technology.

## Why the timers differ

The [published processing code](https://github.com/gsarti/qe4pe/blob/634cee5c837396d74dcad08bd1251dd217f4720f/qe4pe/commands/process_task_data.py#L257-L335) takes the last start for a document. It sums adjacent event intervals no longer than five minutes and records whole seconds. It repeats the document field on each segment. We count that field once. For segment timing the code first filters events to a single segment ID. An interval between two visits to that segment can cover another segment’s activity. Some work between different segment IDs has no corresponding interval in either segment clock.

Our [raw log replay](tables/qe_clock_replay.csv) reproduced all 1,104 filtered document timers, the 1,104 unfiltered timers, and the 6,912 filtered segment timers. There were 46 earlier starts across 42 editor-document combinations. Counting earlier visits separately adds 26,696.976 filtered seconds before rounding. The gap remains positive at +0.52 points.

In Italian document 25, supervised slot 1, the filtered document clock recorded 837.232 seconds. Summing segment intervals before rounding gives 2,492.187 seconds. Merging overlaps leaves 825.891 seconds. The remaining 11.341 document seconds lie outside the segment intervals.

Across all retained records, overlap accounts for 144,008.196 excess segment seconds across 674 editor-document combinations. Segment intervals also omit 73,190.458 document seconds across 1,102 combinations. Before rounding, 485,630.077 document seconds minus 73,190.458 uncovered seconds plus 144,008.196 seconds counted more than once equals 556,447.815 segment seconds. The release rounds down each timer separately. The union comparison rounds down once per document. See [microsecond comparisons](tables/qe_clock_microseconds.csv) and [union results](tables/qe_clock_union.csv). Removing overlap alone leaves the direction reversed. The remaining discrepancy reflects different coverage. A live timer cannot identify where someone’s attention was directed.

## Who drives the result?

* [Editor accounts](tables/qe_accounts.csv) favor edits in 8 of 24 cases. Three favor edits by at least five points and three favor words by at least five. The 50/50 rule has the smallest discrepancy in 12 of 24 accounts among the five fixed rules.
* Across [single-editor omissions](tables/qe_worker_drop.csv), the document gap runs from +0.35 to +1.02 points. [Segment sums and interval unions](tables/qe_clock_worker_drop.csv) stay negative. [Single-document omissions](tables/qe_omit.csv) range from +0.30 to +1.00 points.
* The [language and condition checks](tables/qe_group_drop.csv) show a larger gap for Dutch alone (+1.17) than Italian alone (+0.11). No single omitted highlighting condition reverses the pooled sign.
* The [odd/even exercise](tables/qe_folds.csv) chooses an edit share in steps of 0.05 on the opposite document fold. Ties favor words. Testing on even documents chose 45% edits and testing on odd documents chose 50%. Weighting the two held-out discrepancies by recorded seconds gives 15.52% for the mixture, 17.42% for words and 17.93% for edits. Each test fold uses its own known totals. The same people worked in both folds.

These are finite records from a controlled workflow. The calculations neither estimate paid time nor establish that any organization uses these allocation rules. Actual customer accounts, quality guarantees and rates would require separate evidence. The source cards label DivEMT GPL-3.0 and QE4PE Apache-2.0. Review the original terms and underlying text rights before redistributing source material.
