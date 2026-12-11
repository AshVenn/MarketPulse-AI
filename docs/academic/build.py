"""Compile the report and guide without touching application files."""

import argparse
from pathlib import Path
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", default="tectonic")
    parser.add_argument("--cached", action="store_true")
    args = parser.parse_args()
    compiler = shutil.which(args.compiler)
    if compiler is None:
        parser.error(f"Tectonic compiler was not found: {args.compiler}")
    compiler = Path(compiler).resolve()

    academic = Path(__file__).resolve().parent
    build = academic.parents[1] / "data" / "phase8-2"
    documents = (
        ("report", "MarketPulse_AI_Academic_Report.pdf"),
        ("guide", "MarketPulse_AI_Understanding_Guide.pdf"),
    )
    for folder, filename in documents:
        source = academic / folder
        output = build / folder
        output.mkdir(parents=True, exist_ok=True)
        command = [str(compiler), "--keep-logs", "--reruns", "3", "--outdir", str(output)]
        if args.cached:
            command.append("--only-cached")
        subprocess.run([*command, "main.tex"], cwd=source, check=True)
        shutil.copyfile(output / "main.pdf", source / filename)


if __name__ == "__main__":
    main()
