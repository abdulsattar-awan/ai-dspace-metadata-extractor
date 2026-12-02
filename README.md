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

- Retries on busy (503) and rate-limit (429) errors
- Model fallback: if one Gemini model is busy, the next one in the list is tried
- One failed PDF does not stop the batch

## Tested

Tested on sample PDFs and imported successfully into a test collection on demo.dspace.org (DSpace 10). The AI notes correctly flagged cover pages with wrong dates and wrong authors.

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

## Files

- `batch.py`: processes all PDFs and creates the CSV files
- `extract.py`: tests one PDF
- `list_models.py`: lists the Gemini models available for your key

## Limitations

- Creates metadata-only items (PDF files are not attached yet)
- The librarian should always check `review_report.csv` before importing

## Author

Hafiz Abdul Sattar Awan, Librarian