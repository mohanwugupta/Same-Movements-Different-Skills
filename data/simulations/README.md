# Saved simulation data

These files are inputs to the statistical analyses. `srn/` contains saved participant-network training outputs, and `parameter_sweeps/` contains parameter-grid outputs.

`make reproduce` reads these files and writes new tables and plots under BUILD. `make reproduce-all` trains new networks in a separate BUILD directory before analyzing them. Checksums are listed in [the data manifest](../../config/data_archives.json). Simulation CSVs are excluded from public code exports.
