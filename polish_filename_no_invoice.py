from __future__ import annotations

import re
import shutil
from pathlib import Path

from pypdf import PdfReader


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

UNMATCHED_LETTERS_DIR = Path("./unmatched_invoices/letters")
PUBLISH_NO_INVOICE_DIR = Path("./publish_no_invoice")


# ---------------------------------------------------------------------------
# Entity extraction
# ---------------------------------------------------------------------------

def extract_entity_name(pdf_path: Path) -> str:
    """
    Extract the entity name from a line formatted like:

        Dear ABC Properties LLC,

    Returns:
        "ABC Properties LLC"
    """
    reader = PdfReader(pdf_path)

    if len(reader.pages) == 0:
        raise ValueError("PDF contains no pages.")

    text = reader.pages[0].extract_text() or ""

    match = re.search(
        r"Dear\s+(.+?),",
        text,
        flags=re.IGNORECASE,
    )

    if not match:
        raise ValueError(
            'Could not find a line matching "Dear {ENTITY_NAME},"'
        )

    entity_name = match.group(1).strip()

    if not entity_name:
        raise ValueError("Extracted entity name is empty.")

    return entity_name


def sanitize_filename(value: str) -> str:
    """
    Remove characters that are invalid in Windows filenames.
    """
    value = re.sub(r'[<>:"/\\|?*]', "", value)
    value = re.sub(r"\s+", " ", value)

    return value.strip().rstrip(".")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    PUBLISH_NO_INVOICE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    pdf_files = sorted(
        UNMATCHED_LETTERS_DIR.glob("*.pdf")
    )

    if not pdf_files:
        raise FileNotFoundError(
            f"No PDF files found in "
            f"{UNMATCHED_LETTERS_DIR.resolve()}"
        )

    print(f"Unmatched letters found: {len(pdf_files)}")
    print(
        f"Source:  {UNMATCHED_LETTERS_DIR.resolve()}"
    )
    print(
        f"Publish: {PUBLISH_NO_INVOICE_DIR.resolve()}\n"
    )

    successful = []
    errors = []

    for source_path in pdf_files:
        try:
            entity_name = extract_entity_name(
                source_path
            )

            safe_entity_name = sanitize_filename(
                entity_name
            )

            if not safe_entity_name:
                raise ValueError(
                    "Entity name became empty after "
                    "filename sanitization."
                )

            publish_filename = (
                f"{safe_entity_name}.pdf"
            )

            destination_path = (
                PUBLISH_NO_INVOICE_DIR
                / publish_filename
            )

            if destination_path.exists():
                raise FileExistsError(
                    f"Publish file already exists: "
                    f"{publish_filename}"
                )

            shutil.copy2(
                source_path,
                destination_path,
            )

            successful.append(
                (
                    source_path.name,
                    entity_name,
                    publish_filename,
                )
            )

            print(
                f"[OK] {source_path.name}"
                f"\n     Entity: {entity_name}"
                f"\n     -> {publish_filename}"
            )

        except Exception as exc:
            errors.append(
                (
                    source_path.name,
                    str(exc),
                )
            )

            print(
                f"[ERROR] {source_path.name}: {exc}"
            )

    # -----------------------------------------------------------------------
    # Summary
    # -----------------------------------------------------------------------

    print("\n" + "=" * 70)
    print("NO-INVOICE LETTER PREPARATION COMPLETE")
    print("=" * 70)

    print(f"Source letters: {len(pdf_files)}")
    print(f"Published:      {len(successful)}")
    print(f"Errors:         {len(errors)}")

    if errors:
        print("\nErrors:")

        for filename, error in errors:
            print(f"  {filename}")
            print(f"      {error}")

    print(
        f"\nPublish directory: "
        f"{PUBLISH_NO_INVOICE_DIR.resolve()}"
    )


if __name__ == "__main__":
    main()