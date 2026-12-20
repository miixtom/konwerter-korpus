"""O5. Sprawdza źródła z puli poza E1. Nie zapisuje PDF ani tekstu stron."""
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree as ET


def pobierz(url):
    return subprocess.run(["curl", "-fsSL", "--proto", "=https", "--max-time", "50",
                           "--retry", "1", url], capture_output=True, check=True).stdout


def prawa(oai):
    url = "https://bibliotekanauki.pl/api/oai/books?verb=GetRecord&identifier=" + oai
    for fmt in ("oai_openaire", "oai_dc"):
        try:
            xml = ET.fromstring(pobierz(url + "&metadataPrefix=" + fmt))
        except (ET.ParseError, subprocess.SubprocessError):
            continue
        if not any(e.text == oai for e in xml.findall(".//{*}identifier")):
            continue
        lic = " ".join((e.text or "") + " " + e.attrib.get("uri", "") for e in xml.iter()
                       if e.tag.split("}")[-1] in ("licenseCondition", "rights"))
        if lic:
            return sorted(set(re.findall(r"creativecommons\.org/licenses/([a-z-]+/\d\.\d)", lic.lower())))
    return []


def kontrola(r, src):
    oai = r["oai"]
    url = "https://bibliotekanauki.pl/books/" + oai.split(":")[-1] + ".pdf"
    if src["url"] != url or src["oai"] != oai or src["sha1"] != r["sha1_puli"]:
        raise ValueError("pula")
    pdf = pobierz(url)
    if hashlib.sha1(pdf).hexdigest() != r["sha1_puli"]:
        raise ValueError("zmiana PDF")
    txt = subprocess.run(["pdftotext", "-layout", "-", "-"], input=pdf, capture_output=True,
                         check=True, timeout=70).stdout.decode(errors="replace")
    pages = txt.rstrip("\f").split("\f")
    if len(pages) != int(r["strony"]):
        raise ValueError("strony")
    front = re.sub(r"\s+", "", "".join(pages[:10]).lower())
    cc = sorted(set(re.findall(r"creativecommons\.org/licenses/([a-z-]+/\d\.\d)", front)))
    # Przesiew przed adnotacją. Numer na brzegu nie jest etykietą wzorcową.
    edge = [[s.strip() for s in p.splitlines() if s.strip()] for p in pages]
    nums = sum(bool(lines and any(re.fullmatch(r"[0-9]{1,4}", s)
                                  for s in (lines[0], lines[-1]))) for lines in edge)
    return dict(sha256=hashlib.sha256(pdf).hexdigest(), pages=len(pages), edge_num=nums,
                oai_cc=prawa(oai), front_cc=cc)


if __name__ == "__main__":
    def rows(name):
        return list(csv.DictReader(Path("dane/k5", name).read_text().splitlines(), delimiter="\t"))
    pula = {x["id"]: x for x in map(json.loads, Path("dane/pula.jsonl").read_text().splitlines())}
    e1 = {x["oai"] for x in rows("bn.tsv")}
    todo = rows("paginy-dev.tsv")
    assert len({r["oai"] for r in todo}) == len(todo) == 7
    assert not e1.intersection(r["oai"] for r in todo)
    ok = True
    for r in todo:
        try:
            print("O5DEV", r["id"], json.dumps(kontrola(r, pula[r["id"]])), flush=True)
        except (ValueError, subprocess.SubprocessError) as e:
            print("O5FAIL", r["id"], type(e).__name__, flush=True)
            ok = False
    raise SystemExit(int(not ok))
