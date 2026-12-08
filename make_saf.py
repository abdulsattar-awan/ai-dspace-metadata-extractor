import os
import json
import shutil
from xml.sax.saxutils import escape


RESULTS_FOLDER = "results"
PDF_FOLDER = "theses"
SAF_FOLDER = "saf"


def make_dublin_core(data):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<dublin_core>']
    for key, value in data.items():
        if not key.startswith("dc."):
            continue
        parts = key.split(".")
        element = parts[1]
        qualifier = parts[2] if len(parts) > 2 else "none"
        if not isinstance(value, list):
            value = [value]
        for item in value:
            item = str(item).strip()
            if not item:
                continue
            lines.append(f'  <dcvalue element="{element}" qualifier="{qualifier}">{escape(item)}</dcvalue>')
    lines.append('</dublin_core>')
    return "\n".join(lines)


def make_item(number, data, pdf_name):
    item_folder = os.path.join(SAF_FOLDER, f"item_{number:03d}")
    os.makedirs(item_folder, exist_ok=True)

    xml_path = os.path.join(item_folder, "dublin_core.xml")
    with open(xml_path, "w", encoding="utf-8") as f:
        f.write(make_dublin_core(data))

    shutil.copy(os.path.join(PDF_FOLDER, pdf_name), item_folder)

    contents_path = os.path.join(item_folder, "contents")
    with open(contents_path, "w", encoding="utf-8") as f:
        f.write(f"{pdf_name}\tbundle:ORIGINAL\n")
files = sorted(os.listdir(RESULTS_FOLDER))
for number, file_name in enumerate(files, start=1):
    with open(os.path.join(RESULTS_FOLDER, file_name), encoding="utf-8") as f:
        data = json.load(f)
    pdf_name = file_name.removesuffix(".json")
    make_item(number, data, pdf_name)
    print(f"item_{number:03d} ready: {pdf_name}")
shutil.make_archive("saf_package", "zip", SAF_FOLDER)