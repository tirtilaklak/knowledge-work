# Where should a manager charge the hours?

In Dutch document 41, the translator submitted all four retained sentences exactly as drafted. How much of the batch would you charge to that file? Edits assign zero seconds. The 115 source words give it 264.728 seconds. Splitting the difference gives it 132.364 seconds.

The [event clock](../results/documents.csv) recorded 230.025 seconds. Words came closest on this file. Across all 107 files in the Dutch PE1 account, edits beat words and the blend beat both.

## A fixed rule and a hindsight comparison

Keep each account’s total time fixed. Give each document half its share of the account’s source words plus half its share of the edits. A count that totals zero across an entire account gives equal shares. Add up excess seconds across documents and divide by total recorded seconds. This counts each second that needs to move once.

DivEMT groups documents by target language and machine system. QE4PE groups them by target language, highlighting condition and editor slot. Both QE4PE rows use the same 1,104 assignments. The first counts the filtered document timer once. The second adds the filtered segment timers, which can overlap or leave gaps.

| Clock | Words | Edits | Better single rule per account | Blend | Blend wins / losses / ties |
|---|---:|---:|---:|---:|---:|
| DivEMT events | 23.91% | 21.30% | 21.25% | 20.57% | 10 / 2 / 0 |
| QE4PE documents | 17.56% | 18.16% | 16.36% | 15.64% | 16 / 8 / 0 |
| QE4PE summed segments | 22.33% | 20.45% | 20.19% | 19.72% | 16 / 8 / 0 |

The hindsight comparison chooses words or edits **once per account** after seeing all its document times. A win means the blend beats both. The [pooled gains](summary.csv) over hindsight range from 0.47 to 0.72 percentage points. Both Ukrainian accounts lose to edits. Only 11 QE4PE accounts win on both clocks. Five win on the document clock alone and five on the segment clock alone. Three lose on both. [All account results](accounts.csv)

The [24-minute sensitivity test](../results/margin.json) moves 1,463.31 of 485,098 document seconds between specific files within accounts to tie words and edits. This is a constructed minimum. It says nothing about how likely such a recording error is. The [clock replay](../docs/interpretation.md) explains why actual timers differ.

## What the activity logs add

Using each document’s share of recorded keystrokes gives 24.95% error in DivEMT. Counting pauses of at least 300 ms gives 20.59%. Counting pauses of at least one second gives **19.59%**, below the blend’s 20.57% in the pooled comparison. The one-second rule beats the blend in 9 of 12 accounts. These exploratory checks use [counts](https://huggingface.co/datasets/GroNLP/divemt/blob/9abd1d1cea118ad7a9946e7f1f5a1a29c2a01762/README.md) from the timed activity itself. They cannot establish active attention or forecast staffing needs. [All three rules](process.csv) report positive gains when the count beats the blend.

[Sarti and colleagues](https://aclanthology.org/2022.emnlp-main.532/) collected DivEMT and [the QE4PE team](https://aclanthology.org/2025.tacl-1.64/) collected the second sample. [Abu-Rayyash and Alhawamdeh](https://doi.org/10.1075/tcb.24002.abu) studied pauses and keystrokes in DivEMT. [Terribile](https://doi.org/10.1075/ts.22044.ter) examined the weak link between edit distance and speed in commercial work. Here the question is how much of a completed batch to assign to each file. Moving a charge saves no labor.

## Holding out both a language and its source files

In all 12 DivEMT splits, counting pauses of at least one second gave the lowest error on the training files. It beat the blend in **7 of 12** on recorded event time. It lost on both Italian splits and both Turkish splits. The other loss came on odd-numbered Dutch files. There the pause rule trailed by 0.52 percentage points. Capping each sentence at five minutes put it ahead by 0.22 points, bringing the count to **8 of 12**. The cap leaves the activity counts unchanged. It tests sensitivity to long recorded intervals. The separate editing timer matches the retained event totals for every document, so it provides no independent check. [DivEMT splits](div_holdout.csv)

On QE4PE, the training data favored the blend in all four splits. It beat words and edits in every split on both clocks. The smallest lead over the better single rule was 0.25 percentage points for odd Dutch files on the segment clock. This pooling can conceal the account losses above. [QE4PE splits](qe_holdout.csv)

For each target language, test its even-numbered source documents, then its odd ones. Train only on the opposite parity in other languages within that corpus. Each account supplies the known total for its part of the split. Choose the rule with the fewest pooled excess seconds on the training event or document clock. Break ties in column order. Keep that choice for both test clocks. A positive gain means the selected rule beats the blend. The original inclusion filters still apply. Each retained assignment enters testing once per clock. The training samples overlap.

The [DivEMT](div_languages.csv) and [QE4PE](qe_languages.csv) language tables keep accounts intact. They pool discrepancies after allocation within each account. In DivEMT the one-second count beats the blend in four of six languages. The 12 split results above use smaller pools and answer a different question.

The candidate rules and filters were already familiar from these corpora. These retrospective splits cannot establish performance on new teams. [The proposed trial](prospective.md) supplies an offline scorer for independent active minutes and project charges. All example records are fictional.

## Reproduce the comparison

Run from the repository root with Python 3.9+ and the standard library. The first three commands work offline. The remaining commands retrieve the [pinned inputs](../replication/sources.csv) and verify the additional counts. Skip the download if you already have the original DivEMT file.

```sh
python3 -B followup/compare.py
python3 -B -O followup/holdout.py
python3 -B -O -m unittest discover -s followup -v
python3 -B replication/fetch_inputs.py --data inputs
python3 -B -O followup/holdout.py --divemt inputs/divemt.tsv
python3 -B followup/compare.py --divemt inputs/divemt.tsv
```

For a local document ledger, append `--documents inputs/allocations.csv` to the last command. Use a new filename each time. The export has 3,492 clock-specific rows, including the two views of QE4PE. Fields ending in `_s` store exact seconds as integers or fractions. Keep the ledger local. The script verifies the [v1.0.0](https://github.com/tirtilaklak/knowledge-work/tree/84ac4e403e16e65835ff3e322867ee9076dc4a58) document table hashes before scoring. The [full replay](../replication/README.md) also checks the underlying event logs.

The comparison uses existing data. [The proposed test on new teams](prospective.md) still needs a partner and registration before collection.
