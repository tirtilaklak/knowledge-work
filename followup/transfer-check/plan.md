# Can a count of long waits allocate a completed batch?

The DivEMT analysis found that counting pauses of at least one second beat the word and edit blend on seven of twelve splits. Test that threshold on another archive. [Translator2Vec v1.0](https://github.com/Unbabel/translator2vec/releases/tag/v1.0) records waits between actions. A wait here need not match a DivEMT pause. The archive description gives neither source words nor final strings for computing edit distance. Test the count against what this log can supply.

Use the authors’ entire test split for each language pair. Group by editor within language. Each group with at least two jobs and positive total time forms a batch. Keep zero times. Report exclusions. Use the supplied job time as the outcome. Stop and document any unit, row alignment or schema issue before scoring. No linking across languages. Release only aggregates.

Predict each job's share of the batch total in proportion to the number of W entries of at least one second. A count of zero throughout a batch gives equal shares. Score the sum of positive excess time divided by all eligible time. Also give batches equal weight. Compare with equal shares, edit actions (each R, D, I, BD or BI counts once), all actions except W and S, and all W entries. These are counts of events, not the numbers attached to them.

Select a stronger count rule separately for each language by minimizing pooled error on the other language's training split alone. Search thresholds 0, 0.3, 0.5, 1, 2, 3, 5 and 10 seconds for counting W entries. For each threshold mix the resulting shares with equal shares or the shares of non-W, non-S actions. Give the wait share weight 0, 0.25, 0.5, 0.75 or 1. Break ties in the listed order. Freeze both choices before scoring test data. The test passes for a language if the fixed one-second count beats the four simple baselines and at least ties the transferred choice in pooled error. Report both languages separately and retain reversals.

Finally use the sum of W durations as a diagnostic. Report how often it equals the outcome. If they share the same underlying clock, even a good count cannot validate independent attention. Show how the one-second count behaves when no edit action was recorded by comparing the time and allocation shares of those jobs in the full eligible sample.

This is a local analysis plan after reading the study and archive description. No external registration or team verification took place.
