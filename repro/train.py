"""Run the supplied full participant pipeline without changing its defaults."""
import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output directory; original results must never be overwritten.")
    from srn.pipeline import process_dataset
    process_dataset(args.input, args.output)


if __name__ == "__main__":
    main()
