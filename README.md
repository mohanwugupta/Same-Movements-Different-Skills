# Same Movements, Different Skills

This repository contains the code for the human motor-learning study and its recurrent neural network experiments. You can use it to rerun the analyses, generate plots, and train the networks.

The human analyses and statistical models run in R. The network simulations and commands that bring the workflow together run in Python.

## Getting started

You’ll need **Python 3.11.8** and **R 4.4.1**. The study data are available as a versioned download; `make data` downloads the files and checks their integrity. See the [data instructions](docs/DATA_AVAILABILITY.md) for details.

Open a terminal in the repository’s main folder, then install the required packages:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r environments/python-candidate.txt
Rscript --vanilla environments/restore.R "$PWD/.r-library"
export R_LIBS_USER="$PWD/.r-library"
make setup
```

`make setup` checks that the required software versions are available. See [the environment guide](environments/README.md) if you need help with installation.

## Running the analyses

Run the following commands to download the data and reproduce the analyses:

```sh
make data
make reproduce
make verify
```

These commands check the input files, run the analyses, and compare the results with the supplied reference tables. The analyses cover human learning and transition costs, human learning-model fits, network behavior, and network model comparisons.

Results are saved in **`build/reviewer/`**, with tables under `analyses/` and plots under `figures/`. The workflow takes about 14 minutes on the workstation used for testing; your runtime may differ.

The default run uses saved network training outputs. To train the networks again and then analyze the new outputs, use `make reproduce-all`. Allow roughly an hour for training on comparable hardware.

## Other useful commands

| Command | What it does |
| --- | --- |
| `make figure-2` | Runs the analyses and plots for Figure 2 |
| `make reproduce DRY_RUN=--dry-run` | Shows which files and scripts will be used, without running the analyses |
| `make test` | Runs the automated tests |

To keep separate runs, choose another output folder—for example, `make reproduce BUILD=build/my-run`.

## Finding your way around

- [Reproduction guide](docs/REVIEWER_GUIDE.md): all commands, output locations, and runtimes.
- [Figure and table guide](docs/FIGURE_GUIDE.md): which code produces each result.
- [Methods implementation](docs/METHODS_IMPLEMENTATION.md) and [human analysis window](docs/HUMAN_ANALYSIS_WINDOW.md): how the analyses work.
- [Data dictionary](docs/DATA_DICTIONARY.md): what the data columns mean.
- [Verification guide](docs/VERIFICATION.md): tests and numerical comparisons.

The R analyses are in `analysis/`, network code is in `srn/`, and task code and stimuli are in `experiments/`. The `repro/` folder contains the tools that run the workflow. Private participant data are excluded from public exports.
