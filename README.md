# agentic-sandbox

A synthetic repository for testing an orchestration supervisor: branches, draft pull requests, statuses and comments here are created and removed by automated experiments.

Nothing in this repository is real project code, and no secret or private data belongs here.

## stockroom

The code is a small invented stock-keeping library with a command line, written only so that the experiments have something to change. Python 3.9 or later, standard library only.

    python3 -m stockroom --file stock.json add WIDGET-1 "Blue widget" 12
    python3 -m stockroom --file stock.json list
    python3 -m stockroom --file stock.json report

| Path | Contents |
| --- | --- |
| `stockroom/model.py` | `Item`, `Stock` and the errors they raise |
| `stockroom/store.py` | Reading and writing a stock file (JSON) |
| `stockroom/report.py` | The text report |
| `stockroom/cli.py` | The command line |
| `docs/cli.md` | The command reference |
| `tests/` | Unit tests |

## Working here

- Run every check with `sh check.sh`. A change is done when it passes.
- Every change in behaviour comes with tests in `tests/`.
- Every command and option of the command line is described in `docs/cli.md`; a test compares the two.
- No dependency outside the standard library.
- Keep a change to what its issue asks for.
