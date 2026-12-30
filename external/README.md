# When most sessions run to the time limit

A manager who divides a fixed pool of hours equally among files would come closest in this study. In 89 of 143 sessions, the clock stopped at the same 45-minute limit. In 12 of 22 groups, every session took the same recorded time. Equal shares reproduce those groups exactly.

[Vicent Briva-Iglesias](https://doi.org/10.5565/rev/tradumatica.504) studied 11 professional translators working on 13 English–Spanish legal texts over two weeks. The [public workbook](https://doi.org/10.5281/zenodo.10696772) records one duration per translator and text. We divided each translator’s time separately for traditional and interactive post-editing. This corpus and language pair are new to this comparison. The sessions were already public. We cannot verify participant overlap with earlier studies.

## How much recorded time changes files?

Within each group, multiply the recorded total by each file’s share of source words or word edits. The blend uses the average of those shares. Equal shares give each file the same number of seconds. Sum excess seconds across files and divide by all recorded seconds. Lower is better.

| Sessions | Files | Words | Edits | Blend | Equal time |
|---|---:|---:|---:|---:|---:|
| All | 143 | 8.90% | 11.40% | 8.24% | **2.41%** |
| Traditional | 33 | 8.71% | 10.71% | 6.76% | **1.92%** |
| Interactive | 110 | 8.96% | 11.62% | 8.69% | **2.56%** |
| Below 45 minutes | 54 | 7.05% | 11.41% | **6.69%** | 7.16% |
| Output for every segment | 56 | 6.87% | 11.52% | **6.79%** | 6.96% |
| All, counting every assigned word | 143 | 3.57% | 11.40% | 6.28% | **2.41%** |

The blend beat both counts in 13 groups. Across all 338,140 seconds it beat words by 0.67 percentage points, well short of the five-point threshold. Choosing the better count separately for each group in hindsight gave 8.14% error, slightly below the blend. Giving each group the same weight raised the blend’s lead over words to 1.39 points. Dropping one translator at a time left a lead of 0.51–1.06 points. Dropping one text at a time left 0.14–0.91 points.

The last three rows are exploratory. All 54 sessions below the limit had output for every segment. Including two more such sessions at the limit narrowed the blend’s lead over words to 0.08 points. These subsets select different work and people. They cannot tell us how long the other sessions would have taken without a deadline.

## Which words count?

In 87 sessions, some segments had only a period or two in the output column. We treated these as missing. The main comparison counts source words and edits only where a translation appears. Counting every assigned word instead reverses the ordering of words and the blend. This changes what the word count measures while holding the available edits fixed.

The workbook has 5,610 human segment slots and 1,227 placeholders. After [correcting a shifted column](mapping.md), we count 120,857 English words on whitespace where output appears. The paper reports 120,102 translated words. We could not reconcile that difference. The full assignment count of 158,125 words agrees. The 23,753 word edits measure distance to a fixed machine draft, including any differences due to interactive suggestions. They cannot identify what a person typed or read.

## Reproduce the comparison

The [plan](plan.md) preceded the download. The [mapping](mapping.md) followed inspection of the workbook and preceded scoring. We added the complete-output subset after scoring. The [plan receipt](plan-time.txt) and [mapping receipt](mapping-time.txt) record local times and hashes. They provide no independent proof of timing or blinding.

Run these commands from the repository root with Python 3.11. The [replay](../followup/hcamt.py) verifies the workbook SHA-256 before parsing and byte-compares [all 32 results](results.csv). The tests run offline. For an offline replay add `--workbook /path/to/workbook.xlsx` to the second command.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B -O followup/hcamt.py
```

In the CSV, `gain_pp` compares the blend with the better pooled count. Positive favors the blend. `best_single_pct` chooses the count within each group. `flat_accounts` counts groups with identical durations. The limit-only check omits one session left alone in its group. Each omission check recomputes all shares.

The workbook is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit to Vicent Briva-Iglesias for the original data and study. OpenAI Codex agents prepared this reanalysis for Musa Emin Ozdem. No independent human review or new partner trial took place. The recorded durations cannot establish active attention, translation quality, savings or charges to clients.
