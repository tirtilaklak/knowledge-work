# Do two totals work on real translation documents?

We know the [published QE4PE totals](../../replication/README.md) and the Translator2Vec results above. Segment intervals overlap in some documents. Most also leave part of the document timer uncovered. We expect these two discrepancies to have different causes. This transfer check was planned after the wait analysis, before scoring the new allocations below.

Use all 1,104 assignments in the original 24 QE4PE accounts. Preserve the original exclusions and 46 retained documents per account. Use [replayed microseconds](../../replication/tables/qe_clock_replay.csv) before rounding. The target for scoring is the filtered document clock. Give the allocator the filtered total for each account, the gross sum of each document’s segment intervals and their union. The comparison rule also sees the number of source segments in each document. Use no document timer to set a job weight.

## Two competing explanations

The [rule for one shared fraction](match-plan.md) puts the document between its gross segment sum and its union. It credits each document a share of any remaining account time in proportion to its own overlap. If the account total lies outside these two sums, it uses the nearer set of shares. Keep that fallback. Report documents and whole accounts outside the two endpoints.

The competing explanation treats each segment as another opportunity for an uncovered interval. Keep the union of segment intervals in each file. Divide the remaining account time in proportion to the number of source segments per document. No parameter is learned. Compare with shares of gross times, shares of unions, an equal split of the remainder by document and a simple segment count for the entire total.

The segment remainder rule passes if it beats both the shared fraction rule and union shares in pooled error in **each** language. Report the result even if it fails. Also report wins, ties and losses by account against the two main comparators. Check the effect of omitting each account and of omitting each source document, recalculating totals and weights. Report each language separately and the combined result. Repeat the primary comparison using the source document timer in whole seconds, retaining the original segment summaries. If a whole account then has a negative remainder stop and document it.

No fresh labor observation is made. This is a secondary analysis of archived work by human translators. These timers come from the same event stream and reveal neither quality nor attention.
