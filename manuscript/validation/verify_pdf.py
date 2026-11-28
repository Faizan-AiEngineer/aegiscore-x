"""Check the final manuscript dimensions, structure, annotation destinations and embedded fonts."""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from pypdf import PdfReader


def fonts_in(resources):
    resources = resources.get_object()
    for font in resources.get("/Font", {}).get_object().values() if "/Font" in resources else ():
        yield font.get_object()
    for xobject in resources.get("/XObject", {}).get_object().values() if "/XObject" in resources else ():
        form = xobject.get_object()
        if form.get("/Subtype") == "/Form" and "/Resources" in form:
            yield from fonts_in(form["/Resources"])


def embedded(font):
    if "/DescendantFonts" in font:
        return all(embedded(child.get_object()) for child in font["/DescendantFonts"])
    descriptor = font.get("/FontDescriptor")
    if descriptor is None:
        return font.get("/Subtype") == "/Type3"
    return any(key in descriptor.get_object() for key in ("/FontFile", "/FontFile2", "/FontFile3"))


def verify(path):
    reader = PdfReader(path)
    pages = reader.pages
    assert 12 <= len(pages) <= 18
    assert not reader.is_encrypted
    content, outbound, local, font_names = [], [], [], set()
    for number, page in enumerate(pages, 1):
        box = page.mediabox
        assert abs(box.width - 595.28) < 0.1 and abs(box.height - 841.89) < 0.1, number
        txt = page.extract_text()
        footer = page.extract_text(extraction_mode="layout").strip().splitlines()[-1].strip()
        assert len(txt.split()) > 100 and footer == str(number), number
        content.append(txt)
        for font in fonts_in(page["/Resources"]):
            name = str(font.get("/BaseFont", font.get("/Name", font.get("/Subtype"))))
            assert embedded(font), (number, name)
            font_names.add(name)
        for ref in page.get("/Annots", []):
            annot = ref.get_object()
            if annot.get("/Subtype") != "/Link":
                continue
            action = annot.get("/A", {})
            if "/URI" in action:
                outbound.append(str(action["/URI"]))
            elif "/D" in action:
                local.append(str(action["/D"]))
            elif "/Dest" in annot:
                local.append(str(annot["/Dest"]))
    result = "\n".join(content)
    assert re.findall(r"Figure\s+(\d+):", result) == [str(i) for i in range(1, 11)]
    assert re.findall(r"T\s*able\s+(\d+):", result) == [str(i) for i in range(1, 14)]
    assert "Faizan Akhtar" in result and "References" in result
    assert "??" not in result and "\ufffd" not in result
    biblio = re.findall(r"(?m)^\[(\d+)\]\s", content[-1])
    assert biblio == [str(i) for i in range(1, 19)], biblio
    assert len(set(outbound)) == 19 and sum(uri.startswith("https://") for uri in set(outbound)) == 18, outbound
    assert any(uri.startswith("mailto:") for uri in outbound)
    assert len(set(local)) == 18 and set(local) <= set(reader.named_destinations)
    print(f"A4 pages: {len(pages)}; all pages selectable; figure captions: 10; table captions: 13")
    print(f"Embedded font entries: {len(font_names)}; external references: 18; valid citation targets: 18")
    print(f"Citation links: {len(local)}; correspondence link: 1")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    verify(parser.parse_args().pdf)

