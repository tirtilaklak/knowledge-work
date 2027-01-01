# What if the editor also had the original time of every job?

We already knew the [front and back examples](match-total.csv) when we added this mathematical check. Keep their half-removal total in each batch. Give the allocator the original time of every job as well as both wait sums. Vary how much of the excess each job loses from zero to all of it, with the adjusted total fixed.

For each batch compute the largest subset sum of removable times no greater than half the batch’s removable total. The claim to check is that the worst error of the best possible allocation equals half that subset sum, in clock units. Sum the batch answers before dividing by the pooled adjusted time. Use all three wait limits. Check the result by two subset-sum calculations and enumerate small synthetic cases offline. This remains conditional on the timing conventions. It supplies no evidence that anyone actually made those adjustments.
