"""Network boundaries. Only fixed endpoints, no redirects, no implicit proxy."""

import json
import os
import re
import subprocess
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(url, timeout, data=None, headers=None):
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    req = urllib.request.Request(url, data, headers or {})
    req.add_header(
        "User-Agent", "MaghrebGenealogy/1.0 (individual historical research)"
    )
    with client.open(req, timeout=timeout) as res:
        raw = res.read(4_000_001)
        if len(raw) > 4_000_000:
            raise ValueError("Response too large")
        return raw


def _search_ia(query, timeout):
    url = "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(
        {
            "q": '"' + query + '" AND mediatype:texts',
            "fl[]": ["identifier", "title"],
            "rows": 5,
            "output": "json",
        },
        doseq=True,
    )
    obj = json.loads(fetch(url, timeout))
    return [
        dict(
            title=x.get("title", "Untitled"),
            url="https://archive.org/details/"
            + urllib.parse.quote(x["identifier"], safe=""),
        )
        for x in obj["response"]["docs"]
    ]


def _search_gallica(query, timeout):
    url = (
        "https://openapi.bnf.fr/recherche/sru/gallica/1.0.0/sru?"
        + urllib.parse.urlencode(
            {
                "version": "1.2",
                "operation": "searchRetrieve",
                "query": 'gallica all "' + query + '"',
                "maximumRecords": 5,
            }
        )
    )
    raw = fetch(url, timeout)
    if b"<!DOCTYPE" in raw.upper():
        raise ValueError("Unexpected XML declaration")
    root = ET.fromstring(raw)
    total = root.findtext(".//{*}numberOfRecords")
    if not total or root.find(".//{*}diagnostic") is not None:
        raise ValueError("SRU error")
    leads = []
    for record in root.findall(".//{*}recordData"):
        ids = [x.text for x in record.findall(".//{*}identifier") if x.text]
        leads.append(
            dict(
                title=record.findtext(".//{*}title") or "Untitled",
                url=next((i for i in ids if "ark:/" in i), " ".join(ids)),
            )
        )
    if int(total) and not leads:
        raise ValueError("No readable SRU records")
    return leads


# Open-source extension point: add new read-only archive adapters here.
PROVIDERS = {
    "ia": _search_ia,
    "gallica": _search_gallica,
}


def archive(provider, query, timeout):
    handler = PROVIDERS.get(provider)
    if handler is None:
        raise ValueError("Unknown archive: " + str(provider))
    return handler(query, timeout)


def doctor():
    import shutil
    import sys

    tools = {}
    for name in ("tesseract", "pdftotext", "pdftoppm", "node"):
        tools[name] = bool(shutil.which(name))
    tessdata = os.getenv("GEN_TESSDATA", "")
    return dict(
        python=sys.version.split()[0],
        python_ok=sys.version_info >= (3, 11),
        tools=tools,
        gen_tessdata_set=bool(tessdata),
        gen_tessdata_exists=bool(tessdata and Path(tessdata).is_dir()),
        providers=sorted(PROVIDERS),
    )


def gramps():
    token = os.environ["GRAMPS_TOKEN"]
    return json.loads(
        fetch(
            "http://127.0.0.1:5555/api/people/?page=1&pagesize=50",
            10,
            headers={"Authorization": "Bearer " + token},
        )
    )


def extract(path, ocr=False, langs="ara+fra+spa", psm=3):
    path = Path(path).resolve()
    if not re.fullmatch("[a-z+_]+", langs):
        raise ValueError("Invalid language list")

    def read(cmd):
        return subprocess.check_output(cmd, timeout=120).decode("utf8")

    if path.suffix.lower() in (".md", ".txt", ".csv"):
        return path.read_text("utf-8-sig"), "text"
    if os.getenv("GEN_TESSDATA") and (ocr or path.suffix.lower() != ".pdf"):
        from PIL import Image
        from tesserocr import PyTessBaseAPI

        with PyTessBaseAPI(path=os.environ["GEN_TESSDATA"], lang=langs, psm=psm) as api:

            def page_text(image):
                for mode in dict.fromkeys((psm, 11)):
                    api.SetPageSegMode(mode)
                    api.SetImage(image.convert("L"))
                    text = api.GetUTF8Text()
                    if text.strip():
                        return text
                return ""

            if path.suffix.lower() == ".pdf":
                import pypdfium2 as pdf

                with pdf.PdfDocument(path) as doc:
                    return "\f".join(
                        page_text(page.render(scale=3).to_pil()) for page in doc
                    ), "OCR " + langs
            with Image.open(path) as image:
                return page_text(image), "OCR " + langs

    def recognize(image):
        for mode in dict.fromkeys((psm, 11)):
            text = read(
                ["tesseract", str(image), "stdout", "-l", langs, "--psm", str(mode)]
            )
            if text.strip():
                return text
        return ""

    if path.suffix.lower() == ".pdf":
        if not ocr:
            return read(
                ["pdftotext", "-enc", "UTF-8", str(path), "-"]
            ), "PDF text layer"
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(
                ["pdftoppm", "-r", "250", "-png", str(path), str(Path(tmp) / "page")],
                timeout=180,
                check=True,
            )
            pages = sorted(
                Path(tmp).glob("page-*.png"), key=lambda p: int(p.stem.split("-")[1])
            )
            return "\f".join(map(recognize, pages)), "OCR " + langs
    return recognize(path), "OCR " + langs
