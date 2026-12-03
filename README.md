# AI Thesis Metadata Extractor for DSpace

Extracts Dublin Core metadata from PDF theses and articles with Google Gemini, then creates a CSV file that can be bulk-imported into DSpace.

Built by a librarian to cut the time spent on manual cataloguing of repository items.

## What it does

1. Reads every PDF in the `theses/` folder
2. Sends each PDF to Gemini with cataloguing rules
3. Saves two files:
   - `dspace_import.csv`: ready for **DSpace → Import → Metadata**
   - `review_report.csv`: AI notes for the librarian to check

## Cataloguing rules in the prompt

- Ignores repository cover pages and uses the real content of the document
- `dc.date.issued` = original publication year, not the upload date
- Names in "Last, First" format; multiple values separated by `||`
- `dc.type` limited to a controlled list (Article, Book, Thesis, Technical Report, ...)
- Subjects only from keywords written in the document, never invented
- Abstract only copied from the document, never written by the AI
- For a review, the author is the reviewer, not the authors of the reviewed book

## Reliability

- Retries on busy (503), rate-limit (429) and internet connection errors
- Model fallback: if one Gemini model is busy, the next one in the list is tried
- Large PDFs (over 15 MB) are sent through the Gemini File API
- If Gemini blocks the abstract (RECITATION), the script retries without the abstract and flags it in the report for the librarian
- Pause between PDFs to stay within the free API quota
- One failed PDF does not stop the batch
## Tested

- 5 real PhD/doctoral theses from university repositories (Loughborough, QUT, Tennessee, Marshall), including a 26 MB PDF
- All imported successfully into a test collection on demo.dspace.org (DSpace 10)
- The AI notes correctly flagged repository cover pages with wrong dates (e.g. 1975 instead of 2025, upload year 2019 instead of submission year 2014)
- Advisors, titles in RDA sentence case and author keywords were extracted correctly
- Found during testing: abstracts were cut where they continued on the next page. Fixed with a prompt rule and re-tested on the longest abstract (628 words)
## Setup

```
pip install google-genai python-dotenv
```

Create a `.env` file:
```
GEMINI_API_KEY=your_key_here
```

In `batch.py`, set `COLLECTION` to your DSpace collection handle, put PDFs in `theses/`, then run:
```
python batch.py

```
## Import with PDF files (SAF)

After the librarian has reviewed the metadata and saved it as `dspace_import_FINAL.csv`:

1. Run `python make_saf.py`. It builds a Simple Archive Format folder (`saf/`) with `dublin_core.xml`, `contents` and the PDF for every item
2. Zip the item folders and import them in DSpace via **Import → Batch** (validate first)
3. Check the mapfile: if it is 0 B, no items were created

Tested on demo.dspace.org: 5 theses imported as Open Access items with their PDFs attached.

## Files

- `batch.py`: processes all PDFs and creates the CSV files
- `extract.py`: tests one PDF
- `list_models.py`: lists the Gemini models available for your key
- `make_saf.py`: builds a DSpace SAF package (metadata + PDFs) from the reviewed CSV
## Limitations

- The CSV import creates metadata-only items; use `make_saf.py` (SAF) to attach the PDF files
- The librarian should always check `review_report.csv` before importing

## Author

Hafiz Abdul Sattar Awan, Librarian
- `make_saf.py`: builds a DSpace SAF package (metadata + PDFs) from the reviewed CSV