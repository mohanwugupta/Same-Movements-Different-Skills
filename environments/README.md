# Software environment

The numerical workflow uses Python 3.11.8 and R 4.4.1. Python package pins are in `python-candidate.txt`; R package pins are in `R-candidate-packages.csv`. `R-recovered-session.txt` records an R session and its package/platform versions.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r environments/python-candidate.txt
Rscript --vanilla environments/restore.R "$PWD/.r-library"
export R_LIBS_USER="$PWD/.r-library"
make setup
```

`restore.R` installs the pinned R package versions into a project-specific library. It requires CRAN access and, for source packages, appropriate C/C++/Fortran build tools and system libraries. Depending on the packages/platform, these can include libcurl, OpenSSL, XML, font/text-rendering libraries, GSL and BLAS/LAPACK.

The package snapshot was tested on macOS with CPU execution. Wheels, compiled libraries and platform-specific PyTorch dependencies can differ on other systems. Network code does not require CUDA or MPS. Package versions are checked by `make setup`; reproduction commands do not upgrade them automatically.

Random seeds, optimization starts and simulation settings are in [study.json](../config/study.json). See [verification](../docs/VERIFICATION.md) for tested coverage and installation limitations.
