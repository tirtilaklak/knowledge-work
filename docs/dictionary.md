# Guide to the files

All counts describe recorded work. The same source document can appear in many assignments.

## DivEMT

* [documents.csv](../results/documents.csv) has a row for each language, system and original document number. Language codes are ara, ita, nld, tur, ukr and vie. The two systems are Google Translate (pe1) and mBART-50 (pe2). The document number refers to the source dataset. A document missing one or more excluded source sentences retains the remaining ones. There are 107 IDs in each of 12 groups.
* **items** counts retained sentences. **unchanged** counts exact draft and submission matches. **source_words** and **source_chars** add released lengths. **edits** sums released word edits including shift operations. A reported zero can coexist with changes in the string. **observed_ms** adds elapsed event milliseconds. **words_ms**, **edits_ms**, **chars_ms**, **equal_ms** and **half_ms** are assignments of that account's recorded time according to words, edits, characters, equal shares or the average of the first two shares. Values were rounded only for export.
* [coverage.json](../results/coverage.json) lists concatenated document and sentence identifiers. For example, 132 is document 13, sentence 2. The event clock, separate timer and published appendix disagree on exclusions. The primary exclusion list agrees with the authors' analysis notebook.
* [accounts.csv](../results/accounts.csv), [sensitivity.csv](../results/sensitivity.csv) and [omissions.csv](../results/omissions.csv) express discrepancies as **percentages**. **units** counts the allocation units, typically document assignments. **seconds** is total time. **gap_pp** subtracts the word discrepancy from the edit discrepancy before rounding. **zero_weight_s** is recorded time receiving a zero edit-based allocation. Omissions delete a language or document across all applicable groups and renormalize.
* [folds.csv](../results/folds.csv) gives the odd and even held-out splits. Each fold's total is known. Only the blend weight is learned on other IDs. The last three columns are surplus seconds.

## Replication and clock comparison

Read the [replication guide](../replication/README.md) before using the [second set of tables](../replication/tables). These discrepancies are **fractions**. Multiply by 100 for percentages. In the comparison file, **units** means milliseconds for DivEMT and seconds for QE4PE. A single document timer is repeated on its segment rows in the upstream data. Use it once per editor and document.

In qe_documents.csv, account labels combine the original target language, highlighting mode and slot number. These public pseudonymous labels also occur in the original event filenames and the upstream login code column. They identify experimental slots. **core** and **clean** both have to be true for primary inclusion. **units** and **raw** are filtered and unfiltered document seconds. **segment** sums filtered segment seconds. **edits** is the new distance, while **supplied** is the upstream count. The per-document log replay uses microseconds before truncation. No participant names, raw text, key sequences or dates of activity are reproduced. Do not infer personal productivity or attempt identification.

## Minimum transfers

[margin.json](../results/margin.json) gives the signed gap in percentage points, the lower bound in seconds and percent, capacity of the constructive method, and the transfer list. Each amount is an exact rational number of seconds. The unit IDs only mean something within that named account. The final two summaries compare the two QE4PE clock distributions after fixing the account totals at document time.
