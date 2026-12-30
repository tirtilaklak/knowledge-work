# How the workbook maps to the test

The following choices came after inspecting the sheets and the distribution of session durations, before computing allocation errors. They clarify the [plan](plan.md).

Use the Productivity sheet’s `TRTIME_TEXT` seconds. On the first sheet align each translator’s segments to the MT block by text number and position. Require identical English source strings and the same modality. Use the workbook’s TPE (traditional) and IPE (interactive) codes. Use the original MT output as a fixed reference even in the interactive condition. The distance reflects the final output, including changes that suggestions may have supplied.

In rows 1190–1231 the target moved from E to F. Restore that column for those rows only. Treat a single or double period in place of a translation as missing. Keep actual text even when ratings are absent. Count both words and edits on segments with output. Retain each session’s full duration, including any work on unfinished segments. The unobserved work makes this a comparison of available counts with a session clock.

In addition to the planned checks, use the entire assigned source length with the same available edits. Repeat the main comparison for sessions strictly under 2,700 seconds and for sessions at 2,700 seconds separately. Reapply the account size rule within each subset. An equal allocation must be exact for the latter group by design. These checks are exploratory.
