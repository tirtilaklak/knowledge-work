# Where Did the Review Time Go?

**Allocating Recorded Translation Time Across Documents**  
[Musa Emin Ozdem](https://orcid.org/0009-0002-9130-9101) · ScienceToStartup · STS-KW-2026-01 · 29 December 2026

[NIH contributors to the paper](CREDITS.md)

**[Try a two-minute decision](https://sciencetostartup.com/research/tools/participate/review-time/)** How should an editor divide the time? This voluntary exercise uses a fictional case. Adults may try it once and keep their answer private.

**[Which files get the 20 hours the segment timers missed?](followup/transfer-check/clocks.md)** Across 1,104 QE4PE assignments, segment timers left 20.33 hours of document time uncovered. Merging overlaps and dividing only the remainder by segment count left 4.59% to reassign. Using the raw segment sums left 12.73%. These are two ways of dividing the same recorded hours.

**[Does the one-second rule travel?](followup/transfer-check/)** Across 19,154 translation jobs, combining action counts with waits of at least ten seconds beat counting one-second waits in both languages. The combined rule used training data from the other language.

[Read the nine-page report](paper/paper.pdf) · [Research page](https://sciencetostartup.com/research/economically-valuable-knowledge-work/) · [Aggregate data](https://huggingface.co/datasets/muse26/translation-review-time) · [Report DOI](https://doi.org/10.5281/zenodo.25777078)

A Dutch draft came back without a single change in the four sentences retained for analysis. The clock showed 230 seconds. Counting edits alone assigns that file no time, yet edits came closer than source words across its batch. This repository lets you check that apparent contradiction and find the smallest shifts that would change the ranking.

**[New analysis · Which file timers should an editor retrieve first?](followup/decision/README.md)** · [Reproduce offline](followup/decision/check.py)

## What happens when sessions have a deadline?

In a [separate English–Spanish study](external/README.md), 89 of 143 sessions reached the 45-minute limit. Equal time per file came closest overall (2.41% error). In the 54 sessions below the limit, the blend came closest (6.69%). The comparison uses existing public records. No partner trial has taken place.

## Which rule wins when the clock changes?

[Follow-up analysis and checks](followup/README.md) · [Companion essay](https://musaeminozdem.com/writing/four-sentences-no-changes)

The new [language and document splits](followup/README.md#holding-out-both-a-language-and-its-source-files) test which allocation rules travel across the public records. [Run the local trial example](followup/prospective.md) to see how a clock reversal affects a proposed project charge. The example uses fictional data.

The plan records a same-day freeze. Its timestamp cannot establish which results the analysts had seen.

OpenAI Codex agents prepared the follow-up for Musa Emin Ozdem. It has not had independent human review. The linked paper records the original contributions.

[Eight studies of agent evaluation](https://sciencetostartup.com/research/agent-evaluation/)

[SWE-CI](https://sciencetostartup.com/research/when-the-pass-count-holds/) · [SREGym](https://sciencetostartup.com/research/sre-incident-diagnosis/) · [RSIBench](https://sciencetostartup.com/research/recursive-self-improvement/) · [Ramsey checkpoints](https://sciencetostartup.com/research/scientific-discovery/) · [WebArena-Pro](https://sciencetostartup.com/research/computer-use/) · [DuplexWorld-Omni](https://sciencetostartup.com/research/multimodal-agents/) · [DivEMT and QE4PE](https://sciencetostartup.com/research/economically-valuable-knowledge-work/) · [MMLU-Pro debate](https://sciencetostartup.com/research/multi-agent-calibration/)

## The decision

Suppose you have an accurate total for a batch of work. Can you recover the split among documents from their lengths or from how much they changed? Give each rule the same recorded total. For each document compare the time assigned and the time logged. Sum just the excesses. Divide by the batch total. Pool across batches in proportion to recorded time.

| Workload | Assignments | Source words | Word edits | Equal blend |
|---|---:|---:|---:|---:|
| DivEMT, event clock | 1,284 | 23.91% | 21.30% | 20.57% |
| QE4PE, document clock | 1,104 | 17.56% | 18.16% | 15.64% |
| Same QE4PE files, sum of segment clocks | 1,104 | 22.33% | 20.45% | 19.72% |

A smaller percentage means less time has to change files. The last two rows refer to the same assignments. The two clocks can overlap or miss different intervals. Holding every editor’s total fixed and using segment shares still switches the preferred rule. An exact [sensitivity calculation](results/margin.json) shows that just 0.302% of QE4PE document time, if moved in a particular way, can tie the rules. This is a mathematical minimum under continuous allocation, with no assumption that actual logs contain such errors.

We chose five percentage points as an illustrative difference before calculating the first comparison. Neither primary gap crossed it. Assigning a recorded hour differently saves no labor. These tables measure neither translation quality nor productivity gains, billing, fair pay, active attention or the effect of an AI tool on employees.

## Run the checks

Use CPython 3.11 and the standard library. No account, API key, model or installation is required.

```sh
git clone --branch v1.0.0 https://github.com/tirtilaklak/knowledge-work.git
cd knowledge-work
python3 -B -m unittest discover -s tests -v
python3 -B reproduce.py
```

Tests use the included derived files. The full replay fetches two public data tables and 24 event logs, about 192 MB in total, checks their SHA-256 digests and byte-compares all 18 result files. Use an ordinary network connection that can reach Hugging Face. The script uses a temporary directory. No source strings or participant contact information are printed. Do not commit original data.

For an offline run, put the two inputs named in [sources.csv](replication/sources.csv) in one directory and the 24 log files in another, using the exact filenames.

```sh
python3 -B reproduce.py --data /path/to/tables --logs /path/to/logs
```

A checksum mismatch stops the replay. Verify the revision and any access error before changing inputs. An updated dataset should be an explicitly documented new analysis. [Detailed reproduction](replication/README.md) explains the unusual clocks, exclusions, file ordering and diagnostics.

## Read evidence in order

1. [Primary plan](PROTOCOL.md), [additional comparison](replication/EXTERNAL-PLAN.md) and [later sensitivity plan](docs/clock-plan.md). The local time files and hashes are process records. None is a preregistration or evidence of an independently held-out test. Paths in their original checks refer to the working layout.
2. [Data dictionary](docs/dictionary.md) and [prior work](docs/sources.md). Identify the unit, the clock and the documents removed before comparing groups.
3. [DivEMT code](src/replay.py) computes half the sum of absolute deviations. [A separately written check](replication/check.py) uses exact positive surpluses and repeats the comparison on QE4PE. [The event replay](replication/clocks.py) reconstructs individual timers. The two implementations were prepared by AI agents with a shared research objective.
4. [Transfers](src/margin.py) move time between documents in one account at a time. The [tests](tests/test_study.py) independently apply the saved transfers, check the minimum, reject malformed certificates and check the clocks. See [the interpretation](docs/interpretation.md).
5. [Paper source](paper/paper.tex), [abstract](paper/abstract.txt), [version](paper/version.tex) and [BibTeX](paper/citation.bib). Build with `cd paper && tectonic paper.tex`. The PDF byte stream may depend on the TeX installation. Numerical tables are checked separately.

## Data and attribution

Please cite both original studies as well as this analysis. Sarti and colleagues collected [DivEMT, EMNLP 2022](https://aclanthology.org/2022.emnlp-main.532/) and [QE4PE, TACL 2025](https://aclanthology.org/2025.tacl-1.64/). Original inputs remain under their upstream terms. See [DivEMT](https://huggingface.co/datasets/GroNLP/divemt) and [QE4PE](https://huggingface.co/datasets/gsarti/qe4pe). The report and original derived statistics are CC BY 4.0 to the extent of the author’s rights. Code is MIT. [License](NOTICE.md).

Musa Emin Ozdem directed the research, reviewed the main DivEMT estimates and accepts responsibility for interpretation. OpenAI Codex agents proposed and documented the operational analysis, implemented and ran it, checked sources, prepared the figures and drafted the report. This is an exploratory technical report. No independent human replication or peer review is claimed.

**Replication invitation.** Localization teams can test the comparison on a consented, de-identified workload with separate document and segment clocks. A useful report gives the clock definition, inclusion rule, unit of allocation, aggregate gap and whether it changes sign. Please open an issue with aggregate results or a minimal synthetic example. Keep client text, raw logs and worker identities private.

[Software license](LICENSE) · [Rights and attribution for other materials](NOTICE.md)

## Source check · 30 December 2026

The workbook records 89 of 143 sessions at 45 minutes. Giving each document equal time within each of 22 translator and editing-mode groups reproduces 2.41% allocation error.

[Original source](https://zenodo.org/records/10696772) · [Check the calculation](https://sciencetostartup.com/research/tools/evidence/#knowledge-work) · [Study plan](https://sciencetostartup.com/research/tools/participate/protocol/)
