"""Bygger google-flode.xml (Google Merchant Center-produktflöde) från produkter.json.

Körs av GitHub Actions varje gång produkter.json ändras. Samma lista som #katalog läser.
"""
import json
import re
import sys
from xml.sax.saxutils import escape

BUTIK = "https://jarroshoppen.se"


def ren(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", text).strip()


def beskrivning(p):
    delar = [p.get("text", "")]
    for avsnitt in p.get("mer") or []:
        if avsnitt.get("rubrik") in ("För vem?", "Egenskaper", "Produktfakta", "Leverans"):
            delar.append(avsnitt["rubrik"] + ": " + avsnitt.get("text", "").replace("\n- ", ". ").replace("\n", ". ").lstrip("- "))
    return re.sub(r"\.(\s*\.)+", ".", ren(" ".join(delar)))[:4900]


def post(p):
    pris = p["pris_ören"] / 100
    bilder = [b for b in (p.get("bilder") or []) if b and b != p.get("bild")][:10]
    rader = [
        ("g:id", p["id"]),
        ("g:title", ren(p["namn"])[:150]),
        ("g:description", beskrivning(p)),
        ("g:link", f"{BUTIK}/?p={p['id']}#katalog"),
        ("g:image_link", p["bild"]),
        *[("g:additional_image_link", b) for b in bilder],
        ("g:availability", "in_stock"),
        ("g:price", f"{pris:.2f} SEK"),
        ("g:condition", "new"),
        ("g:identifier_exists", "no"),
    ]
    if p.get("kategori"):
        rader.append(("g:product_type", p["kategori"]))
    ut = ["  <item>"]
    ut += [f"    <{k}>{escape(str(v))}</{k}>" for k, v in rader]
    ut.append("    <g:shipping><g:country>SE</g:country><g:price>0.00 SEK</g:price></g:shipping>")
    ut.append("  </item>")
    return "\n".join(ut)


def main(in_fil, ut_fil):
    data = json.load(open(in_fil, encoding="utf-8"))
    produkter = [p for p in data.get("produkter", []) if p.get("id") and p.get("pris_ören") and p.get("bild")]
    xml = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:g="http://base.google.com/ns/1.0">',
        "<channel>",
        "  <title>Jarråshoppen</title>",
        f"  <link>{BUTIK}</link>",
        "  <description>Produkter från Jarråshoppen</description>",
        *[post(p) for p in produkter],
        "</channel>",
        "</rss>",
    ]
    with open(ut_fil, "w", encoding="utf-8") as f:
        f.write("\n".join(xml) + "\n")
    print(f"{len(produkter)} produkter skrivna till {ut_fil}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "produkter.json",
         sys.argv[2] if len(sys.argv) > 2 else "google-flode.xml")
