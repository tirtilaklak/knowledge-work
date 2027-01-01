# How much of a long wait should count?

An editor has a trusted total for a completed batch but no time for each job. The software can keep two sums for each job before discarding the sequence of actions. Would that help if teams disagree about how much of a long wait belongs on the clock?

This local plan follows the published Translator2Vec comparisons. The authors of this supplement already know that summing the waits closely tracks the recorded time. This is a new sensitivity analysis on those same test sets. The choices below precede recomputing any adjusted clock in this supplement. There is no outside registration.

## Clocks and choices

Use the [same source, split and exclusions](plan.md). Keep [signed waits](exceptions.md) and the [inferred units](mapping.md). Work separately by language. Use ten seconds as the main limit because the earlier rule selected that threshold in both training languages. Also run five and thirty seconds. None is a claim about when editors stop working.

For each job, take the sum of all wait seconds and the sum after capping **each wait** at the limit. Convert both to job clock units. Bound either sum below by zero. Define removable time as the lesser of the recorded job time and the difference between the two nonnegative sums. Record any use of those bounds. Let the adjusted job clock be its recorded time less a fraction of the removable time. A fraction of zero keeps the original timing. One removes the entire excess up to the bound. An adjusted batch total is known to the allocator. Stop and report any batch with a zero total after adjustment.

Compare five fixed sets of job shares.

1. Sum of waits.
2. Sum of capped waits.
3. Equal mix of those two **shares** within each batch.
4. Count of waits of at least one second.
5. The original mixture of actions and ten-second waits fitted on the other training language, with no new fitting.

Keep the original equal-share fallback if a weight vector sums to zero. Score the sum of positive excess allocations across all jobs divided by total adjusted time. The true adjusted job times appear only in scoring and in the known batch totals. The two wait sums are inputs to the adjusted clock itself, so agreement is partly mechanical.

## Questions fixed in advance

* Show each rule at zero, half and full removal, with the fraction of original time removed. Report the **first tie** of full waits with each other rule under one common adjustment fraction, counting any further crossings. Use the exact linear pieces of the unnormalized difference. Check the critical comparisons on either side. If no tie occurs, say so.
* Under one common adjustment, report each rule’s worst pooled error over the full interval. Then let the fraction differ by editor batch. Compute each rule’s worst pooled error exactly over that larger set. The rule of interest is the equal mix. It passes if its worst error under separate adjustments is strictly smaller than each of its two component rules in both languages at ten seconds. Report failures. This is a comparison among specified rules only.
* Check endpoint optimization against exhaustive enumeration on small synthetic batches and an independent calculation on the observed batches. Verify all baseline scores against the previous totals. Keep test coverage and arithmetic reproducible using only aggregate tables and code in the release. Never publish job or editor records.

The archived waits can include edits and other work. These are alternative accounting conventions. They do not identify interruptions, effort or fair pay.
