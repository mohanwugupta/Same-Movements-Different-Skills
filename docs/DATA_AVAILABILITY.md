# Data availability

[config/data_archives.json](../config/data_archives.json) specifies archive SHA-256, input patterns, file counts and dataset digests. Inputs comprise human trial records/timelines and saved SRN training/sweep outputs. [The dictionary](DATA_DICTIONARY.md) describes the fields used by the code.

The [ID-replaced data archive](https://github.com/mohanwugupta/Same-Movements-Different-Skills/releases/download/data-v1/pseudonymized-inputs-v1.tar.gz) contains all 331 input CSVs. `make data` downloads the archive when inputs are absent and verifies the archive and installed-file checksums. To use a local copy, run `make data ARCHIVE=/absolute/path/pseudonymized-inputs-v1.tar.gz`. Existing differing files are never overwritten.

Private participant identifiers and recruitment/session metadata are excluded from public code exports. The data are distributed separately through the versioned archive; the private ID mapping is never included. Participant relabeling must preserve sort order across linked files because sorted participant order determines network seeds.

Maze stimuli are stored once under `experiments/assets/mazeImages/`. [experimental_assets.json](../references/experimental_assets.json) records their checksums. Task sources and note stimuli are under `experiments/human/`. Statistical reanalysis does not require rendering the task stimuli.

## Replace participant identifiers

Run the ID-replacement tool before preparing data for sharing:

```sh
python -m repro.pseudonymize \
  --source /path/to/private/source-data \
  --output build/pseudonymized-data-v1 \
  --mapping .private/participant-id-map.json --archive
```

The command writes new CSVs under `build/pseudonymized-data-v1/data/`; source files remain unchanged. It uses one mapping for human data, network inputs, simulation outputs, filenames and embedded account IDs. Composite simulation IDs retain their model/settings suffixes. The mapping stays in `.private/`, excluded from Git and public exports, with owner-only file permissions. Do not distribute that directory.

Python and R participant sorting, filename sorting, row order, schema and numeric cell strings are checked. These checks preserve participant seed assignment and trial chronology. Reusing the key produces the same labels; a changed ID set requires a separate versioned key. An existing output directory is never overwritten.

`ID_REPLACEMENT_CHECKS.json` records per-file counts and checksums. `config/data_archives.json` inside the output directory contains checksums for the new copies; the repository's original-input manifest is not replaced. With `--archive`, the tool also creates a deterministic CSV-only archive and records its checksum. It does not upload or publish data. Other metadata/free-text fields remain unless they contain an ID being replaced; this operation alone does not establish that every field is anonymous.
