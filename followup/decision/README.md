# Which file timers should an editor retrieve first?

**Musa Emin Ozdem** · ScienceToStartup · 30 December 2026

Suppose an editor knows how long a completed batch took. The source words and word edits are available for every file. Retrieving each individual timer takes a separate check. If the editor can check about one file in five, where should they start?

**The last file changes the recommendation.** With 20% rounded up, both datasets picked the longest source files for the other. This rule beat the average over evenly spaced samples in all 12 DivEMT accounts and 21 of 24 QE4PE accounts on each clock. It won on both clocks in 19 accounts. The choice changes with the budget. At 10%, DivEMT picked the most edited files and QE4PE picked the largest estimated charges.

## How much recorded time still needs to change files?

Each cell gives the pooled percentage after fixing the checked files and reallocating the remainder. Lower is better. The last column gives the gain over spaced checks, in seconds of misplaced time per retrieval.

| Clock | Checks per account | No checks | Spaced | Largest disagreement | Longest source | Gain per check |
|---|---:|---:|---:|---:|---:|---:|
| DivEMT events | 22 of 107 | 20.57% | 16.34% | 15.29% | **13.55%** | 50.1 s |
| QE4PE documents | 10 of 46 | 15.64% | 12.21% | 11.53% | **10.53%** | 33.8 s |
| QE4PE summed segments | 10 of 46 | 19.72% | 15.41% | 14.53% | **13.92%** | 34.2 s |

A [strict 20% ceiling](strict.csv) means 21 of 107 and 9 of 46. DivEMT still favors the longest sources. On the QE4PE document clock, checking the largest estimated charges first now wins narrowly, 11.126% versus 11.159% for the longest sources. An editor with a hard limit should decide how many timers are available before choosing the rule.

The segment clock changes the ranking. Checking the largest estimated charges would have reached 13.52% there. The two QE4PE rows reuse the same files and selections. [All budgets and rules](budgets.csv) · [Account results](accounts.csv)

## Replay the decision

1. Keep each [account](../../docs/dictionary.md) intact. Give each file the average of its shares of words and edits. If an entire count totals zero, give each file the same share for that count.
2. Rank by this average, absolute difference between the shares, source words or word edits. Break ties by ascending source ID. Take the first 10%, 20% or 50%, rounding up. The comparison sample takes positions `floor(j × n / k)` for `j = 0,…,k−1` among n files in ID order. Rotate around the list and average over every starting position. Every file has equal inclusion probability. Some combinations never occur.
3. Reveal only the selected timers. Subtract them from the known total. Divide the remainder in proportion to the **original** averages for the unchecked files. Recomputing the two shares separately would change the rule.
4. Score against the full ledger. Sum excess seconds and divide by total recorded seconds. At each budget choose the lowest pooled error among the four rankings on DivEMT events for both QE4PE clocks, and on QE4PE documents for DivEMT. No timing from the test accounts enters that choice.

This retrospective comparison uses familiar public data. It assumes exact, equally costly retrievals from the same clock as the total. If long files cost more to check, the same number of checks can require more work. No labor savings, billing accuracy or performance on a new team follows. To test this locally, hide the item times in a complete ledger and compare at equal staff minutes before changing practice.

## Check and cite

Run `python3 -B followup/decision/check.py` offline from the repository root with Python 3.11 and its standard library. [audit.py](audit.py) reuses the [pinned inputs](../compare.py). The [check](check.py) rebuilds all three CSVs, separately scores all 240 account budgets using half the absolute error, and tests ties, zero weights, invalid picks and sample coverage.

Cite Musa Emin Ozdem (2026), *Which file timers should an editor retrieve first?*, exploratory supplement to [Where Did the Review Time Go?](https://doi.org/10.5281/zenodo.25777078), and the original [DivEMT](https://aclanthology.org/2022.emnlp-main.532/) and [QE4PE](https://aclanthology.org/2025.tacl-1.64/) studies. OpenAI Codex agents developed, ran and checked the analysis and drafted this note for Musa Emin Ozdem. No independent human review is claimed.
