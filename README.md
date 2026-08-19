# Prepare Cover Letter Invoices
The purpose of this repository is to quickly combine cover letters with their respective invoices in order to send them out to customers.

The long-term goal is that these tools will eventually be incorporated into the myTaxProtests web app.

## Steps
1. Upload all of the invoices pdfs to `/invoices`
2. The cover letters need to be in PDF format (either as a combined PDF or individual PDFs). Save these to `/letters`. *Note: This system assumes that there is ONLY one cover letter per page.*
3. Run the command `uv run python merge_invoices.py`
4. Review the results in the terminal. There many be a need for manual merging (see notes in next section for this).
5. All merged cover letters and invoices can be polished further by removing the leading text on the filename (e.g., "Parulian - "). Run the command `uv run python polish_filename.py`
6. If there are cover letters without invoices, they can be polished as well to only display the entity name. Run the command `uv run python polish_filename_no_invoice.py`

## Manual Merging
This requires using the following directories, finding matching PDFs, and then manually merging them.
- Unmatched invoices directory: `/unmatched_invoices/invoices`
- Unmatched cover letters directory: `/unmatched_invoices/letters`