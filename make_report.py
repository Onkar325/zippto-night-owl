import re
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
st = getSampleStyleSheet()
fmt = lambda s: re.sub(r"`(.+?)`", r"\1", re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s.replace("&","&amp;").replace("<","&lt;")))
def build(src, dst, extra=None):
    flow, rows = [], []
    text = open(src).read() + ("\n---PAGE---\n" + open(extra).read() if extra else "")
    for line in text.splitlines() + [""]:
        if line.startswith("|"):
            if not line.startswith("|---"): rows.append([Paragraph(fmt(c.strip()), st["BodyText"]) for c in line.strip("|").split("|")])
            continue
        if rows:
            flow.append(Table(rows, style=[("GRID",(0,0),(-1,-1),.4,colors.grey),("VALIGN",(0,0),(-1,-1),"TOP")])); rows = []
        if line.startswith("<!--"): continue
        if line == "---PAGE---": flow.append(PageBreak()); continue
        if line.startswith("## "): flow.append(Paragraph(fmt(line[3:]), st["Heading2"]))
        elif line.startswith("# "): flow.append(Paragraph(fmt(line[2:]), st["Heading1"]))
        elif line.startswith("- "): flow.append(Paragraph(fmt(line[2:]), st["BodyText"], bulletText="•"))
        elif line: flow.append(Paragraph(fmt(line), st["BodyText"]))
    SimpleDocTemplate(dst).build(flow)
build("memo.md", "memo.pdf"); build("memo.md", "report.pdf", extra="report.md")
