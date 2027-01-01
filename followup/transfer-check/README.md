# Can a count of long waits divide an editor’s time among jobs?

**Musa Emin Ozdem** · ScienceToStartup · 30 December 2026

An editor knows how long a batch of translations took. To divide that time among jobs, the most useful detail in this log was the length of each wait.

Counting waits of at least one second failed the [planned test](plan.md) in both languages. This [DivEMT threshold](../README.md) had to beat four simple rules and at least tie a rule chosen on the other language’s training data. It beat the four in French alone and lost to the trained rule in both.

**[What if the clock counts the same minute twice?](clocks.md)** In a separate archive, a document timer can run while several sentence timers overlap or while none runs. On 1,104 assignments, merging overlaps and dividing the remaining time by segment count left 4.59% of the time to move. The new comparison also checks what a manager could recover from two wait totals per job in Translator2Vec.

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

**A synthetic billing example.** Two jobs each have one edit action and a 30-second wait that represents active work. The second also records a separate 60-second interruption. The summed waits match the recorded clock perfectly, at 30 and 90 seconds. Dividing the 60 active seconds in those proportions gives 15 to the first job and 45 to the second. The 50–50 blend of actions and long waits gives 25 and 35. Neither recovers the equal work we put into the example. [Run the example](test_shuffle.py) with `python3.11 -IB test_shuffle.py Shuffles.test_idle_time`.

## Would the combined rule still beat the one-second rule if the times belonged to different jobs?

*Additional analysis from 1 January 2027. OpenAI Codex prepared the calculation and tests for Musa Emin Ozdem.*

Yes, on average. In a follow-up check, we reassigned times within each editor’s batch so every job received another job’s time. This preserves the batch total. We kept both rules fixed and averaged the errors over every such reassignment.

| Combined rule’s advantage over the one-second rule | German | French |
|---|---:|---:|
| Recorded job times | 3.63 points | 4.26 points |
| Reassigned job times | 1.08 points | 0.27 points |

The advantage alone is weak evidence that the rule identified which jobs took longer. Its absolute error tells us more. Reassigning times raised the combined rule’s German error from 11.47% to 39.15% and its French error from 11.76% to 45.68%. Equal shares did better on both reassigned clocks.

The [table](shuffle.csv) covers all seven rules. In a batch of *n* jobs, each job has *n* − 1 equally likely alternative times. The [calculation](shuffle.py) averages the excess over those choices using sorted times. Jobs with equal times still count separately. This is a diagnostic of alignment, without a claim that real jobs are interchangeable.

Run `python3.11 -IB test_shuffle.py` offline for small examples that enumerate all allowed assignments. Run `python3.11 -IB shuffle.py` to verify the 14 averages from the original archive. With `--archive`, the existing `check.py` also checks every pair of distinct jobs using absolute errors.

## Reproduce

Use Python 3.11 in this folder. The first command checks the [group totals](groups.csv) and training choices offline. The second downloads and verifies the [original archive](https://github.com/Unbabel/translator2vec/releases/tag/v1.0) by SHA-256 and rebuilds all five tables in memory for byte comparison.

```sh
python3 -B -O check.py
python3 -B -O transfer.py
```

Add `--archive /path/to/keystrokes_dataset.zip` to both for local replay, including a separate calculation of all 42 test comparisons. Add `--out new-folder` to the second to save the CSVs.

We saved the [plan](plan-time.txt) before download and the [mapping](mapping-time.txt) and [choices](choice-time.txt) before testing. The first run stopped on a negative wait. We [documented](exceptions-time.txt) how we kept [all three](exceptions.md) before scoring resumed. Local receipts cannot prove timing independently.

This supplement accompanies Musa Emin Ozdem’s [Where Did the Review Time Go?](https://doi.org/10.5281/zenodo.25777078). OpenAI Codex agents wrote and checked the analysis and drafted this note. No independent human review is claimed.

*1 January 2027. GPT-6.2 Sol and GPT-6.1 Terra reviewed selected passages and calculations. These automated checks add no independent human observations.*

## Which accounts matched the document timers more closely?

Choosing a rule depends on what the team already does. Distributing uncovered time by segment count beat merged shares in 20 accounts. It beat an equal split of the remainder in 15. Comparing the two lists gives a more useful result. **The segment rule matched the document timers more closely than both alternatives in 13 of 24 accounts.**

| Segment-count allocation | Accounts |
| --- | ---: |
| Beat both alternatives | 13 |
| Beat only merged shares | 7 |
| Beat only an equal split of the remainder | 2 |
| Beat neither | 2 |

Against equal division, the net reduction in allocation error was 13.75 minutes across 1,104 assignments. That amounts to 0.170 percentage points of the full clock, or 1.127 points of the uncovered time. Both rules keep the same covered intervals. The smaller denominator isolates the time they divide differently. **Those 13.75 minutes measure an allocation difference. We have no evidence of a time saving.**

The check uses unrounded timers in the two pinned QE4PE tables and reports only aggregate comparisons. The same documents recur across accounts.

Run `python3.11 -IBO decision_check.py` in this folder for the [offline calculation](decision_check.py). This exploratory check uses existing records. OpenAI Codex prepared it for Musa Emin Ozdem with input from GPT-6.2 Sol and GPT-6.1 Terra.

### Reuse check

The retrieval cross-check now uses equal shares for an all-zero count field, matching the original rule. If omitting a document leaves just one file with no covered intervals, the remaining file receives the whole clock. With several files and no coverage, merged shares remain undefined. The released counts are unchanged.

## Would one unusual document explain the difference?

We removed the same document from every account and recalculated the available clock and both rules on the other 45 documents. We did this once for each of the 46 document IDs. Distributing uncovered time by segment count came closer to the document timers than dividing it equally in all 46 pooled comparisons. The advantage ranged from 0.118 to 0.221 percentage points of the remaining clock. It also held within each language. The smallest margins were 0.117 points for Italian and 0.104 for Dutch.

The sets overlap. These are 46 ways to check one archive. They do not represent 46 independent replications. Individual accounts still differ. We do not know how much time the editors spent actively reviewing.

Run `python3.11 -IB omit_document.py` here to recalculate the [complete and reduced comparisons](document-omissions.csv) from the two published tables. The script measures the excess assigned to documents above their timer totals. Because each rule distributes the same total, this equals half the sum of the absolute errors.

*Exploratory follow-up, 1 January 2027. OpenAI Codex prepared this check for Musa Emin Ozdem after a suggestion from GPT-6.1 Terra. No new human judgments enter the comparison.*
