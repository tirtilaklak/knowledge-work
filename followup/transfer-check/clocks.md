# Which files get the 20 hours the segment timers missed?

**Musa Emin Ozdem · ScienceToStartup · 1 January 2027**

Suppose a translation manager knows how long a batch took but only has timers for individual sentences. Adding the sentence timers seems like an easy way to divide up the hours, until an editor goes back to a sentence while another timer is still running.

We checked **1,104 assignments** from [Sarti and colleagues’ QE4PE study](https://aclanthology.org/2025.tacl-1.64/). Across the retained records, overlapping segment intervals added 40.00 extra hours. Those same intervals left **20.33 hours** of document time uncovered. For 670 assignments, even the sum with overlaps included fell short of the document timer.

**Count each covered second once. Then divide the remaining time by segment count.** This gave the closest match among the six rules we tested. Of the known total, **4.59%** would have to move between files to match the withheld document timers. Giving each file its share of the raw segment sum left 12.73% to move.

## What made the difference?

| How to divide a completed batch | Italian | Dutch | Both |
| --- | ---: | ---: | ---: |
| In proportion to the sum of segment intervals | 13.17% | 12.23% | 12.73% |
| In proportion to time covered after merging overlaps | 5.09% | 5.92% | 5.48% |
| Use one fraction of overlap across the batch, with a fallback | 7.88% | 8.82% | 8.32% |
| Keep covered time, split the remainder equally by file | 4.70% | 4.82% | 4.76% |
| Keep covered time, split the remainder by segment count | **4.53%** | **4.66%** | **4.59%** |
| Split the entire batch by segment count | 18.99% | 21.03% | 19.94% |

Merging overlaps accounts for most of the improvement along this comparison. Allocating the remainder by segment count gained another **0.89 percentage points** over merged shares. It gained just **0.17 points** over splitting the remainder equally by file. A team that can already merge intervals has less to gain from adding another field.

The segment rule beat merged shares in 20 of 24 accounts and lost in four. It beat an equal split of the remainder in 15 and lost in nine. Both languages still favored the segment rule over merged shares when we dropped each account or each source document in turn. These overlapping comparisons check sensitivity. They do not supply more independent samples.

[All six rules](segments.csv) · [Coverage](segments-coverage.csv) · [Omissions](segments-stress.csv) · [Recorded plan](segments-plan.md)

### Try it on two fictional files

A batch took 160 seconds. The two segment timers in file A add up to 150 seconds. They overlap for 60 seconds. File B has four segments with 40 seconds of timing and no overlap. How much of the batch belongs to B under the segment rule?

<details>
<summary>Check your allocation</summary>

File A has 90 covered seconds and B has 40. That leaves 30 seconds for six segments. Give each segment five more seconds. File B gets 40 + 20 = **60 seconds**. A gets 100.

If you divided the remainder by overlap, B would get only 40 seconds because its timers never overlapped. Suppose the missing timers turned up showing A at 105 seconds and B at 55. The segment rule would have to move five seconds. The overlap rule would have to move 15.

</details>

## What a trusted total can tell you

The same problem comes up when a team changes how much of a long wait counts toward a job. In [Góis and Martins’ Translator2Vec archive](https://aclanthology.org/W19-6605/), the time between the starts of two edits can include typing. The archive cannot tell us how much of that interval a team should count. We tested alternative rules on **9,720 German and 9,434 French jobs** in the two test sets.

Imagine keeping two numbers for each job. Add up all waits. Then add them up again, counting at most ten seconds per wait. A 25-second wait contributes 25 seconds to the first sum, ten to the second and 15 seconds that the team might discount.

Suppose every job in an editor’s batch loses the same fraction of its excess. The fraction may differ between batches. We tested every fraction from zero to one. The allocator sees the adjusted batch total and the two sums for each job. Only the scorer sees the adjusted job times.

| Rule | Worst error, German | Worst error, French |
| --- | ---: | ---: |
| Allocate by full sums | 9.81% | 11.17% |
| Allocate by capped sums | 10.68% | 12.09% |
| Average those two sets of shares | 6.48% | 6.46% |
| Match the total using one fraction per batch | **2.48%** | **0.69%** |

The fixed average passed the [planned comparison](interval-plan.md) against its two components. We added the [last rule](match-plan.md) after seeing that result. Take the difference between the total of the full sums and the trusted total. Remove it from jobs in proportion to their excess. If the trusted total lies outside the range, use shares of the nearer endpoint. The rule works here because the two sums track the very clock we adjusted.

If the goal is to recover the original recorded times, simply using the full sums gave **1.45%** error in German and **0.36%** in French. Those numbers answer a different question from the worst cases in the table.

**The same calculation transferred poorly to QE4PE.** Use the gross segment time and the merged time as the two numbers for each file. Matching the total treats uncovered time as if it arose in proportion to overlap. Nine of 24 account totals were outside the range, forcing the fallback. This is the 8.32% row above. Overlap tells a team about double counting. A gap can occur even when there is no overlap.

## When the adjustments vary by job

Give a manager even more information. Reveal each job’s original timer and require every batch to remove exactly half its total excess above ten seconds. But let the team take more from some jobs and less from others.

Several sets of adjusted times now fit the very same records and totals. Even the best allocation has a worst possible error of **11.13% in German and 14.83% in French**. Removing half of each job’s excess attains that guarantee. The [calculation](clock-math.md) constructs two equally compatible clocks that no single allocation can fit more closely in the worst case.

If a team makes exceptions for individual files, record the amount removed from each file. A batch total cannot recover those exceptions later.

## Scope and reproduction

The QE4PE result compares existing measurements. The Translator2Vec adjustments are hypothetical. Both analyses reuse archived human work. No one in a new trial chose these allocations. They measure the share of time assigned to the wrong file under the specified clock. They establish no time savings, idle time, translation quality or basis for pay.

[Method, derivation and commands](clock-math.md) · [Original report](https://doi.org/10.5281/zenodo.25777078) · [Source credits and terms](../../NOTICE.md)

OpenAI Codex agents prepared the calculations, tests and text for Musa Emin Ozdem. The original research teams collected the archived data. No independent replication of this supplement is claimed.
