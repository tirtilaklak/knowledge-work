# A local trial for a translation team

A manager who knows a batch’s total cost still has to decide which project should bear it. A better estimate for one file may make no difference to the charge if another file in the same project moves the other way. This proposed trial checks both. No partner has supplied observations or agreed to the thresholds. The sample files are fictional.

## Agree on the test before collecting records

The manager and the independent reviewer should register the final plan and code revision with a date. Record the sample size, collection window and stopping rule. Name the current allocation method and the alternate software clock. Define its treatment of overlaps and return visits.

Agree on three thresholds in advance.

| Parameter | Decision |
|---|---|
| `--min-gain-pp` | Smallest worthwhile decrease in the share of active time assigned to the wrong file, in percentage points |
| `--dispute-cents` | Smallest absolute change to one project’s share of one batch’s fixed cost that would trigger review |
| `--max-fail-pct` | Highest acceptable percentage of files failing an independent translation quality check |

Recruit whole teams and language pairs outside development. Exclude people who helped design the rules. Check actual membership locally, since a new team code can conceal a returning editor. Obtain consent and agree on who can access the records and when to delete them.

An independent observer times active review by file, including reading and corrections on return visits. Exclude breaks and work on other files. Count an editor’s overlapping intervals once. Record the separate software timer without using pauses to define active review. Have a different reviewer apply a fixed quality rubric without seeing the allocations. Record all eligible batches and report exclusions by reason, including missing observations. An incomplete batch stops the scorer. Resolve it against the original records or document the exclusion under the registered plan.

## Prepare four local CSV files

Keep the files outside the repository. Use the headers in the [fictional example](synthetic/). Use anonymous codes of up to 32 characters beginning with a lowercase letter. Subsequent characters may include digits, hyphens and underscores. Use lowercase three-letter language codes separated by a hyphen. Keep the codebook and any source material private.

1. [development.csv](synthetic/development.csv) lists all previous team and language pair combinations. Include the six public pairs shown. The checker excludes a matching team or a matching pair.
2. [batches.csv](synthetic/batches.csv) fixes the number of documents and the cost pool in cents for each team and batch. Each batch covers one language pair and one machine system. Use one currency. A fixed pool assumes proportional cost allocation. Exclude contracts for which this assumption fails.
3. [ledger.csv](synthetic/ledger.csv) fixes the project and the manager’s current relative weight for every file before the manager sees times. Use whole numbers, scaling all weights by the same factor if needed. Count source words on whitespace. Sum per-segment word edits using case-sensitive Levenshtein distance with unit costs. Count gaps of at least one second between consecutive keystrokes within the same file visit, excluding breaks. Keep only counts.
4. [observations.csv](synthetic/observations.csv) contains the independent active seconds and the software seconds for those exact files. Sum intervals before rounding each file to whole seconds. Enter 1 for a failed quality check and 0 for a pass. Keep observations separate until the manager locks the ledger.

Retain dated copies of the plan and inputs locally. The checker verifies matching keys and counts. It cannot verify consent, independence or whether the partner disclosed every batch. Inspect these before interpreting the output. A manager should see the proposed changes without observed times first. Have an analyst show only the project codes and charge differences. Record which changes the manager would accept and why.

## Run the fictional example

From the repository root, run the following command. Replace the example folder and thresholds with the registered values for a trial. The script writes to standard output. Keep the result local.

```sh
python3 -B -O followup/trial.py followup/synthetic --min-gain-pp 5 --dispute-cents 1000 --max-fail-pct 0
```

In this example the blend reduces error by 17.5 percentage points on active time. It raises error by 5/6 of a point on the software clock. The second team changes direction. The result is `retain_current` even though all four proposed project changes meet the fictional dispute threshold.

## Read the results

Every method divides the same observed total within a batch. Zero counts across an entire batch give equal shares for that count. The manager must supply a positive total weight. The blend averages the word and edit shares. Pauses are a separate comparator. These are records of completed work.

For each team, sum excess seconds across files and divide by total seconds across its batches. Each gain is the comparator’s percentage error minus the blend’s. Give teams equal weight in the mean. The primary comparison uses current practice and active review. Report every team and repeat on the software clock. The JSON preserves exact fractions as strings.

Project error sums excess minutes after combining files within each batch and project. Positive `delta_cents` means the blend would charge the project more. Assess the threshold before rounding. Opposite sides of one transfer appear separately. The total charge stays fixed.

Retain current practice if the mean active gain falls short or the alternate mean gain is zero or negative. A reversal within a team also stops the proposal. So does a failed quality threshold. Require at least one material change and lower total project error on both clocks. Otherwise keep the current allocation. A result of `review_with_manager` warrants discussion only. It cannot authorize an invoice or establish commercial adoption.

Forecast staffing separately. Before work starts, lock the manager’s forecast and an alternative based only on prior batches and intake information. Compare absolute errors in total hours by team. Neither final edits nor actual batch totals belong in a forecast. Reassigning time saves no labor.
