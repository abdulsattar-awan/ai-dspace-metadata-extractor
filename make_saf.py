import os, csv, shutil
from xml.sax.saxutils import escape

CSV_FILE = "dspace_import_FINAL.csv"   # librarian review ke baad wali file
PDF_FOLDER = "theses"
SAF_FOLDER = "saf"

rows = list(csv.DictReader(open(CSV_FILE, encoding="utf-8", newline="")))
pdfs = sorted(f for f in os.listdir(PDF_FOLDER) if f.lower().endswith(".pdf"))

if len(rows) != len(pdfs):
    raise SystemExit(f"CSV mein {len(rows)} rows hain lekin {len(pdfs)} PDFs. Pehle dono barabar karein.")

if os.path.exists(SAF_FOLDER):
    shutil.rmtree(SAF_FOLDER)   # purana SAF folder hata kar naya banao

for n, (row, pdf) in enumerate(zip(rows, pdfs), 1):
    # check: PDF aur CSV row aik hi thesis ki hain?
    surname = row["dc.contributor.author"].split(",")[0]
    first_word = row["dc.title"].split()[0]
    ok = surname.lower() in pdf.lower() or first_word.lower() in pdf.lower()
    print(f"item_{n:03} | {'OK   ' if ok else 'CHECK'} | {pdf}  <->  {surname}")

    folder = os.path.join(SAF_FOLDER, f"item_{n:03}")
    os.makedirs(folder)

    # 1) dublin_core.xml
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<dublin_core>"]
    for key, value in row.items():
        if not key.startswith("dc.") or not value.strip():
            continue
        parts = key.split(".")
        element = parts[1]
        qualifier = parts[2] if len(parts) > 2 else "none"
        for v in value.split("||"):
            lines.append(f'  <dcvalue element="{element}" qualifier="{qualifier}">{escape(v.strip())}</dcvalue>')
    lines.append("</dublin_core>")
    with open(os.path.join(folder, "dublin_core.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    # 2) PDF copy
    shutil.copy(os.path.join(PDF_FOLDER, pdf), os.path.join(folder, pdf))

    # 3) contents file
    with open(os.path.join(folder, "contents"), "w", encoding="utf-8") as f:
        f.write(f"{pdf}\tbundle:ORIGINAL\n")

print(f"\nSAF tayyar: {len(rows)} items '{SAF_FOLDER}' folder mein")