from __future__ import annotations

import shutil
from pathlib import Path


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

OUTPUT_DIR = Path("./output")
PUBLISH_DIR = Path("./publish")


# ---------------------------------------------------------------------------
# Filename processing
# ---------------------------------------------------------------------------

def get_publish_filename(filename: str) -> str:
    """
    Remove the first '-' delimited portion of the filename.

    Example:
        "12345 - ABC Properties LLC - Invoice.pdf"

    Returns:
        "ABC Properties LLC - Invoice.pdf"
    """
    path = Path(filename)

    parts = path.stem.split("-")

    if len(parts) < 2:
        raise ValueError(
            f"Filename does not contain at least two "
            f"'-' delimited portions: {filename}"
        )

    # Remove first portion and rejoin everything else.
    new_stem = " - ".join(
        part.strip()
        for part in parts[1:]
    )

    return f"{new_stem}{path.suffix}"


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    PUBLISH_DIR.mkdir(parents=True, exist_ok=True)

    pdf_files = sorted(OUTPUT_DIR.glob("*.pdf"))

    if not pdf_files:
        raise FileNotFoundError(
            f"No PDF files found in {OUTPUT_DIR.resolve()}"
        )

    print(f"PDFs found: {len(pdf_files)}")
    print(f"Source:     {OUTPUT_DIR.resolve()}")
    print(f"Publish:    {PUBLISH_DIR.resolve()}\n")

    successful = []
    errors = []

    for source_path in pdf_files:
        try:
            publish_filename = get_publish_filename(
                source_path.name
            )

            destination_path = (
                PUBLISH_DIR / publish_filename
            )

            # Prevent accidentally overwriting another file
            if destination_path.exists():
                raise FileExistsError(
                    f"Publish file already exists: "
                    f"{destination_path.name}"
                )

            shutil.copy2(
                source_path,
                destination_path,
            )

            successful.append(
                (
                    source_path.name,
                    publish_filename,
                )
            )

            print(
                f"[OK] {source_path.name}"
                f"\n     -> {publish_filename}"
            )

        except Exception as exc:
            errors.append(
                (source_path.name, str(exc))
            )

            print(
                f"[ERROR] {source_path.name}: {exc}"
            )

    # -----------------------------------------------------------------------
    # Summary
    # -----------------------------------------------------------------------

    print("\n" + "=" * 70)
    print("PUBLISH PREPARATION COMPLETE")
    print("=" * 70)

    print(f"Source PDFs: {len(pdf_files)}")
    print(f"Published:   {len(successful)}")
    print(f"Errors:      {len(errors)}")

    if errors:
        print("\nErrors:")

        for filename, error in errors:
            print(f"  {filename}")
            print(f"      {error}")

    print(f"\nPublish directory: {PUBLISH_DIR.resolve()}")


if __name__ == "__main__":
    main()