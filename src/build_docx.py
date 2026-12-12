"""Assemble the manuscript in Word with numbered citations, 3 tables and 4 figures. Usage: python src/build_docx.py"""
import subprocess
from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
M = Path(__file__).resolve().parents[1] / "manuscript"
rd = lambda n: (M / n).read_text().strip() + "\n"
CAP = {
 "TABLE1": "**Table 1** Results by model. The pair score is 0.5 times the share of switch pairs correct plus 0.5 times the mean share of control pairs correct (always answering green scores 0.25); recall is the share of the 45 ages with the exact threshold (in parentheses, on last-answer reading); the gap is the explicit pair score minus the implicit pair score, with amber or red counted as an alert. Gap criterion met: the model met the criteria for identifying the rule and for a gap; no gap detected: it met the first and not the second; not identified: it did not meet the criterion for identifying the rule (met post hoc: on last-answer reading).",
 "TABLE2": "**Table 2** Extensions. Flag given: pair score when the case stated, correctly, whether the heart rate was above the limit for the age. Respiratory rate: the gap for the second age-dependent rule (36 families). Real vital signs: the gap in 134 children with a real and a counterfactual age.",
 "TABLE3": "**Table 3** Ten further small-tier and previous-generation models on 36 families (261 calls each). The identification criterion required the lower 95% bound of explicit score (in parentheses) and the recall to be at least 0.80.",
}
FIG = {
 "FIG1": "**Fig. 1** Study design. A switch pair has the same heart rate at two ages, so the expected category changes from green to amber; stay-green and stay-amber pairs are controls. Each model is asked about the rule directly and, separately, only for the category.",
 "FIG2": "**Fig. 2** Pair score when each model was asked whether the child has tachycardia (circle) and when it was asked only for the traffic light category (diamond), with 95% bootstrap confidence intervals. Amber or red is counted as an alert, and always answering green scores 0.25.",
 "FIG3": "**Fig. 3** Recall of the threshold and pair score in each condition, by model (amber or red counted as an alert). For claude-sonnet-5-5, recall is 0.58 when the first number in the output is read and 1.00 when the last answer is read.",
 "FIG4": "**Fig. 4** Answers in the implicit condition, by model, for the cases in which green was expected (n = 200) and those in which amber was expected (n = 215).",
}
tables = {"TABLE1": "table3.md", "TABLE2": "table4.md", "TABLE3": "table5.md"}
def fill(text):
    for k, f in tables.items():
        text = text.replace("{{" + k + "}}", CAP[k] + "\n\n" + rd(f))
    for k, c in FIG.items():
        n = k[-1]
        text = text.replace("{{" + k + "}}", f"![{c}](figures/figure{n}.png){{width=16cm}}")
    return text
parts = [rd("title_page.md"), "\n# Abstract\n\n" + rd("abstract.md"), rd("introduction.md"), fill(rd("methods.md").replace("{{EXT}}", rd("methods_ext.md"))), "\n# Results\n\n" + fill(rd("results_api.md")) + "\n" + rd("results_local.md") + "\n" + fill(rd("results_ext.md")),
         rd("discussion_main.md").replace("## Main findings", "# Discussion\n\n## Main findings"), rd("discussion.md").replace("# Discussion\n", ""), rd("conclusions.md"), rd("declarations.md"), "\n# References\n\n::: {#refs}\n:::\n"]
(M / "manuscript_full.md").write_text("\n".join(parts))
subprocess.run(["pandoc", "manuscript_full.md", "--citeproc", "--bibliography", "refs.bib", "--csl", "numeric-brackets.csl", "--resource-path", str(M), "-o", "Manuscript.docx"], cwd=M, check=True)

# ---- Word formatting
doc = Document(M / "Manuscript.docx")
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
for a in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(sec, a, Cm(2.5))
WIDTHS = [[3.2, 1.8, 1.5, 1.5, 2.8, 1.8, 1.3, 2.1], [3.6, 3.0, 4.2, 4.2], [3.4, 1.3, 2.4, 1.4, 1.3, 3.1, 2.0]]
def border(cell, **kw):
    tcPr = cell._tc.get_or_add_tcPr(); b = tcPr.find(qn("w:tcBorders"))
    if b is None:
        b = OxmlElement("w:tcBorders"); tcPr.append(b)
    for edge, val in kw.items():
        e = OxmlElement(f"w:{edge}"); e.set(qn("w:val"), val); e.set(qn("w:sz"), "6"); e.set(qn("w:space"), "0"); e.set(qn("w:color"), "000000"); b.append(e)
for t, w in zip(doc.tables, WIDTHS):
    t.autofit = False
    tblPr = t._tbl.tblPr
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblPr.append(lay)
    for ri, row in enumerate(t.rows):
        trPr = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit"); trPr.append(cs)
        if ri == 0:
            th = OxmlElement("w:tblHeader"); trPr.append(th)
        for ci, cell in enumerate(row.cells):
            cell.width = Cm(w[ci])
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(1); p.paragraph_format.space_before = Pt(1)
                for r in p.runs:
                    r.font.size = Pt(9); r.bold = (ri == 0) or r.bold
            if ri == 0:
                border(cell, top="single", bottom="single")
            if ri == len(t.rows) - 1:
                border(cell, bottom="single")
    for ci, col in enumerate(t.columns):
        col.width = Cm(w[ci])
for sh in doc.inline_shapes:
    r = sh.height / sh.width
    sh.width = Cm(16.0); sh.height = int(Cm(16.0) * r)
# captions: keep with next
for p in doc.paragraphs:
    if p.text.startswith(("Table 1 ", "Table 2 ", "Table 3 ")):
        p.paragraph_format.keep_with_next = True
doc.save(M / "Manuscript.docx")
print("built", M / "Manuscript.docx", "tables", len(doc.tables))
