# Same Movements, Different Skills

This repository contains the code and data for our human motor-learning study and recurrent neural network experiments. It lets you rerun the analyses, generate plots, and train the networks.

**Code:** https://github.com/mohanwugupta/Same-Movements-Different-Skills

**Data:** [versioned input archive](https://github.com/mohanwugupta/Same-Movements-Different-Skills/releases/tag/data-v1), downloaded automatically by `make data`.

## 1. System requirements

| Component | Version / requirement |
| --- | --- |
| Tested operating system | macOS 27.2.1, Apple Silicon (arm64) |
| Python | 3.11.8 |
| R | 4.4.1 |
| Command-line tools tested | GNU Make 3.81; Git 2.50.1 (Apple Git-155); pip 26.1 |
| Python dependencies | All 31 pinned packages in [python-candidate.txt](environments/python-candidate.txt); complete list below |
| R dependencies | All 194 pinned packages, including R base/recommended packages, in [R-candidate-packages.csv](environments/R-candidate-packages.csv); complete list below |
| Hardware | Ordinary CPU computer; no GPU, accelerator, or other non-standard hardware required |

The current tests and demo were run on an Apple M3 Pro (12 CPU cores, 36 GB RAM). Plan for 8 GB RAM (16 GB recommended) and at least 10 GB free disk space for installation, data, and analysis copies; allow more for full retraining. These are planning recommendations, not measured minimum requirements. Linux, Windows, and Intel Macs have not been validated.

R package installation from source needs C/C++ and Fortran build tools. The test machine has Apple Clang 21.0.0. For the CRAN macOS build of R 4.4.1, use GNU Fortran 12.2 as specified in [R's toolchain instructions](https://mac.r-project.org/tools/). A fresh compiler-based installation was not benchmarked here. The R runtime uses its bundled BLAS and LAPACK 3.12.0; [tested-system.json](environments/tested-system.json) records additional runtime versions. Internet access is needed for package installation and the first data download.

## 2. Installation

Install Python 3.11.8, R 4.4.1, Git, Make, and the build tools above. Then open a terminal and run:

```sh
git clone https://github.com/mohanwugupta/Same-Movements-Different-Skills.git
cd Same-Movements-Different-Skills
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r environments/python-candidate.txt
Rscript --vanilla environments/restore.R "$PWD/.r-library"
export R_LIBS_USER="$PWD/.r-library"
make setup
```

`make setup` checks the installed versions. In each new terminal, activate `.venv` and set `R_LIBS_USER` again before running the commands.

**Typical install time:** budget 20–60 minutes on a recent desktop with broadband and the prerequisite runtimes/build tools already installed. Compiling R packages can take longer. This is an estimate, not a measured clean-install benchmark. See [the environment guide](environments/README.md) for details.

## 3. Demo

The demo reproduces the network parameter-sweep analyses and Figure 2 plots using the supplied data:

```sh
make data
make figure-2 BUILD=build/demo
```

The first command downloads a roughly 301 MB archive (about 1.7 GB of CSVs) and verifies its checksums. Later runs reuse matching installed inputs.

**Expected output:** the terminal ends with `Canonical numeric checks: 32/32`. Outputs include:

- `build/demo/analyses/srn-inference/failure-excluded-primary/m_weight_linear.coefficients.csv`
- Tables for the all-run robustness analysis under `build/demo/analyses/srn-inference/all-run-robustness/`
- `build/demo/figures/inference/original-plot-policy/weight_scale_transition_cost.png` and the other sweep plots, as PNG/PDF files
- `build/demo/canonical-verification.json`, recording the numerical comparisons

**Expected runtime:** about 1–3 minutes on a recent desktop once dependencies and data are installed. The measured demo took **58.04 seconds** on the system above, including first-use font-cache creation. The initial download/extraction adds time depending on the connection and disk.

## 4. Using your own data

For a network experiment, format your participant timeline like `data/srn/mazeMelodyID_clean_all.csv`, then run:

```sh
python -m repro.train --input /absolute/path/my_timeline.csv --output build/my-networks
```

Use one row per sequence, with `ID` (a stable text label), `trialType` (context), `new_trialNumber` (block), `sequenceNumber` (within-block sequence), and `meanRT` (milliseconds). `counterBalance` is optional. Keep rows in chronological order within each participant. Participant IDs are sorted to assign seeds, so keep their order consistent across linked files. Choose a new output folder; existing results are not overwritten. This command runs the supplied network presets and writes training/metric CSVs and plots.

The human analyses are specific to this study's task design. New human cohorts need the raw keypress fields and matching directory/cleaned-data structure described in the [data dictionary](docs/DATA_DICTIONARY.md), [analysis-window specification](docs/HUMAN_ANALYSIS_WINDOW.md), and [methods implementation](docs/METHODS_IMPLEMENTATION.md). Use a separate checkout and dataset checksum manifest for new data. The supplied Make commands check the published dataset and reference values; arbitrary replacement files are intentionally rejected, and new-cohort results are not expected to match the supplied numerical references.

## Reproducing the study results

```sh
make reproduce BUILD=build/study
make verify BUILD=build/study
```

This computes human behavior, human model point fits, network statistics, and network state-space results from saved simulation data. Tables are under `build/study/analyses/`, plots under `build/study/figures/`. Successful verification reports **64/64** reference-table checks. The measured R-only workflow took about 14 minutes; allow roughly 10–30 minutes on comparable desktop hardware.

To also retrain the networks, use `make reproduce-all BUILD=build/retrained` with a fresh output directory. Previous complete training runs took roughly an hour; this full retraining was not repeated for the current demo. `make test` runs 47 automated tests. Add `DRY_RUN=--dry-run` to inspect a Make command without executing its analyses.

**Coverage:** the commands generate component plots rather than exact manuscript figure layouts. Human prediction bands, human parameter intervals, and human parameter recovery are not generated. Figure 4, supplementary, and table commands report incomplete status for those components. Figure 1 can be exported from the supplied PDF using `make export-archived`; its full authoring source is unavailable. Verification checks the reference CSVs, not agreement with every printed manuscript value. See [the figure guide](docs/FIGURE_GUIDE.md) and [verification guide](docs/VERIFICATION.md).

## License

The original software and documentation are provided under the [MIT License](LICENSE), an [OSI-approved open-source license](https://opensource.org/license/mit). It permits use, modification, and redistribution, including commercial use, subject to retaining the copyright and license notice. The software is supplied without warranty. Data, manuscript PDFs, task images/audio, and third-party components are outside this software-license scope; see [data availability](docs/DATA_AVAILABILITY.md) and their applicable terms.

## Code description and manuscript location

The supplied manuscript describes the algorithms in the **Methods section, pages 26–38** (network architecture/training, behavioral analyses, state-space models, and model comparison). Detailed step-by-step pseudocode is provided **elsewhere: [Methods implementation, Algorithms 1–4](docs/METHODS_IMPLEMENTATION.md#step-by-step-algorithms)**.

## Finding the code

R analyses are in `analysis/`, network code in `srn/`, task sources/stimuli in `experiments/`, and execution helpers in `repro/`. The [reproduction guide](docs/REVIEWER_GUIDE.md) lists all commands and output locations. The [data dictionary](docs/DATA_DICTIONARY.md) explains the columns.

## Complete dependency versions

These lists mirror the pinned environment files; install from those files rather than copying individual versions by hand.

<details>
<summary>Python packages (31)</summary>

```text
contourpy==1.3.3
cycler==0.12.1
filelock==3.19.1
fonttools==4.59.1
fsspec==2025.3.0
jinja2==3.1.6
joblib==1.5.1
kiwisolver==1.4.9
markupsafe==3.0.2
matplotlib==3.10.5
mpmath==1.3.0
networkx==3.5
numpy==2.2.6
packaging==25.0
pandas==2.3.2
patsy==1.0.2
pillow==11.3.0
pyparsing==3.2.3
pypdf==6.1.3
python-dateutil==2.9.0.post0
pytz==2025.2
scikit-learn==1.7.1
scipy==1.16.1
seaborn==0.13.2
six==1.17.0
statsmodels==0.14.6
sympy==1.14.0
threadpoolctl==3.6.0
torch==2.8.0
typing-extensions==4.15.0
tzdata==2025.2
```

</details>

<details>
<summary>R packages (194, including base/recommended packages)</summary>

```text
abind==1.4-8
askpass==1.2.1
assertthat==0.2.1
backports==1.5.0
base64enc==0.1-3
BayesFactor==0.9.12-4.7
bayestestR==0.15.2
bit==4.6.0
bit64==4.6.0-1
bitops==1.0-9
blob==1.2.4
bookdown==0.42
boot==1.3-31
broom==1.0.7
broom.mixed==0.2.9.6
bslib==0.9.0
cachem==1.1.0
callr==3.7.6
car==3.1-3
carData==3.0-5
cellranger==1.1.0
checkmate==2.3.2
cli==3.6.5
clipr==0.8.0
cluster==2.1.8
coda==0.19-4.1
codetools==0.2-20
colorspace==2.1-1
compiler==4.4.1
conflicted==1.2.0
contfrac==1.1-12
corrplot==0.95
cowplot==1.1.3
cpp11==0.5.2
crayon==1.5.3
curl==6.2.1
data.table==1.17.0
datawizard==1.0.1
DBI==1.2.3
dbplyr==2.5.0
Deriv==4.1.6
deSolve==1.40
digest==0.6.37
doBy==4.6.25
dplyr==1.1.4
dtplyr==1.3.1
effectsize==1.0.0
elliptic==1.4-0
emmeans==1.10.7
estimability==1.5.1
evaluate==1.0.3
fansi==1.0.6
farver==2.1.2
fastmap==1.2.0
fontawesome==0.5.3
forcats==1.0.0
Formula==1.2-5
fs==1.6.6
furrr==0.3.1
future==1.34.0
gargle==1.6.0
generics==0.1.3
ggplot2==3.5.1
ggpubr==0.6.0
ggrepel==0.9.6
ggsci==3.2.0
ggsignif==0.6.4
gifski==1.32.0-2
globals==0.16.3
glue==1.8.0
googledrive==2.1.1
googlesheets4==1.1.2
graphics==4.4.1
grDevices==4.4.1
grid==4.4.1
gridExtra==2.3
gtable==0.3.6
haven==2.5.4
highr==0.11
hms==1.1.3
htmlTable==2.4.3
htmltools==0.5.8.1
htmlwidgets==1.6.4
httr==1.4.7
hypergeo==1.2-13
ids==1.0.1
insight==1.1.0
isoband==0.2.7
jquerylib==0.1.4
jsonlite==1.9.1
knitr==1.49
labeling==0.4.3
lattice==0.22-6
lifecycle==1.0.4
listenv==0.9.1
lme4==1.1-37
lmerTest==3.1-3
lubridate==1.9.4
magrittr==2.0.3
MASS==7.3-65
Matrix==1.7-3
MatrixModels==0.5-3
mclust==6.1.2
memoise==2.0.1
methods==4.4.1
mgcv==1.9-1
microbenchmark==1.5.0
mime==0.12
minpack.lm==1.2-4
minqa==1.2.8
modelr==0.1.11
munsell==0.5.1
mvtnorm==1.3-3
nlme==3.1-167
nloptr==2.2.0
nlstools==2.1-0
nnet==7.3-20
numDeriv==2016.8-1.1
openssl==2.3.2
papaja==0.1.3
parallel==4.4.1
parallelly==1.42.0
parameters==0.24.2
patchwork==1.3.0
pbapply==1.7-2
pbkrtest==0.5.3
performance==0.13.0
permute==0.9-8
pillar==1.10.1
pkgconfig==2.0.3
polynom==1.4-1
prettyunits==1.2.0
processx==3.8.6
progress==1.2.3
ps==1.9.0
purrr==1.0.4
quantreg==6.1
R6==2.6.1
ragg==1.5.0
rappdirs==0.3.3
rbibutils==2.3
RColorBrewer==1.1-3
Rcpp==1.0.14
RcppEigen==0.3.4.0.2
RCurl==1.98-1.16
Rdpack==2.6.2
readr==2.1.5
readxl==1.4.5
reformulas==0.4.0
rematch==2.0.0
rematch2==2.1.2
remotes==2.5.0
reprex==2.1.1
rlang==1.1.6
rmarkdown==2.29
rmdfiltr==0.1.5
rstatix==0.7.2
rstudioapi==0.17.1
rvest==1.0.4
sass==0.4.9
scales==1.3.0
selectr==0.4-2
SparseM==1.84-2
splines==4.4.1
stats==4.4.1
stringi==1.8.4
stringr==1.5.2
survival==3.8-3
sys==3.4.3
systemfonts==1.2.1
textshaping==1.0.0
tibble==3.2.1
tidyr==1.3.1
tidyselect==1.2.1
tidyverse==2.0.0
timechange==0.3.0
tinylabels==0.2.4
tinytex==0.56
tools==4.4.1
tzdb==0.5.0
utf8==1.2.4
utils==4.4.1
uuid==1.2-1
vctrs==0.6.5
vegan==2.7-2
viridisLite==0.4.2
vroom==1.6.5
withr==3.0.2
xfun==0.51
xml2==1.3.7
xtable==1.8-4
yaml==2.3.10
zip==2.3.2
zoo==1.8-13
```

</details>
