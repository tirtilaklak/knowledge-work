# How to check the allocation limits

[Read the findings and try the two-file example](clocks.md).

For a batch let $y_i$ be the job times used for scoring. An allocation $p_i$ has the same total $T$. The time that must move is the sum of its positive overallocations. Conservation of the total makes this equal to half the absolute discrepancy,

$$
L(p,y)=\sum_i \max(p_i-y_i,0)=\frac12\sum_i |p_i-y_i|.
$$

Add these amounts across batches, then divide by the sum of the batch totals. We keep a batch’s time inside that batch. Each percentage in the findings is rounded individually. Differences use unrounded values.

## A check on actual document timers

[Sarti and colleagues](https://aclanthology.org/2025.tacl-1.64/) released the [QE4PE data](https://huggingface.co/datasets/gsarti/qe4pe/tree/200f47f53685fd2e7bcb53c9a6f6a313bb383fbe). We reused the [original filters](../../replication/README.md) and [24 source logs](../../replication/sources.csv). Each account corresponds to one language, highlighting condition and editor slot. The comparison retains 46 source documents per account. The 1,104 assignments are repeated readings of those documents. There are 12 accounts per language.

For each file use the source events from the last visit beginning with a start event. Count consecutive positive intervals of at most 300 seconds within the file. Repeat that operation within each numbered segment. The document timer is the scoring target. Gross time $G_i$ is the sum of segment intervals and $U_i$ is the length of their union. If several segments run together, a second belongs to the union only once. A second with no segment coverage still belongs to the document clock when the source includes it there.

The remainder rule first assigns $U_i$ to each document. Divide $T-\sum U_i$ in proportion to the number of segments. Giving every document an equal share of the remainder provides a simpler comparison. Neither needs an individual document timer. For the shared fraction comparison, pass $G_i$ and $U_i$ to the rule in the next section. Every account satisfies $T\ge\sum U_i$ even after rounding its document timers down to whole seconds. No rule uses the target times of individual files to choose weights.

The [new comparison](segments-plan.md) followed earlier observations about overlaps and uncovered time. We tested the segment rule against merged shares and the shared fraction rule. Each pooled advantage is positive in both languages, including on the whole-second timer. In the omission checks, dropping a source document removes it across all accounts and changes every affected batch total. A positive gain means the segment rule needs less movement. No confidence level or population claim follows from these omissions.

## A sensitivity check on human post-editing logs

The [Translator2Vec paper](https://aclanthology.org/W19-6605.pdf#page=3) and [release guide](https://github.com/Unbabel/translator2vec/blob/b3a20ed100c3f7b615c45266707434288ccf46ab/readme.md) describe the anonymized wait and job fields. We used the [original exclusions](README.md) and [inferred time scale](mapping.md). The archive has one editor code per row. Work within the test partition and language, grouping jobs by code. We do not link people across languages or claim that a batch reflects a single session. The test has 114 German and 94 French batches.

For job $i$, let $R_i$ be recorded time and $F_i$ the sum of waits. Cap each wait at the limit before summing to give $C_i$. We retain [negative entries](exceptions.md). The main limit is 10 seconds. The other limits are 5 and 30 seconds. The implementation bounds sums below by zero and the deduction at the job time. [None of the bounds was needed](interval-coverage.csv). Write $d_i=F_i-C_i$. A shared discount $x$ between zero and one gives job time $y_i=R_i-xd_i$. A 50% discount removes half the excess above the limit, **not half the batch time**. At ten seconds it removes 18.29% of German and 22.90% of French recorded time.

### Five fixed rules

The fixed shares depend only on the job summaries. We use $F_i$, $C_i$, the average of their two sets of shares, the original one-second count and the [previously fitted action and wait mixture](training.csv). All five allocate the adjusted total. An all-zero vector of weights gives equal shares.

For a fixed share $w_i$, both $T(x)w_i$ and $y_i(x)$ are linear in $x$. Their positive difference has a possible change of slope where they coincide. [intervals.py](intervals.py) adds those changes to find every tie between full waits and each comparison. The difference in errors need not be monotone. A common denominator means comparison of the unscaled losses suffices. A second calculation of absolute job differences checks every reported tie exactly and the order one millionth of a unit to either side.

At ten seconds the equal mix first ties full waits after removing 37.72% of the excess in German and 39.88% in French. The capped shares first tie at 64.32% and 66.62%. These are fractions of the excess, conditional on **one** fraction across all batches in a language. [All ties](interval-ties.csv) · [All fixed rules](intervals.csv)

For an error ratio $q$, consider $L(x)-qT(x)$. It is convex, so its maximum over an interval occurs at an endpoint. This works both when every batch has the same $x$ and when each batch chooses its own $x$. In the second case, a candidate worst ratio is exact when

$$
\sum_b \max_{x_b} [L_b(x_b)-qT_b(x_b)]=0.
$$

A positive sum would give a feasible larger ratio. A negative sum would put every feasible ratio below $q$. For the two endpoints of a fixed rule we sort the points where each batch changes its preferred endpoint as $q$ increases. We check each prefix, then verify the displayed identity with exact fractions.

### Using the supplied total

This rule was added after the first check. Set $F=\sum F_i$, $C=\sum C_i$ and $D=F-C$. When $C<T<F$ allocate $F_i-[(F-T)/D]d_i$. Outside that range use the nearer endpoint’s shares. If $F=C$ the endpoints coincide. When the corresponding sum is zero, split equally.

Within each of the three regions the allocation is linear in the target total. For each batch we therefore need only its endpoints and any internal crossings of $C$ or $F$. Starting at $q=0$, choose the largest $L_b-qT_b$ among that batch’s candidate points. Replace $q$ with the ratio for the resulting selections. With finitely many possibilities the ratio strictly increases until the displayed identity holds. This gives a separate maximum for each allocation rule. Its worst clocks need not be another rule’s worst clocks.

A direct bound also checks the result. Put $r_i=R_i-F_i$ and $r=\sum r_i$. In the middle region the difference between an allocation and its job time is $rd_i/D-r_i$. Above $F$ it is $(T-F)F_i/F+xd_i-r_i$. Below $C$ it is $(T-C)C_i/C-(1-x)d_i-r_i$. In each case the terms preceding $-r_i$ all have the same sign and sum to $r$. The positive excess is therefore at most

$$
\frac12\left(\sum_i |r_i|+|r|\right).
$$

This explains why good agreement with the original recorded clock helps in this scenario. It provides no bound on a worker’s attention. [Rule and outputs](match-total.csv) · [Plan](match-plan.md)

## The sharp limit when job adjustments differ

Suppose the team always removes half the excess in a batch but can spread the cuts unevenly. A feasible vector $c$ satisfies $0\le c_i\le d_i$ and $\sum c_i=D/2$. Its adjusted times are $R_i-c_i$. An allocator knows $R_i$, $d_i$ and the adjusted total but cannot observe $c_i$.

Let $A$ be the largest sum of a subset of the $d_i$ no larger than $D/2$. The maximum distance between two feasible clocks, in units that must move, is exactly $A$.

1. For two choices of cuts, take the set of jobs getting the larger cut in the first choice. The distance is the sum of their positive differences. It cannot exceed the total capacity of this set or of its complement. The smaller capacity is a subset sum at most $D/2$, so the distance cannot exceed $A$.
2. Choose a set with capacity $A$. Take all of its capacity and spread the remaining $D/2-A$ proportionally over the complement. Each job in the complement loses at most half its capacity. Reverse every cut, taking $d_i-c_i$ instead of $c_i$. This gives another feasible clock exactly $A$ away. A batch with $D=0$ has only one possible clock.
3. Any allocation must be at least $A/2$ from one of those clocks by the triangle inequality. Cutting each job by $d_i/2$ attains the bound. Every feasible clock and its reverse have that allocation as their midpoint, and their distance is at most $A$.

Combine the extremal pair independently across batches. This proves the pooled minimum worst error is $\sum_b A_b/(2\sum_b T_b)$. Both sides of the pair keep every batch total fixed. The result even holds as a lower bound for a randomized rule’s worst expected error, since the triangle inequality holds for every realized allocation.

| Limit per wait | German | French |
| --- | ---: | ---: |
| 5 seconds | 18.15% | 23.29% |
| 10 seconds | 11.13% | 14.83% |
| 30 seconds | 3.98% | 4.69% |

As a check, we first removed the same amount starting at opposite ends of each batch in archive order. Those two clocks alone imply lower bounds of 11.02% and 14.71% at ten seconds, rounded for display. [radius.py](radius.py) then checked the sharp result by finding attainable sums in the raw units. [Exact totals](radius.csv) · [Plan after the first pair of clocks](radius-plan.md)

## Reproduce the calculations

Run from this folder with Python 3.11. All scripts use the standard library. The first two commands run offline. They include a separate SQLite computation of all 36 QE4PE comparisons across language and rounding choices, small exhaustive cases for both optimizers and a check of the two-file example.

```sh
python3 -IBO test_intervals.py
python3 -IBO segments.py
python3 -IBO intervals.py
python3 -IBO match_total.py
python3 -IBO radius.py
python3 -IBO clock_recount.py
```

The last four commands read Góis and Martins’ [original archive](https://github.com/Unbabel/translator2vec/releases/tag/v1.0) and verify its SHA-256. Pass `--archive /path/to/keystrokes_dataset.zip` to use an existing copy. The first three archive scripts check exact results. [clock_recount.py](clock_recount.py) reads the original rows separately and checks the rounded comparisons with absolute differences, bisection and a set of attainable totals. The [QE4PE replay](../../replication/README.md) explains how to reconstruct both input tables from the public files.

Local records identify the four stages in order. [Fixed rules](interval-time.txt) · [Matching the total](match-time.txt) · [Sharp limit](radius-time.txt) · [Document timers](segments-time.txt). They provide file fingerprints without an independent timestamp. Source records remain subject to their original terms.
