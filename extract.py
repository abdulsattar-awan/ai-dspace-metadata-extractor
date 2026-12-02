import os, json
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-3.5-flash"

PROMPT = """You are an expert library cataloguer.
Read this PDF (a thesis, article or report) and extract Dublin Core metadata.

Rules:
- IGNORE any repository cover page (e.g. a DSpace cover page). Use the real content of the document.
- dc.date.issued = the original publication or submission year of the work, NOT an upload date.
- Use "Last, First" for every person.
- If a value is not in the document, use "" (empty). Never guess.
- In "notes", mention any problem you noticed (e.g. cover page title or date differs from the real one).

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
    response = client.models.generate_content(
        model=MODEL,
        contents=[types.Part.from_bytes(data=pdf_bytes, mime_type="application/pdf"), PROMPT],
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    return json.loads(response.text)

# Test: sirf pehli PDF
first_pdf = os.path.join("theses", os.listdir("theses")[0])
print("File:", first_pdf)
print(json.dumps(extract_metadata(first_pdf), indent=2, ensure_ascii=False))