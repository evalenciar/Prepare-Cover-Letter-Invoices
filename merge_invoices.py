from __future__ import annotations

import re
import shutil
from pathlib import Path

from pypdf import PdfReader, PdfWriter


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

INVOICES_DIR = Path("./invoices")
LETTERS_DIR = Path("./letters")
OUTPUT_DIR = Path("./output")

UNMATCHED_DIR = Path("./unmatched_invoices")
UNMATCHED_INVOICES_DIR = UNMATCHED_DIR / "invoices"
UNMATCHED_LETTERS_DIR = UNMATCHED_DIR / "letters"


# ---------------------------------------------------------------------------
# Utility functions
# ---------------------------------------------------------------------------

def normalize_text(value: str) -> str:
    """
    Normalize text for matching.

    Example:
        "ABC Properties, LLC"
        -> "abc properties llc"
    """
    value = value.lower()
    value = value.replace("&", "and")
    value = re.sub(r"[^a-z0-9]+", " ", value)
    value = re.sub(r"\s+", " ", value)

    return value.strip()


def get_entity_from_invoice_filename(invoice_path: Path) -> str:
    """
    Extract the entity name from the second '-' delimited portion
    of the invoice filename.

    Example:
        "12345 - ABC Properties LLC - Invoice.pdf"

    Returns:
        "ABC Properties LLC"
    """
    parts = invoice_path.stem.split("-")

    if len(parts) < 2:
        raise ValueError(
            f"Invoice filename does not contain at least two "
            f"'-' delimited fields: {invoice_path.name}"
        )

    return parts[1].strip()


# ---------------------------------------------------------------------------
# Cover-letter processing
# ---------------------------------------------------------------------------

def build_letter_page_index(letter_pdf: Path) -> list[dict]:
    """
    Extract text from every cover-letter page.
    """
    reader = PdfReader(letter_pdf)

    pages = []

    for page_number, page in enumerate(reader.pages):
        text = page.extract_text() or ""

        pages.append(
            {
                "page_number": page_number,
                "text": text,
                "normalized_text": normalize_text(text),
            }
        )

    return pages


def find_matching_letter_page(
    entity_name: str,
    available_pages: list[dict],
) -> dict | None:
    """
    Find the matching cover-letter page from only pages that have
    not already been assigned.

    Once a page is matched successfully, it is removed from
    available_pages and cannot be considered again.
    """
    normalized_entity = normalize_text(entity_name)

    matches = [
        page
        for page in available_pages
        if normalized_entity in page["normalized_text"]
    ]

    if not matches:
        return None

    if len(matches) > 1:
        raise RuntimeError(
            f'Entity "{entity_name}" matched multiple available '
            f'cover-letter pages: '
            f'{[page["page_number"] + 1 for page in matches]}'
        )

    return matches[0]


# ---------------------------------------------------------------------------
# PDF processing
# ---------------------------------------------------------------------------

def merge_letter_and_invoice(
    letter_pdf: Path,
    letter_page_number: int,
    invoice_pdf: Path,
    output_pdf: Path,
) -> None:
    """
    Create a new PDF containing:

        1. Matching cover-letter page
        2. Entire invoice PDF
    """
    letter_reader = PdfReader(letter_pdf)
    invoice_reader = PdfReader(invoice_pdf)

    writer = PdfWriter()

    # Cover letter first
    writer.add_page(letter_reader.pages[letter_page_number])

    # Entire invoice second
    for page in invoice_reader.pages:
        writer.add_page(page)

    output_pdf.parent.mkdir(parents=True, exist_ok=True)

    with output_pdf.open("wb") as file:
        writer.write(file)


def save_single_letter_page(
    letter_pdf: Path,
    page_number: int,
    output_pdf: Path,
) -> None:
    """
    Save one page from the large cover-letter PDF as its own PDF.
    """
    reader = PdfReader(letter_pdf)
    writer = PdfWriter()

    writer.add_page(reader.pages[page_number])

    output_pdf.parent.mkdir(parents=True, exist_ok=True)

    with output_pdf.open("wb") as file:
        writer.write(file)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    # ---------------------------------------------------------------
    # Create output directories
    # ---------------------------------------------------------------

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    UNMATCHED_INVOICES_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    UNMATCHED_LETTERS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    # ---------------------------------------------------------------
    # Find the single cover-letter PDF
    # ---------------------------------------------------------------

    letter_files = list(LETTERS_DIR.glob("*.pdf"))

    if len(letter_files) == 0:
        raise FileNotFoundError(
            f"No PDF file found in {LETTERS_DIR}"
        )

    if len(letter_files) > 1:
        raise RuntimeError(
            f"Expected exactly one cover-letter PDF in {LETTERS_DIR}, "
            f"but found {len(letter_files)}."
        )

    letter_pdf = letter_files[0]

    # ---------------------------------------------------------------
    # Find invoices
    # ---------------------------------------------------------------

    invoice_files = sorted(INVOICES_DIR.glob("*.pdf"))

    if not invoice_files:
        raise FileNotFoundError(
            f"No PDF invoices found in {INVOICES_DIR}"
        )

    print(f"Cover-letter PDF: {letter_pdf.name}")
    print(f"Invoices found:   {len(invoice_files)}")

    # ---------------------------------------------------------------
    # Extract cover-letter text
    # ---------------------------------------------------------------

    print("\nReading cover-letter pages...")

    letter_pages = build_letter_page_index(letter_pdf)

    print(f"Cover-letter pages found: {len(letter_pages)}\n")

    # Only pages in this list are eligible for future matching.
    available_letter_pages = letter_pages.copy()

    successful = []
    unmatched = []
    errors = []

    # ---------------------------------------------------------------
    # Match and merge
    # ---------------------------------------------------------------

    for invoice_path in invoice_files:
        try:
            entity_name = get_entity_from_invoice_filename(
                invoice_path
            )

            matched_letter = find_matching_letter_page(
                entity_name,
                available_letter_pages,
            )

            # -------------------------------------------------------
            # No matching cover letter
            # -------------------------------------------------------

            if matched_letter is None:
                print(
                    f"[NO MATCH] {invoice_path.name} "
                    f"-> {entity_name}"
                )

                unmatched.append(
                    (invoice_path.name, entity_name)
                )

                # Copy invoice into unmatched directory
                unmatched_invoice_path = (
                    UNMATCHED_INVOICES_DIR / invoice_path.name
                )

                shutil.copy2(
                    invoice_path,
                    unmatched_invoice_path,
                )

                continue

            # -------------------------------------------------------
            # Successful match
            # -------------------------------------------------------

            page_number = matched_letter["page_number"]

            output_path = OUTPUT_DIR / invoice_path.name

            merge_letter_and_invoice(
                letter_pdf=letter_pdf,
                letter_page_number=page_number,
                invoice_pdf=invoice_path,
                output_pdf=output_path,
            )

            # Remove the successfully matched letter from the
            # available candidate pool.
            available_letter_pages.remove(matched_letter)

            successful.append(
                (
                    invoice_path.name,
                    entity_name,
                    page_number + 1,
                )
            )

            print(
                f"[OK] {invoice_path.name} "
                f"-> Letter page {page_number + 1}"
            )

        except Exception as exc:
            print(
                f"[ERROR] {invoice_path.name}: {exc}"
            )

            errors.append(
                (invoice_path.name, str(exc))
            )

            # Also copy invoices that produced processing errors
            # so they can be reviewed manually.
            error_invoice_path = (
                UNMATCHED_INVOICES_DIR / invoice_path.name
            )

            shutil.copy2(
                invoice_path,
                error_invoice_path,
            )

    # ---------------------------------------------------------------
    # Save unmatched cover letters as individual PDFs
    # ---------------------------------------------------------------

    if available_letter_pages:
        print("\nSaving unmatched cover letters...")

        for page in available_letter_pages:
            page_number = page["page_number"]

            # Use the original page number so the source page can
            # easily be identified.
            unmatched_letter_path = (
                UNMATCHED_LETTERS_DIR
                / f"Cover Letter - Page {page_number + 1}.pdf"
            )

            save_single_letter_page(
                letter_pdf=letter_pdf,
                page_number=page_number,
                output_pdf=unmatched_letter_path,
            )

            print(
                f"[UNMATCHED LETTER] "
                f"Page {page_number + 1} "
                f"-> {unmatched_letter_path.name}"
            )

    # ---------------------------------------------------------------
    # Summary
    # ---------------------------------------------------------------

    print("\n" + "=" * 70)
    print("PROCESSING COMPLETE")
    print("=" * 70)

    print(f"Invoices:          {len(invoice_files)}")
    print(f"Letter pages:      {len(letter_pages)}")
    print(f"Successfully made: {len(successful)}")
    print(f"Unmatched invoices:{len(unmatched)}")
    print(f"Errors:            {len(errors)}")
    print(f"Unused letters:    {len(available_letter_pages)}")

    # ---------------------------------------------------------------
    # Unmatched cover letters
    # ---------------------------------------------------------------

    if available_letter_pages:
        print("\nCover-letter pages that were not matched:")

        for page in available_letter_pages:
            print(
                f"  Page {page['page_number'] + 1}"
            )

    # ---------------------------------------------------------------
    # Unmatched invoices
    # ---------------------------------------------------------------

    if unmatched:
        print("\nInvoices without a matching cover letter:")

        for filename, entity in unmatched:
            print(f"  {filename}")
            print(f"      Entity: {entity}")

    # ---------------------------------------------------------------
    # Errors
    # ---------------------------------------------------------------

    if errors:
        print("\nErrors:")

        for filename, error in errors:
            print(f"  {filename}")
            print(f"      {error}")

    # ---------------------------------------------------------------
    # Successful matches
    # ---------------------------------------------------------------

    if successful:
        print("\nSuccessful matches:")

        for filename, entity, page_number in successful:
            print(
                f"  Page {page_number}: "
                f"{entity} -> {filename}"
            )

    print(f"\nMerged output:     {OUTPUT_DIR.resolve()}")
    print(f"Unmatched review:  {UNMATCHED_DIR.resolve()}")


if __name__ == "__main__":
    main()