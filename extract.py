import os
import json
import csv
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODELS = ["gemini-3.6-flash", "gemini-3.7-flash", "gemini-3.5-flash-lite", "gemini-flash-latest"]
COLLECTION = "10673/1277"   # demo.dspace.org > FMH Theses Test > AI Extracted Theses
RESULTS_FOLDER = "results"

PROMPT = """You are an expert library cataloguer.
Read this PDF (a thesis, article or report) and extract Dublin Core metadata.

Rules:
- IGNORE any repository cover page (e.g. a DSpace cover page). Use the real content of the document.
- dc.date.issued = the original publication or submission year of the work, NOT an upload date.
- Use "Last, First" for every person.
- dc.title in RDA sentence case: capitalize only the first word, the first word after a colon, and proper nouns (people, places, organizations, acronyms). Never use ALL CAPITALS.
  Example: "FUNDING THE ACADEMIC LIBRARY: AN ETHNOGRAPHIC STUDY" or "Funding the Academic Library: An Ethnographic Study" must become "Funding the academic library: An ethnographic study". Do NOT capitalize every word.
- If a value is not in the document, use "" (empty). Never guess.
- In "notes", mention any problem you noticed (e.g. cover page title or date differs from the real one).
- For dc.description.abstract, write a short summary (max 3 sentences) in your own words. Do NOT copy the abstract word for word.
- dc.language.iso = a 2-letter ISO 639-1 code (e.g. "en", "ur"). Do NOT use 3-letter codes.
- dc.type = exactly one of: "Thesis", "Article", "Report". Use no other words.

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


def extract_metadata(pdf_path):
    with open(pdf_path, "rb") as f:
        pdf_bytes = f.read()
    for model in MODELS:
        try:
            response = client.models.generate_content(
                model=model,
                contents=[
                    types.Part.from_bytes(data=pdf_bytes, mime_type="application/pdf"),
                    PROMPT,
                ],
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            print("Finish reason:", response.candidates[0].finish_reason)
            return json.loads(response.text)
        except Exception as e:
            print("Model", model, "nakam:", e)
            time.sleep(10)
    return None


def title_needs_check(title):
    if title.isupper():
        return True
    words = [w for w in title.split() if len(w) > 3]
    capitals = [w for w in words if w[0].isupper()]
    return len(capitals) > len(words) / 2


os.makedirs(RESULTS_FOLDER, exist_ok=True)
rows = []

# Har PDF ke liye
for file_name in sorted(os.listdir("theses")):
    if not file_name.lower().endswith(".pdf"):
        continue
    pdf_path = os.path.join("theses", file_name)
    result_path = os.path.join(RESULTS_FOLDER, file_name + ".json")
    print("File:", pdf_path)

    if os.path.exists(result_path):
        with open(result_path, encoding="utf-8") as f:
            data = json.load(f)
        print("Pehle se mojood, Gemini skip:", file_name)
    else:
        data = extract_metadata(pdf_path)
        if data is None:
            print("Skipped:", file_name)
            continue
        if title_needs_check(data["dc.title"]):
            data["notes"] = data.get("notes", "") + " | CHECK: title is not in sentence case."
            print("Title check needed:", file_name)
        with open(result_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    data["file"] = file_name
    rows.append(data)

print("Total theses done:", len(rows))

columns = ["id", "collection", "dc.title", "dc.contributor.author",
           "dc.contributor.advisor", "dc.date.issued", "dc.publisher",
           "dc.type", "dc.language.iso", "dc.subject",
           "dc.description.abstract"]

with open("dspace_import.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(columns)
    for row in rows:
        writer.writerow([
            "+",
            COLLECTION,
            row["dc.title"],
            "||".join(row["dc.contributor.author"]),
            "||".join(row["dc.contributor.advisor"]),
            row["dc.date.issued"],
            row["dc.publisher"],
            row["dc.type"],
            row["dc.language.iso"],
            "||".join(row["dc.subject"]),
            row["dc.description.abstract"],
        ])

print("CSV saved: dspace_import.csv")
