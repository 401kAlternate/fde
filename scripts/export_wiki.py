"""Export versioned wiki pages to a new, reviewable directory (no network)."""
import argparse
import re
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path,
                        help="new directory; existing paths are refused")
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1] / "docs" / "wiki"
    files = sorted(source.glob("*.md"))
    if not files or not (source / "Home.md").is_file():
        parser.error("wiki sources missing")
    if args.destination.exists():
        parser.error("destination already exists; choose a new directory")
    names = {file.name for file in files}
    link_pattern = re.compile(r"\]\(([A-Za-z0-9_-]+\.md)\)")
    converted = {}
    for file in files:
        content = file.read_text(encoding="utf-8")
        missing = set(link_pattern.findall(content)) - names
        if missing:
            parser.error(f"{file.name} has missing internal pages: {sorted(missing)}")
        # The native GitHub Wiki resolves page slugs without .md.
        converted[file.name] = link_pattern.sub(lambda m: "](" + m[1][:-3] + ")", content)
    args.destination.mkdir(parents=True, exist_ok=False)
    for name, content in converted.items():
        (args.destination / name).write_text(content, encoding="utf-8")
    print(f"Exported {len(converted) - ('_Sidebar.md' in converted)} pages plus sidebar to {args.destination}")
    print("Review the export. This command does not modify or push a native wiki.")


if __name__ == "__main__":
    main()
