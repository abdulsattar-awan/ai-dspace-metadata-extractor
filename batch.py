import os, json, csv, time
from dotenv import load_dotenv
from google import genai
from google.genai import types, errors
import httpx

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODELS = ["gemini-3.6-flash", "gemini-3.7-flash", "gemini-3.5-flash-lite", "gemini-flash-latest"]
COLLECTION = "10673/1894"   # demo.dspace.org > FMH Theses Test > AI Extracted Theses
PDF_FOLDER = "theses"

PROMPT = """You are an expert library cataloguer.
Read this PDF (a thesis, article or report) and extract Dublin Core metadata.

Rules:
- IGNORE any repository cover page (e.g. a DSpace cover page). Use the real content of the document.
- dc.date.issued = the original publication or submission year of the work, NOT an upload date.
- Use "Last, First" for every person.
- If a value is not in the document, use "" (empty). Never guess.
- In "notes", mention any problem you noticed (e.g. cover page title or date differs from the real one).
- dc.type MUST be exactly one of: Article, Book, Book chapter, Thesis, Technical Report, Working Paper, Preprint, Presentation, Dataset, Other. If nothing fits (e.g. a book review), choose the closest one and explain in "notes".
- dc.subject: ONLY copy keywords that are explicitly listed in the document (e.g. a "Keywords" line). Do NOT create subjects from the title. If there are none, use [].
- dc.title: use sentence case as in library cataloguing (RDA): capitalize only the first word, proper nouns (e.g. Pakistan) and acronyms (e.g. LIS, ICT). Example: "Digital reference services in university libraries of Pakistan". Never ALL CAPS. Keep special forms like hashtags exactly as written.
- For a review of another work, dc.contributor.author = the REVIEWER, never the authors of the reviewed book.
- dc.description.abstract: copy ONLY an abstract that is written in the document. Never write your own summary. If there is none, use "".
- The abstract often continues on the next page. Read until the abstract really ends (usually just before "Keywords", "Dedication", "Acknowledgements" or "Table of Contents") and include ALL of it. If it still looks cut off, say so in "notes".
- dc.language.iso: always fill it, using a 2-letter code (e.g. "en", "ur").

Return ONLY this JSON:
{
  "dc.title": "",
  "dc.contributor.author": [],
  "dc.contributor.advisor": [],
  "dc.date.issued": "",
  "dc.publisher": "",
  "dc.type": "",
  "dc.language.iso": "",
  "dc.subject": [],
  "dc.description.abstract": "",
  "notes": ""
}"""

FIELDS = ["dc.title", "dc.contributor.author", "dc.contributor.advisor",
          "dc.date.issued", "dc.publisher", "dc.type", "dc.language.iso",
          "dc.subject", "dc.description.abstract"]

NO_ABSTRACT = '\n\nIMPORTANT: For this document set "dc.description.abstract" to "" (empty). Do not copy long passages.'


def extract_metadata(pdf_path):
    size_mb = os.path.getsize(pdf_path) / (1024 * 1024)
    if size_mb > 15:
        print(f"   Bari file ({size_mb:.0f} MB), File API se upload ho rahi hai...")
        pdf_part = client.files.upload(file=pdf_path)
        while pdf_part.state.name == "PROCESSING":
            time.sleep(5)
            pdf_part = client.files.get(name=pdf_part.name)
    else:
        with open(pdf_path, "rb") as f:
            pdf_part = types.Part.from_bytes(data=f.read(), mime_type="application/pdf")

    prompt = PROMPT
    for model in MODELS:
        for attempt in range(1, 4):
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=[pdf_part, prompt],
                    config=types.GenerateContentConfig(response_mime_type="application/json"),
                )
                if not response.text:
                    reason = response.candidates[0].finish_reason if response.candidates else "no candidates"
                    if "RECITATION" in str(reason) and prompt == PROMPT:
                        print("   RECITATION: abstract ke baghair dobara koshish...")
                        prompt = PROMPT + NO_ABSTRACT
                        continue
                    print(f"   {model} ne khali jawab diya ({reason}), agla model...")
                    break
                data = json.loads(response.text)
                if prompt != PROMPT:
                    data["notes"] = (data.get("notes", "") + " Abstract not extracted (AI recitation block), please add it manually.").strip()
                return data
            except errors.APIError as e:
                if e.code in (429, 503):
                    wait = attempt * 10
                    print(f"   {model} busy ({e.code}), {wait} second baad dobara...")
                    time.sleep(wait)
                else:
                    print(f"   {model} error ({e.code}), agla model...")
                    break
            except httpx.TransportError as e:
                wait = attempt * 10
                print(f"   Internet ka masla ({e}), {wait} second baad dobara...")
                time.sleep(wait)
        print(f"   {model} nahi chala, agla model try kar raha hoon...")
    raise RuntimeError("Saare models busy hain")

def to_cell(value):
    # DSpace CSV mein aik se zyada values "||" se alag hoti hain
    if isinstance(value, list):
        return "||".join(v.strip() for v in value if v and v.strip())
    return (value or "").strip()

pdfs = sorted(f for f in os.listdir(PDF_FOLDER) if f.lower().endswith(".pdf"))
print(f"{len(pdfs)} PDFs mili\n")

dspace_rows, report_rows = [], []
for i, name in enumerate(pdfs, 1):
    print(f"[{i}/{len(pdfs)}] {name}")
    try:
        data = extract_metadata(os.path.join(PDF_FOLDER, name))
        row = {"id": "+", "collection": COLLECTION}
        for field in FIELDS:
            row[field] = to_cell(data.get(field))
        dspace_rows.append(row)
        report_rows.append({"file": name, "status": "OK", "title": row["dc.title"], "notes": data.get("notes", "")})
        print("   OK:", row["dc.title"][:60])
    except Exception as e:
        report_rows.append({"file": name, "status": "ERROR", "title": "", "notes": str(e)[:200]})
        print("   ERROR:", e)
    time.sleep(10)   # har PDF ke baad 10 second ka waqfa (429 se bachne ke liye)

with open("dspace_import.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["id", "collection"] + FIELDS)
    writer.writeheader()
    writer.writerows(dspace_rows)

with open("review_report.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=["file", "status", "title", "notes"])
    writer.writeheader()
    writer.writerows(report_rows)

print(f"\nMukammal: {len(dspace_rows)} OK, {len(pdfs) - len(dspace_rows)} ERROR")
print("Files: dspace_import.csv aur review_report.csv")