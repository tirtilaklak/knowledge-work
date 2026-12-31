# Can a count of long waits divide an editor’s time among jobs?

**Musa Emin Ozdem** · ScienceToStartup · 30 December 2026

An editor knows how long a batch of translations took. To divide that time among jobs, the most useful detail in this log was the length of each wait.

Counting waits of at least one second failed the [planned test](plan.md) in both languages. This [DivEMT threshold](../README.md) had to beat four simple rules and at least tie a rule chosen on the other language’s training data. It beat the four in French alone and lost to the trained rule in both.

## What share of the recorded time would have to move?

| Allocation rule | English to German | English to French |
|---|---:|---:|
| Equal time per job | 27.55% | 32.92% |
| Count edit actions | 16.55% | 19.33% |
| Count all actions except waits and stops | 14.88% | 17.26% |
| Count all waits | 15.81% | 17.00% |
| Count waits of at least one second | 15.10% | 16.02% |
| Combine actions and waits of at least ten seconds | **11.47%** | **11.76%** |
| Sum wait durations in the same log | 1.45% | 0.36% |

[António Góis and André F. T. Martins](https://aclanthology.org/W19-6605/) released anonymized logs of commercial post-editing with Translator2Vec. We grouped each editor’s test jobs by language. Excluding [11 single-job batches](coverage.csv) left 208 batches with 9,720 German and 9,434 French jobs. The archive lacks source word counts per job. A wait between the starts of two edits can include typing.

Divide each batch total in proportion to the counts. Add up the excess time assigned to jobs and divide by total recorded time. For German jobs, the [rule chosen on French data](training.csv) gave 75% weight to each job’s share of long waits and 25% to its share of actions. The rule for French gave each share half the weight. Ten seconds was the longest threshold tested. The combination beat the one-second count in 92 of 114 German batches and 80 of 94 French batches, with two French ties.

## What the clock can establish

The one-second rule assigned 1.06% of French time to 1,006 jobs with no edit action. They took 2.30%. In German, 217 such jobs received 0.16% against 0.56% recorded.

Using the [inferred clock unit](mapping.md), the [sum of waits](clocks.csv) came within 5% of recorded time on 95.55% of German jobs and 97.64% of French jobs. Ten matched exactly. Pairing each job with the next job’s time in its batch raised the combined rule’s error to 37.60% in German and 44.69% in French. [Results](results.csv) also show a five-minute cap and equally weighted batches.

The log can help reconstruct its own clock. It supplies no independent measure of attention or basis for billing.

## Reproduce

Use Python 3.11 in this folder. The first command checks the [group totals](groups.csv) and training choices offline. The second downloads and verifies the [original archive](https://github.com/Unbabel/translator2vec/releases/tag/v1.0) by SHA-256 and rebuilds all five tables in memory for byte comparison.

```sh
python3 -B -O check.py
python3 -B -O transfer.py
```

Add `--archive /path/to/keystrokes_dataset.zip` to both for local replay, including a separate calculation of all 42 test comparisons. Add `--out new-folder` to the second to save the CSVs.

We saved the [plan](plan-time.txt) before download and the [mapping](mapping-time.txt) and [choices](choice-time.txt) before testing. The first run stopped on a negative wait. We [documented](exceptions-time.txt) how we kept [all three](exceptions.md) before scoring resumed. Local receipts cannot prove timing independently.

This supplement accompanies Musa Emin Ozdem’s [Where Did the Review Time Go?](https://doi.org/10.5281/zenodo.25777078). OpenAI Codex agents wrote and checked the analysis and drafted this note. No independent human review is claimed.
