# Data

[Input manifests](../config/data_archives.json) define archive checksums, dataset digests and file counts. Run `make data` to verify installed inputs. Missing inputs are downloaded from the versioned release specified in the manifest. Private participant CSVs are excluded from public code exports.

See [data availability](../docs/DATA_AVAILABILITY.md) and the [field dictionary](../docs/DATA_DICTIONARY.md).

Saved network training outputs are in [simulations/](simulations/README.md). They are inputs to the analyses; new tables and plots are written under BUILD.
