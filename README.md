# AI Thesis Metadata Extractor for DSpace

Extracts Dublin Core metadata from PDF theses with Google Gemini and builds a DSpace Simple Archive Format (SAF) package, so each thesis is imported **with its PDF attached**.

Built by a librarian to cut the time spent on manual cataloguing of repository items.

## Workflow

```
PDF theses → Gemini (extract.py) → JSON per thesis → librarian review → SAF ZIP (make_saf.py) → DSpace
```

1. `python extract.py` reads every PDF in `theses/`, sends it to Gemini with cataloguing rules, and saves:
   - one JSON file per thesis in `results/`
   - `dspace_import.csv` for a metadata-only CSV import (optional)
2. The librarian checks each JSON file in `results/`, especially the `notes` field, and corrects it if needed.
3. `python make_saf.py` builds a `saf/` folder (one `item_` folder per thesis with `dublin_core.xml`, `contents` and the PDF) and zips it as `saf_package.zip`.
4. In DSpace: **Import → Batch Import (ZIP)**, choose the collection, run **Validate Only** first, then import.

## Cataloguing rules in the prompt

- Ignores repository cover pages and uses the real content of the document
- `dc.date.issued` = original publication or submission year, not an upload date
- Every person in "Last, First" format
- Missing values are left empty, never guessed
- `dc.language.iso` as a 2-letter ISO 639-1 code (e.g. `en`, `ur`)
- `dc.type` limited to: Thesis, Article, Report
- `dc.description.abstract` is a short AI summary (max 3 sentences), not a copy of the author's abstract
- Any problem the AI notices (e.g. a cover page with a wrong date) is written in `notes` for the librarian

## How `make_saf.py` builds the XML

- Only `dc.*` fields go into `dublin_core.xml`; the AI `notes` are left out
- Multiple values (authors, advisors, subjects) become separate `<dcvalue>` lines
- Empty values are skipped, so no blank fields appear in DSpace
- Special characters such as `&` are escaped, so the XML never breaks

## Reliability

- Model fallback: if one Gemini model fails, the next one in the list is tried (10-second wait between tries)
- Results are cached in `results/`; on a re-run, finished theses are not sent to Gemini again
- A PDF that fails on every model is skipped and does not stop the batch

## Tested

- 5 real doctoral and master's theses
- Imported on demo.dspace.org (DSpace 10) with SAF: all 5 items created as Open Access items with their PDFs attached

## Setup

```
pip install google-genai python-dotenv
```

Create a `.env` file:
```
GEMINI_API_KEY=your_key_here
```

Put the PDFs in `theses/`, then run:
```
python extract.py
python make_saf.py
```

For the optional CSV import, set `COLLECTION` in `extract.py` to your DSpace collection handle.

## Files

- `extract.py`: PDFs → Gemini → JSON results + `dspace_import.csv`
- `make_saf.py`: JSON results + PDFs → SAF package (`saf_package.zip`)
- `list_models.py`: lists the Gemini models available for your key

## Limitations

- The abstract is an AI summary. If your repository policy requires the author's own abstract, replace it during review.
- The librarian should always review the JSON results before building the SAF package.
- After an import, check the mapfile: if it is 0 B, no items were created.

## Author

Hafiz Abdul Sattar Awan, Librarian