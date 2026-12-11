"""Build only the understanding guide from source excerpts in this checkout."""

import argparse
from pathlib import Path
import re
import shutil
import subprocess


LISTING = re.compile(r"\\shown\{([^{}]+)\}\{[^{}]+\}\{(\d+)\}\{(\d+)\}")
GLYPHS = {
    "\N{EM DASH}": r"(*@\textnormal{\textemdash}@*)",
    "\N{EURO SIGN}": r"(*@\textnormal{\texteuro}@*)",
}


def prepare_listings(guide, root, output):
    """Keep the printed line numbers aligned with the original source files."""
    for chapter in sorted((guide / "chapters").glob("*.tex")):
        for source, first, last in LISTING.findall(chapter.read_text(encoding="utf-8")):
            lines = (root / source).read_text(encoding="utf-8").splitlines()
            if not 1 <= int(first) <= int(last) <= len(lines):
                raise ValueError(f"{chapter.name}: invalid line range for {source}")
            snippet = "\n".join(lines[int(first) - 1 : int(last)]) + "\n"
            for glyph, tex in GLYPHS.items():
                snippet = snippet.replace(glyph, tex)
            destination = output / "listings" / f"{source}.{first}-{last}.lst"
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(snippet, encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", default="tectonic")
    parser.add_argument("--cached", action="store_true")
    args = parser.parse_args()
    compiler = shutil.which(args.compiler)
    if compiler is None:
        parser.error(f"Tectonic was not found: {args.compiler}")

    guide = Path(__file__).resolve().parent
    root = guide.parents[2]
    output = root / "data" / "phase8-2" / "guide"
    prepare_listings(guide, root, output)
    command = [
        str(Path(compiler).resolve()), "--keep-logs", "--reruns", "3",
        "--outdir", str(output),
    ]
    if args.cached:
        command.append("--only-cached")
    subprocess.run([*command, "main.tex"], cwd=guide, check=True)
    shutil.copyfile(output / "main.pdf", guide / "MarketPulse_AI_Understanding_Guide.pdf")


if __name__ == "__main__":
    main()
