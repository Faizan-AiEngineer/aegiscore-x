"""Render the local manuscript using the bundled ReportLab runtime."""
import argparse
import os
import re
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def markup(source):
    result=[]
    start=0
    pattern=re.compile(r"\[([^\]]+)\]\(([^)]+)\)|\*\*([^*]+)\*\*|`([^`]+)`")
    for match in pattern.finditer(source):
        result.append(escape(source[start:match.start()]))
        if match.group(1):
            label=escape(match.group(1))
            url=match.group(2)
            if url.startswith("https://"):
                result.append(f'<link color="#166475" href={quoteattr(url)}>{label}</link>')
            else:
                result.append(label)
        elif match.group(3):
            result.append("<b>"+escape(match.group(3))+"</b>")
        else:
            result.append('<font name="AcxMono">'+escape(match.group(4))+"</font>")
        start=match.end()
    result.append(escape(source[start:]))
    return "".join(result)


def render(source, target):
    fonts=Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    for name,file in (("AcxBody","times.ttf"),("AcxBold","timesbd.ttf"),
                      ("AcxHead","arialbd.ttf"),("AcxMono","cour.ttf")):
        pdfmetrics.registerFont(TTFont(name, str(fonts / file)))
    pdfmetrics.registerFontFamily("AcxBody", normal="AcxBody", bold="AcxBold")
    styles=getSampleStyleSheet()
    main=ParagraphStyle("Manuscript",parent=styles["Normal"],fontName="AcxBody",fontSize=11.5,leading=15,
                        textColor=colors.HexColor("#172c3b"),spaceAfter=10,alignment=TA_LEFT)
    title=ParagraphStyle("Title",parent=main,fontName="AcxHead",fontSize=25,leading=30,
                         spaceAfter=20,textColor=colors.HexColor("#0a2234"),keepWithNext=True)
    heading=ParagraphStyle("Section",parent=main,fontName="AcxHead",fontSize=13,leading=17,
                           spaceBefore=11,spaceAfter=6,keepWithNext=True)
    story=[]
    for block in source.read_text(encoding="utf-8").strip().split("\n\n"):
        style=main
        if block.startswith("## "):
            style=heading
            block=block[3:]
        elif block.startswith("# "):
            style=title
            block=block[2:]
        paragraph=markup(" ".join(block.splitlines()))
        if paragraph:
            story.append(Paragraph(paragraph,style))
    story.append(Spacer(1,12))
    doc=SimpleDocTemplate(str(target),pagesize=A4,leftMargin=57,rightMargin=57,topMargin=60,bottomMargin=57,
                          title="AegisCore X: Stateful Authorization and Evidence-Aware Security Enforcement",
                          author="AegisCore X research repository")

    def page(canvas, _doc):
        width,height=A4
        canvas.setStrokeColor(colors.HexColor("#adc3c9"))
        canvas.line(57,height-38,width-57,height-38)
        canvas.line(57,39,width-57,39)
        canvas.setFont("AcxHead",8)
        canvas.setFillColor(colors.HexColor("#436173"))
        canvas.drawString(57,height-30,"AEGISCORE X  /  LOCAL RESEARCH MANUSCRIPT")
        canvas.drawString(57,26,"Version 0.3.0  |  Draft for human review")
        canvas.drawRightString(width-57,26,str(canvas.getPageNumber()))

    doc.build(story,onFirstPage=page,onLaterPages=page)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=Path("manuscript/AEGISCORE_X.md"))
    parser.add_argument("--output",type=Path,default=Path("manuscript/AEGISCORE_X.pdf"))
    args=parser.parse_args()
    render(args.source,args.output)


if __name__=="__main__":
    main()

