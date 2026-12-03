# Data availability

[config/data_archives.json](../config/data_archives.json) specifies archive SHA-256, input patterns, file counts and dataset digests. Inputs comprise human trial records/timelines and saved SRN training/sweep outputs. [The dictionary](DATA_DICTIONARY.md) describes the fields used by the code.

No public archive URL is configured. With installed inputs, `make data` checks their digests. Users with access to the input bundle can install it using `make data ARCHIVE=/absolute/path/reviewer-inputs-v1.tar.gz`. The command verifies its checksum and preserves existing differing files by refusing replacement.

Private participant identifiers and recruitment/session metadata are excluded from public code exports. The input bundle is not included in those exports; access and redistribution require the applicable data-sharing permissions. Participant relabeling must preserve sort order across linked files because sorted participant order determines network seeds.

Maze stimuli are stored once under `experiments/assets/mazeImages/`. [experimental_assets.json](../references/experimental_assets.json) records their checksums. Task sources and note stimuli are under `experiments/human/`. Statistical reanalysis does not require rendering the task stimuli.
