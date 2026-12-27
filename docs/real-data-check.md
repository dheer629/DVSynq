# Check with real data

DVSynq 1.1.53, 27 December 2026. Data that DVSynq had not been written for, compared with an independent answer: the meaning recorded by others, the labels of experts, `grep`, or a second calculation.

## Results

| What | Real data | Compared with | Before (1.1.51) | Now |
|---|---|---|---|---|
| Output as a table | 341 outputs of 27 programs on Linux, macOS, AIX and Windows | The [jc](https://github.com/kellyjonbrazil/jc) reference | 106 files read row by row | **275 files** |
| The same, cell by cell | 200,530 cells | The same | 20,581 right | **190,896 right (95.2%)** |
| Kubernetes tables | 396 tables of the [Kubernetes documentation](https://github.com/kubernetes/website) | Their headings and lines | 393 right | **394 right** |
| Jump to errors | 1,158 lines marked as errors, in 32,000 lines of 16 systems ([loghub](https://github.com/logpai/loghub)) | The experts' labels | 1,148 found | **All found** |
| Command prompt recognised | The same 32,000 lines, none of them a prompt | | 0 mistaken | **0 mistaken** |
| Command builder, asked in sentences | 1,870 descriptions of [tldr](https://github.com/tldr-pages/tldr) pages | The program on the page | Almost nothing: 11 of 1,899 in a slightly larger set | **Something found for 1,750, right program among the first four for 994** |
| Kubernetes commands of the deck and the builder | 74 reading commands on a real cluster (kind) | Exit code and message | Not checked | **74 ran, 0 failed** |
| Their output as tables | 25 tables of that cluster | Every line and heading | Not checked | **25 right** |
| Commands of the builder | 8 tasks on real logs and files | Counts by a separate program | | **8 the same** |
| Step by step explanation | 46,660 real commands | No error, no empty step | | **No error** |
| Namespace and context in the header | 2,777 commands of the Kubernetes documentation | Their options | 2 kinds of mistakes | **Right for every valid name** |

## How to read this

- **Tables:** most of the 66 files that differ are outputs the reference counts in another way, for example one entry per firewall chain instead of one per rule. Most of the cells that differ are units, for example `378M` in the output and `395845632` in the reference.
- **Command builder:** many of the descriptions ask for something the builder has no task for, such as setting an environment variable of a service. It then offers the closest tasks.
- **Errors:** the rule also stops at lines that are not marked as errors but talk about one, such as warnings about a refused connection.

## Brain with a live model

The account of the test has no credit, so two free models were used. They are small and make mistakes of their own:

| Model | Passed | Failed |
|---|---|---|
| liquid/lfm-3-1.7b | 22 | 11 |
| nvidia/nemotron-3-nano-omni-30b | 14 | 19 |

- **With both models:** subscriber numbers were masked before they left the PC, a dangerous command waited for approval and was rejected, and read-only mode refused a change.
- **Found and fixed in DVSynq:** web search reported "0 results" when the search engine had refused the question.
- **Most other failures** are wrong answers or missing steps of the model. Some came from the test itself, which refused harmless commands. That is fixed.
- **Still open:** a check with a strong model. It needs credit on the account.

## What was not checked

- **Helm, Flux, Argo CD and Terraform commands** were checked for syntax and safety colour, not run.
- **Docker** commands were not run. Their tables are checked with samples.

## Do it again

```bash
python tests/e2e/realdata_sweep.py --out results     # fetches the data at fixed versions
python tests/e2e/cluster_check.py                    # needs a Kubernetes cluster you can discard
```

The data is not part of this repository. Both checks run on GitHub for every push.
