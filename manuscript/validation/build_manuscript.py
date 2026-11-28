"""Refresh the checked-in Markdown tables/bibliography and emit standalone LaTeX source."""
from __future__ import annotations

import csv
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
FINAL = HERE.parent / "final"
STEM = FINAL / "AegisCore_X_Research_Paper"
with (HERE / "reference_sources.tsv").open(encoding="utf-8-sig") as infile:
    REFS = {row["key"]: row for row in csv.DictReader(infile, delimiter="\t")}

CAPTIONS = {
    "01-related": "Selected related work and scope of comparison.",
    "02-threat": "Threat model, controls and remaining trust assumptions.",
    "03-properties": "Security properties and verification boundaries.",
    "04-environment": "Reference environments and experimental settings.",
    "05-scenarios": "Predefined workflow objectives across ten scenario families.",
    "06-agent": "Genuine-model and deterministic workflow endpoints.",
    "08-evidence": "Evidence policy outcomes by runtime and modeled stratum.",
    "07-baselines": "Comparative modeled synthetic baseline outcomes.",
    "10-ablation": "Modeled mechanism ablations and endpoint-specific outcomes.",
    "09-postgres": "PostgreSQL cap under eight concurrent load workers.",
    "12-performance": "Recorded latency percentiles by metric and sample.",
    "11-formal": "Bounded current model and weakened variants. Variant counts stop at the first violation.",
    "13-validity": "Threats to validity and resulting limits on inference.",
}


def write(path, text):
    path.write_text(text, encoding="utf-8", newline="\n")


def escape(value):
    replacements = {
        "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
        "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(character, character) for character in value)


INLINE = re.compile(r"(\$[^$\n]+\$|\*\*[^*\n]+\*\*|\[@[a-z]+(?:; @[a-z]+)*\])")


def inline(line):
    chunks = []
    last = 0
    for match in INLINE.finditer(line):
        chunks.append(escape(line[last:match.start()]))
        value = match.group(0)
        if value.startswith("$"):
            chunks.append(value)
        elif value.startswith("**"):
            chunks.append(r"\textbf{" + escape(value[2:-2]) + "}")
        else:
            keys = re.findall(r"@([a-z]+)", value)
            chunks.append(r"\cite{" + ",".join(keys) + "}")
        last = match.end()
    chunks.append(escape(line[last:]))
    return "".join(chunks)


def read_table(key):
    with (FINAL / "tables" / f"{key}.csv").open(encoding="utf-8", newline="") as infile:
        return list(csv.reader(infile))


def md_table(number, key):
    headers, *rows = read_table(key)
    return "\n".join([
        f"**Table {number}. {CAPTIONS[key]}**", "",
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
        *("| " + " | ".join(row) + " |" for row in rows),
    ])


def tex_table(key):
    headers, *rows = read_table(key)
    layout = "L" * len(headers)
    out = [r"\begin{papertable}",
           r"\captionof{table}{" + escape(CAPTIONS[key]) + "}",
           r"\small\renewcommand{\arraystretch}{1.10}",
           r"\begin{tabularx}{\linewidth}{@{}" + layout + "@{}}", r"\toprule",
           " & ".join(r"\textbf{" + escape(cell) + "}" for cell in headers) + r" \\", r"\midrule"]
    out.extend(" & ".join(escape(cell) for cell in row) + r" \\" for row in rows)
    out.extend((r"\bottomrule", r"\end{tabularx}", r"\end{papertable}"))
    return "\n".join(out)


def bib_author(ref):
    names = ref["authors"].split(";")
    if ref["type"] in {"official manual", "community guidance", "model card", "software release"}:
        return "{" + names[0] + "}"
    return " and ".join(names)


def bibtex(keys):
    types = {"journal": "article", "conference": "inproceedings", "technical report": "techreport"}
    for key in keys:
        ref = REFS[key]
        kind = types.get(ref["type"], "misc")
        venue_field = {"article": "journal", "inproceedings": "booktitle", "techreport": "institution"}.get(kind, "howpublished")
        fields = {
            "author": bib_author(ref), "title": "{" + ref["title"] + "}",
            venue_field: ref["venue"], "year": ref["year"], "url": ref["link"],
        }
        if ref["doi"]:
            fields["doi"] = ref["doi"]
        yield f"@{kind}{{{key},\n" + ",\n".join(f"  {k} = {{{v}}}" for k, v in fields.items()) + "\n}\n"


HEADER = r"""\documentclass[10pt,a4paper]{article}
\usepackage[a4paper,left=23mm,right=23mm,top=20mm,bottom=21mm]{geometry}
\usepackage{amsmath,amssymb,graphicx,booktabs,tabularx,array,caption,xcolor}
\usepackage[colorlinks=true,linkcolor=PaperTeal,citecolor=PaperTeal,urlcolor=PaperTeal]{hyperref}
\definecolor{PaperTeal}{HTML}{155F5B}
\definecolor{PaperInk}{HTML}{152630}
\hypersetup{pdftitle={AegisCore X: Stateful Authorization and Evidence-Aware Security Enforcement for Autonomous Multi-Agent AI Systems},pdfauthor={Faizan Akhtar},pdfsubject={Research preprint on resource-side authorization and evidence witnessing}}
\setlength{\parindent}{0pt}
\setlength{\parskip}{5pt plus 1pt}
\setlength{\emergencystretch}{1.7em}
\linespread{1.05}
\raggedbottom
\newcolumntype{L}{>{\raggedright\arraybackslash}X}
\captionsetup{font=small,labelfont=bf,justification=raggedright,singlelinecheck=false,skip=3pt,hypcap=false}
\newenvironment{papertable}{\par\smallskip\noindent\begin{minipage}{\linewidth}}{\end{minipage}\par\smallskip}
\newcommand{\paperfigure}[2]{\par\smallskip\noindent\begin{minipage}{\linewidth}
\centering\includegraphics[width=\linewidth]{#1}\captionof{figure}{#2}\end{minipage}\par\smallskip}
\begin{document}
\color{PaperInk}
"""

md = STEM.with_suffix(".md").read_text(encoding="utf-8-sig").replace("\r\n", "\n")
md = re.sub(r"<!-- table:([\w-]+) -->\n.*?\n<!-- /table -->", r"[TABLE:\1]", md, flags=re.S)
md = re.sub(r"(<!-- references -->)[\s\S]*", r"\1\n", md)
source, _ = md.split("<!-- references -->", 1)
keys = list(dict.fromkeys(re.findall(r"@([a-z]+)(?=[;\]])", source)))
assert set(keys) == set(REFS), (set(keys) - set(REFS), set(REFS) - set(keys))
tex = [HEADER]
markdown = []
section = subsection = table_num = figure = 0
math_mode = False
for line in md.splitlines():
    if line.startswith("# "):
        tex.extend([r"\vspace*{3mm}", r"{\Large\bfseries\raggedright " + inline(line[2:]) + r"\par}",
                    r"\medskip"])
    elif line == "**Faizan Akhtar**  ":
        tex.append(r"{\large\bfseries Faizan Akhtar}\par")
    elif line.startswith("Independent Researcher"):
        tex.append(r"{\small " + inline(line.strip()) + r"}\\")
    elif line.startswith("Correspondence: "):
        email = line.removeprefix("Correspondence: ")
        tex.append(r"{\small Correspondence \href{mailto:" + email + "}{" + email + r"}}\par\medskip")
    elif line == "## Abstract":
        tex.append(r"\section*{Abstract}")
    elif line == "## References":
        pass
    elif line.startswith("## "):
        section += 1
        subsection = 0
        number, heading = line[3:].split(". ", 1)
        assert int(number) == section
        tex.append(r"\section{" + inline(heading) + "}")
    elif line.startswith("### "):
        subsection += 1
        number, heading = line[4:].split(" ", 1)
        assert number == f"{section}.{subsection}", number
        tex.append(r"\subsection{" + inline(heading) + "}")
    elif line == "<!-- page -->":
        tex.append(r"\clearpage")
    elif line == "<!-- references -->":
        tex.append(r"\begin{thebibliography}{99}")
        for key in keys:
            ref = REFS[key]
            name = escape(", ".join(ref["authors"].split(";")))
            citation = (f"{name}. {escape(ref['title'])}. " + r"\emph{" + escape(ref["venue"])
                        + "}, " + ref["year"] + ".")
            doi = ref["doi"]
            link_label = ("DOI " + escape(doi)) if doi else "Source"
            tex.append(r"\bibitem{" + key + "} " + citation + r" \href{" + ref["link"] + "}{" + link_label + "}.")
        tex.append(r"\end{thebibliography}")
    elif table_marker := re.fullmatch(r"\[TABLE:([\w-]+)\]", line):
        table_num += 1
        key = table_marker.group(1)
        tex.append(tex_table(key))
        markdown.extend([f"<!-- table:{key} -->", md_table(table_num, key), "<!-- /table -->"])
        continue
    elif illustration := re.fullmatch(r"!\[(.*)\]\((figures/fig\d\d)\.(?:pdf|png)\)", line):
        figure += 1
        alt, path = illustration.groups()
        alt = re.sub(r"^Figure \d+\. ", "", alt)
        tex.append(r"\paperfigure{" + path + ".pdf}{" + inline(alt) + "}")
        markdown.append(f"![Figure {figure}. {alt}]({path}.png)")
        markdown.append(f"\n*Figure {figure}. {alt}* [Vector PDF]({path}.pdf)")
        continue
    elif re.match(r"^\*Figure \d+\..*\* \[Vector PDF\]", line):
        continue
    elif line == "$$":
        tex.append(r"\begin{equation}" if not math_mode else r"\end{equation}")
        math_mode = not math_mode
    else:
        tex.append(line if math_mode else inline(line))
    markdown.append(line)
assert (section, table_num, figure) == (15, 13, 10)
tex.append(r"\end{document}")
for index, key in enumerate(keys, 1):
    ref = REFS[key]
    names = ", ".join(ref["authors"].split(";"))
    markdown.append(f"{index}. {names}. {ref['title']}. *{ref['venue']}*, {ref['year']}. [Source]({ref['link']})")
md_final = "\n".join(markdown)
# Prevent build repetitions from changing the generated figure markup.
md_final = re.sub(r"(!\[)Figure \d+\. Figure \d+\. ", r"\1Figure ", md_final)
write(STEM.with_suffix(".md"), md_final + "\n")
write(STEM.with_suffix(".tex"), "\n".join(tex) + "\n")
bibdata = "\n".join(bibtex(keys))
for path in [FINAL / "references.bib", FINAL.parent / "references.bib"]:
    write(path, bibdata)
verification = [
    "# Reference verification", "",
    "Verified against primary records for the cited editions. arXiv editions retain preprint labels. "
    "Official specifications, guidance and software documentation inform design or provenance rather than validate AegisCore X.",
    "", "| Key | Year and status | Authors and title | Relevance and verified record |",
    "| --- | --- | --- | --- |",
]
for key in keys:
    row = REFS[key]
    verification.append(f"| {key} | {row['year']}, {row['type']} | {row['authors'].replace(';', ', ')}. "
                        f"{row['title']} | {row['relevance']} [{row['venue']}]({row['link']}) |")
verification.extend(["", "The cited versions of the Schneider, Greshake and CaMeL records are explicitly scoped to the "
                     "source they point to. The bibliography pairs AgentSpec’s proceedings DOI with the author-hosted copy. "
                     "No external paper is treated as a head-to-head baseline for the local evaluation.", ""])
write(HERE / "REFERENCE_VERIFICATION.md", "\n".join(verification))

