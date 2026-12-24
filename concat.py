#!/usr/bin/env python3

import argparse
from pathlib import Path

from zutil import getFileList


def main():
    parser = argparse.ArgumentParser(description="Concatenate files with selected extensions.")
    parser.add_argument("directory", type=Path)
    parser.add_argument("-o", "--output", type=Path, default=Path("concatenated.txt"))
    parser.add_argument(
        "-e",
        "--extensions",
        nargs="+",
        default=["kt", "css", "html", "js"],
    )
    args = parser.parse_args()

    directory = args.directory.expanduser().resolve()
    if not directory.is_dir():
        parser.error(f"Input directory does not exist: {directory}")

    files = sorted(getFileList(str(directory), *args.extensions))
    with args.output.expanduser().open("w", encoding="utf-8") as output:
        for file_path in files:
            path = Path(file_path)
            output.write(f"=== File: {path.relative_to(directory)} ===\n")
            output.write(path.read_text(encoding="utf-8"))
            output.write("\n\n")

    print(f"Concatenation complete. Output written to '{args.output}'.")


if __name__ == "__main__":
    main()
