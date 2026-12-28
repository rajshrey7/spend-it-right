"""Build the companion slides without importing the project or reading its private data.

Requirements: python-pptx, Pillow, pypdf. Windows PowerPoint and pdftoppm are
needed for --export. Example: python scripts/build_presentation.py --export
The submission deck includes a standalone Thank You slide.
Inputs: public final summary, final report and the three studio11 screenshots.
"""
import argparse
import io
import os
import re
import shutil
import subprocess
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_TICK_MARK
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.util import Pt
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "reports/final"
WORK = ROOT / "work"
COUNT = 10
PREVIEW = WORK / "deck_preview"
PPTX = DEST / "Spend_It_Right_Presentation.pptx"
PDF = PPTX.with_suffix(".pdf")
REPORT = DEST / "Spend_It_Right_Final_Report.pdf"
SUMMARY = DEST / "final_results_summary.md"
PAPER = PdfReader(REPORT)
MD = SUMMARY.read_text(encoding="utf8")
EVIDENCE = " ".join((" ".join(page.extract_text() for page in PAPER.pages) + " " + MD).split())
URLS = {a.get_object()["/A"]["/URI"] for page in PAPER.pages for a in page.get("/Annots", [])}
LIVE = next(s for s in URLS if "onrender.com" in s)
REPO = next(s for s in URLS if "github.com" in s and "/blob/" not in s)
RESULTS = next(s for s in URLS if s.endswith("final_results_summary.md"))
FREEZE = "b4a17b966a307f4e419dd80eddab8db2b45d5f0e"
W, H = 960, 540
INK, DEEP, GREEN, BLUE = "102D38", "073C3D", "00765F", "3759A2"
SLATE, RULE, MINT, PAPER_WHITE = "465F69", "CBDADC", "9BE7C8", "FFFFFF"
TINT, RUST, PALE = "E7F4F0", "9D432B", "D3EBE6"
SANS, SERIF = "Segoe UI", "Georgia"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def verify_sources():
    require(len(PAPER.pages) == 6 and FREEZE in MD, "Wrong final report or summary")
    for value in ("0.77608", "0.75353", "0.82065", "0.78449", "80.56%", "79.00%",
                  "0.77960", "0.82596", "-0.03411", "0.11016", "5.60", "5.90",
                  "3.08×", "8.16×", "4.06%", "28.94%", "80/80", "2,015,252",
                  "98.77%", "0.3433", "904,066", "₹1,20,000", "5/5", "$0.002465",
                  "$0.010247", "60.344", "16.715%", "32,108", "1,228", "31,548"):
        require(value in EVIDENCE, "Recheck source for " + value)
    require(len(URLS) == 4, "Review report destinations")


def totals():
    # Retain unrounded view totals for the native comparison chart.
    blocks = re.findall(r"^\| \*\*Total\*\* \| (.*)$", MD, re.M)
    require(len(blocks) == 2, "Unexpected planner table")
    data = [[int(s.strip().replace(",", "")) for s in r.split("|")[:3]] for r in blocks]
    require(data == [[20202926,21966841,2476144],[24957935,26013681,8104079]], "Review planner figures")
    return data[::-1]


def rgb(code):
    return RGBColor.from_string(code)


def flat(obj, color):
    obj.fill.solid()
    obj.fill.fore_color.rgb = rgb(color)


def rect(sl, x, y, w, h, color):
    # A thin rule or a background strip, never an overlay on existing content.
    a = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE,Pt(x),Pt(y),Pt(w),Pt(h))
    flat(a,color)
    a.line.fill.background()
    a.shadow.inherit = False
    return a


def font(run, size, color, bold=False, family=SANS):
    run.font.name = family
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)


def text(sl,x,y,w,h,words,size=16,color=INK,bold=False,family=SANS,align="left",url=None):
    require(min(x,y)>=0 and x+w<=W+.1 and y+h<=H+.1, "Off-slide text: " + words)
    box = sl.shapes.add_textbox(Pt(x),Pt(y),Pt(w),Pt(h))
    box.name = words.splitlines()[0][:65]
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, part in enumerate(words.split("\n")):
        para = tf.add_paragraph() if i else tf.paragraphs[0]
        para.space_before = para.space_after = Pt(0)
        para.line_spacing = Pt(size*1.21)
        para.alignment = {"left":PP_ALIGN.LEFT,"center":PP_ALIGN.CENTER,"right":PP_ALIGN.RIGHT}[align]
        r = para.add_run()
        r.text = part
        font(r,size,color,bold,family)
        if url:
            box.click_action.hyperlink.address = url
            r.font.underline = True
    return box


def picture(sl,im,x,y,w,label):
    stream = io.BytesIO()
    im.save(stream, "PNG")
    stream.seek(0)
    height=w*im.height/im.width
    require(x+w <= W+.1 and y+height <= H+.1, "Screenshot overflow")
    pic = sl.shapes.add_picture(stream, Pt(x), Pt(y), width=Pt(w),height=Pt(height))
    pic.name = label
    pic._element.nvPicPr.cNvPr.set("descr",label)
    return height


def crop(sl,name,area,x,y,w,alt):
    with Image.open(WORK/f"studio11-{name}.png") as src:
        return picture(sl,src.crop(area),x,y,w,alt)


def paper_chart(sl,page,pixels,x,y,w,alt):
    # Reuse the exact approved figure directly, without screenshot resampling.
    im=next(a.image for a in PAPER.pages[page-1].images if a.image.height==pixels)
    return picture(sl,im,x,y,w,alt)


def evidence(sl,notes,source):
    tf=sl.notes_slide.notes_text_frame
    tf.text=notes+"\n\nEvidence: "+source


def page(deck,section,heading,dark=False):
    sl=deck.slides.add_slide(deck.slide_layouts[6])
    bg,fg,accent,muted=(DEEP,PAPER_WHITE,MINT,PALE) if dark else (PAPER_WHITE,INK,GREEN,SLATE)
    flat(sl.background,bg)
    text(sl,42,18,620,21,section.upper(),12,accent,True)
    text(sl,674,18,244,21,"SPEND IT RIGHT",11,muted,True,align="right")
    rect(sl,42,49,876,.9,"37716B" if dark else RULE)
    text(sl,42,61,876,50,heading,29,fg,True,SERIF)
    rect(sl,42,499,876,.8,"37716B" if dark else RULE)
    text(sl,42,505,730,21,"PROVISIONAL    /    YouNiverse 2019     •     Frozen release "+FREEZE[:7],
         10.8,muted)
    text(sl,825,505,93,21,f"{len(deck.slides):02}    /    {COUNT:02}",11,muted,True,align="right")
    return sl


def cover(deck):
    sl=deck.slides.add_slide(deck.slide_layouts[6])
    flat(sl.background,DEEP)
    text(sl,44,28,620,26,"EnCode × Live2.ai    /    UDGAM 27",16,MINT,True)
    text(sl,668,28,248,26,"TEAM NIRVANA",15,MINT,True,align="right")
    rect(sl,44,72,872,1,"37716B")
    text(sl,42,100,879,91,"Spend It Right",65,PAPER_WHITE,True,SERIF)
    text(sl,45,211,868,57,"You have ₹10 lakh to launch a gaming headset.",34,MINT,True)
    text(sl,45,268,865,51,"Whose third post would you buy?",33,PAPER_WHITE)
    text(sl,46,367,873,36,"Shreyansh Raj (Team Leader)   ·   Ashish Kumar   ·   Sourav Poddar",18,PALE)
    rect(sl,44,427,872,1,"37716B")
    text(sl,45,449,238,34,"Open live prototype",17,MINT,True,url=LIVE)
    text(sl,303,449,225,34,"GitHub repository",17,MINT,True,url=REPO)
    text(sl,569,450,347,34,"PROVISIONAL    /    Frozen release b4a17b9",13,PALE,align="right")
    text(sl,45,487,871,26,"Render Singapore is public. No login required. After 15 minutes idle, allow about 25 seconds or longer to start.",13,PALE)
    evidence(sl,"Shreyansh Raj · 00:00–00:25. Ask whether a third slot deserves the same confidence as the first. Open the public Render Singapore prototype before presenting. The free tier can take about 25 seconds or longer to wake after 15 minutes idle.", LIVE+" and "+REPO+" and https://render.com/docs/free")


def problem(deck):
    sl=page(deck,"The ₹10 lakh decision    /    Final replay","Which buying rule earned the most views?")
    text(sl,42,122,874,36,"Five overlapping 28-day windows, with the same spending limits for every method.",18)
    # A single native chart uses unrounded totals, including the harder comparator.
    rows=totals()
    data=CategoryChartData()
    data.categories=["Most-followed","Full system","Agent-free"]
    data.add_series("Realized views (M)",[rows[0][i]/1e6 for i in (2,0,1)],number_format='0.00"M"')
    ch=sl.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED,Pt(29),Pt(180),Pt(585),Pt(211),data).chart
    ch.has_title=ch.has_legend=False
    ch.font.name=SANS
    ch.font.size=Pt(16)
    ch.value_axis.minimum_scale=0
    ch.value_axis.maximum_scale=34
    ch.value_axis.visible=False
    ch.value_axis.has_major_gridlines=False
    ch.category_axis.major_tick_mark=XL_TICK_MARK.NONE
    ch.category_axis.tick_labels.font.color.rgb=rgb(INK)
    ch.category_axis.format.line.fill.background()
    plot=ch.plots[0]
    plot.gap_width=68
    plot.has_data_labels=True
    plot.data_labels.position=XL_LABEL_POSITION.OUTSIDE_END
    plot.data_labels.number_format='0.00"M"'
    plot.data_labels.font.size=Pt(16)
    plot.data_labels.font.bold=True
    plot.data_labels.font.color.rgb=rgb(INK)
    for point,color in zip(ch.series[0].points,("889FAD",GREEN,BLUE)):
        flat(point.format,color)
        point.format.line.fill.background()
    text(sl,644,182,269,62,"3.08×",44,GREEN,True,SERIF)
    text(sl,646,246,269,56,"the most-followed total",18)
    text(sl,646,315,269,62,"4.06% behind the simpler agent-free planner",18,RUST,True)
    rect(sl,42,411,876,1,RULE)
    text(sl,42,422,875,58,"At ₹6 lakh, the full plan earned 8.16× the most-followed total.\nIt trailed the agent-free plan by 8.03% (20.20M vs. 21.97M views).",17,INK,True)
    evidence(sl,"Shreyansh Raj · 00:25–00:55. The simpler planner uses usual views and a baseline range. Both paired gaps against it include zero. These totals count overlapping windows, not unique reach.",RESULTS)


def override(deck):
    sl=page(deck,"Buyer decision    /    10 June 2019    /    ₹6 lakh development replay","Would you cap C1288 at one post?",True)
    text(sl,42,113,876,49,"A title shift put C1288 at the 98.77th percentile for distrust.\nGemini recommended buying one post instead of three.",17.5,PALE)
    crop(sl,"why",(107,348,1317,482),42,181,876,"C1288, agent evidence and recorded Gemini ruling")
    text(sl,41,294,349,79,"₹1,20,000",50,MINT,True)
    text(sl,397,296,518,72,"moved to C0230. C1288 gave up ₹80,000 and C0906 gave up ₹40,000.",20,PAPER_WHITE,True)
    rect(sl,42,385,876,1,"37716B")
    text(sl,42,401,235,67,"If the buyer lifts\nonly this cap",18,PALE,True)
    for x,v,k in [(303,"+9,04,066","expected views"),(604,"+0.3433 pp","spend-weighted distrust")]:
        text(sl,x,398,310,46,v,30,PAPER_WHITE,True,SERIF)
        text(sl,x,448,310,24,k,16,MINT)
    evidence(sl,"Shreyansh Raj · 00:55–01:40. This is an override simulation. Other rulings stay fixed. The index is a percentile, not a fraud probability. Five of five recorded Gemini rulings passed schema and citation checks.","Report pp. 2 and 6. Saved 10 June development receipt and studio11-why.png.")


def workspace(deck):
    sl=page(deck,"Manager Q&A    /    Render Singapore    /    Development replay","“Why did C0275 miss the cut?”")
    text(sl,42,118,874,65,"Forcing one C0275 post into the ₹6 lakh plan displaced a C0906 slot. The revised plan scored 88,481 points lower after accounting for risk.",20,INK)
    crop(sl,"compare",(87,180,1339,350),42,204,876,"Compare input, suggested edits and review control")
    text(sl,42,344,870,24,"NEXT REQUEST    /    START FROM THE ₹10 LAKH PLAN",13,GREEN,True)
    text(sl,42,375,876,52,"“Limit everyone to 2 posts and cut budget to 6 lakh.”",23,DEEP,True)
    text(sl,42,443,876,36,"Preview both changes, solve again, compare allocations and approve or undo.",17,SLATE)
    evidence(sl,"Ashish Kumar · 01:40–02:10. The explanation paraphrases the development receipt, not a verbatim provider answer. Forcing C0275 also added spend on C0315. The points measure the objective, not achieved views. Preview the two changes separately from the saved three-change edit.","Report p. 6 and studio11-compare.png. "+LIVE)


def architecture(deck):
    sl=page(deck,"Method    /    YouNiverse gaming and technology","What could the planner know on the day?")
    text(sl,42,117,876,49,"Plan mode uses earlier activity and visible views. Caption mode can also read the proposed title. The planner never sees future captions.",17.5)
    paper_chart(sl,1,495,42,162,876,"Temporal Guard, three agents, Gemini resolver, exact DP and buyer approval")
    text(sl,42,356,870,49,"The solver deducts 10% of the gap between expected and lower views, then weights each slot by its chance of publication. All 80 plans passed the four limits.",16.7,INK,True)
    text(sl,42,416,876,68,"We assumed a seven-day delay and a 29 September 2019 snapshot. The actual crawl ran 29 October–23 November, so exposure varied. The file prefix covered 16.715% of channels.",16,SLATE)
    evidence(sl,"Ashish Kumar · 02:10–02:45. Training labels through 2 June. Model choice 10 June–7 July. Separate conformal calibration 8–28 July. Final test 5 August–29 September. The diagram shows the product. Final comparisons used the same fixed review rule, offline.","Report pp. 1–2. "+RESULTS)

def agents(deck):
    sl=page(deck,"Final evaluation    /    32,108 posts from 1,228 creators","How reliable were the view ranges?")
    for x,number,label,detail,color in [
        (42,"80.56%","Seen creators","29,546 final posts",GREEN),
        (345,"79.00%","Unseen creators","2,562 final posts",GREEN),
        (642,"5 / 10","Portfolio simulation","Tuning plans only",RUST)]:
        text(sl,x,133,274,71,number,43,color,True,SERIF)
        text(sl,x,208,275,31,label,19,INK,True)
        text(sl,x,243,275,29,detail,16,SLATE)
    rect(sl,42,289,876,1,RULE)
    text(sl,42,303,876,63,"The 80% post ranges were 18.35% narrower than the baseline on average. The 2,000-draw portfolio range remains exploratory.",19,INK,True)
    text(sl,42,383,876,49,"Caption beat the usual-result baseline in both groups. On 200 matched posts, Caption MAE was 0.77960 versus Gemini’s 0.82596. The paired interval included zero.",16.2)
    text(sl,42,449,876,29,"Trend Scout found 5.60 of 10 growing topics. Auditor caught 5.90 of 10 alterations.",16,GREEN,True)
    evidence(sl,"Ashish Kumar · 02:45–03:20. Seen MAE 0.75353 vs 0.77608. Unseen 0.78449 vs 0.82065. Paired gains over the usual result excluded zero. We held out 150 creators and scored 120 with eligible posts. No final portfolio coverage was saved. Trend baselines 0.40 and 1.60. Auditor jump 2.05. Auditor fell short of six.","Report pp. 3 and 5. "+RESULTS)


def planner(deck):
    sl=page(deck,"Final replay    /    ₹10 lakh    /    Five plan dates","One date erased the four-date gain")
    text(sl,42,122,876,39,"The full plan finished 1.06M views behind the agent-free planner. All five dates count.",17.4)
    paper_chart(sl,4,712,38,185,572,"Five overlapping 28-day windows, realized views by plan date and method")
    for y,value,desc,color in [(181,"−2.36M","5 August",RUST),(295,"+1.31M","12 Aug – 2 Sep  (+6.3%)",GREEN)]:
        text(sl,636,y,280,57,value,35,color,True,SERIF)
        text(sl,637,y+60,281,32,desc,17,INK,True)
    text(sl,42,391,876,44,"On 5 August the full plan dropped six slots worth at least 2,015,252 views across C0417, C0906 and C0705.",16.5)
    text(sl,42,448,876,31,"At both budgets, the paired 95% interval for the planner gap included zero.",16,SLATE,True)
    evidence(sl,"Sourav Poddar · 03:20–03:55. Both plans missed one publication. The full plan bought 14 slots versus 22. The other four dates together are a sensitivity check, not a replacement score. The ₹10 lakh gap interval is −9.865M to +8.464M. G167, G194 and G172 were the largest identifiable Caption misses within the matched 200.","Report pp. 4–5. "+RESULTS)


def stress(deck):
    sl=page(deck,"Risk test    /    20% of eligible creators altered","When did the Auditor help the buyer?")
    text(sl,42,120,876,60,"We planted view spikes, posting gaps and title swaps before each plan date. Money spent on altered creators earned zero views.",18)
    for x,b,delta,body,interval,col in [
        (42,"₹10 LAKH","+4.76M","21.20M vs. 16.44M views (+28.94%)","95% CI    −0.023M to +13.205M",GREEN),
        (506,"₹6 LAKH","−1.18M","13.41M vs. 14.59M views","95% CI    −6.289M to +3.077M",RUST)]:
        text(sl,x,203,406,25,b+"     /     WITH VS. WITHOUT AUDITOR",13,col,True)
        text(sl,x,236,406,65,delta,42,col,True,SERIF)
        text(sl,x,311,410,32,body,17,INK,True)
        text(sl,x,349,409,27,interval,16,SLATE)
    rect(sl,42,400,876,1,RULE)
    text(sl,42,416,876,60,"Both intervals include zero. The workspace adds a decision the simpler benchmark skips. Should the buyer accept the cap or override it?",18.5,INK,True)
    evidence(sl,"Sourav Poddar · 03:55–04:25. In the unaltered replay, removing Intel or Auditor increased observed views. Trend only influenced review priority and removal left totals unchanged. The stress comparison isolates the Auditor against its own ablation. It does not establish a general lift.","Report p. 4. "+RESULTS)


def limits(deck):
    sl=page(deck,"Team Nirvana    /    Buyer approval    /    ₹6 lakh development replay","See what changes before you approve.",True)
    crop(sl,"plan",(87,181,1339,342),42,131,876,"Recorded June development plan, six creators, projected views, downside and replay cost")
    text(sl,42,259,872,54,"Challenge a cap. Compare the revised spend. Keep the receipt.",22,MINT,True)
    text(sl,42,322,325,35,"Open the workspace",18,PAPER_WHITE,True,url=LIVE)
    text(sl,385,322,292,35,"Review final results",18,PAPER_WHITE,True,url=RESULTS)
    text(sl,715,322,201,35,"GitHub repository",18,PAPER_WHITE,True,align="right",url=REPO)
    text(sl,42,373,876,51,"Five Gemini rulings cost $0.002465. Replay costs $0. After a timeout, 222 recovery attempts yielded 200 valid replies ($0.010247). Failed-call charges are unknown. Organizer acceptance is unconfirmed.",14.2,PALE)
    text(sl,42,429,876,22,"AI assistance    /    Claude · blueprint and starter code     Codex/Sol · implementation     Astra · review     Gemini · language",13,PALE)
    text(sl,42,457,876,30,"Past posts suggest but do not prove future results.",18,MINT,True,SERIF)
    evidence(sl,"Sourav Poddar · 04:25–05:00. The screenshot shows the 10 June development replay. The first baseline call timed out at 60.344 seconds. Recovery yielded 200 valid responses, 20 timeouts and two HTTP 503s. The buyer approves the plan and can export HTML or JSON.","Report pp. 5 and 6. "+LIVE+" and "+REPO)


def thanks(deck):
    sl=deck.slides.add_slide(deck.slide_layouts[6])
    flat(sl.background,DEEP)
    text(sl,40,181,880,115,"Thank You",80,PAPER_WHITE,True,SERIF,align="center")
    text(sl,40,316,880,39,"Team Nirvana",22,MINT,True,align="center")


def export_pdf():
    """Use PowerPoint's native PDF renderer without showing or closing any user deck."""
    PREVIEW.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,DECK_COUNT=str(COUNT),DECK_INPUT=str(PPTX),DECK_PDF=str(PDF))
    code=r"""
$ErrorActionPreference='Stop'
$app = New-Object -ComObject PowerPoint.Application
$pres = $null
try {
    $pres = $app.Presentations.Open($env:DECK_INPUT,-1,0,0)
    if ($pres.Slides.Count -ne [int]$env:DECK_COUNT) {throw 'Slide count changed'}
    foreach ($slide in $pres.Slides) {
        foreach ($item in $slide.Shapes) {
            if ($item.HasTextFrame -and $item.TextFrame.HasText) {
                $tr=$item.TextFrame.TextRange
                if (($tr.BoundHeight -gt $item.Height+2) -or ($tr.BoundWidth -gt $item.Width+2)) {
                    Write-Output ("Review text fit on {0}: {1}" -f $slide.SlideIndex,$item.Name)
                }
            }
        }
    }
    $pres.SaveAs($env:DECK_PDF,32)
} finally {
    if ($null -ne $pres) { $pres.Close() }
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($app)
}
"""
    if os.name=="nt" and shutil.which("powershell"):
        subprocess.run(["powershell","-NoProfile","-NonInteractive","-Command",code],
                       env=env,check=True,timeout=120)
    else:
        subprocess.run(["soffice","--headless","--convert-to","pdf","--outdir",str(DEST),str(PPTX)],check=True)
    pdf=PdfReader(PDF)
    require(len(pdf.pages)==COUNT, "PDF page count")
    for page in pdf.pages:
        require(abs(float(page.mediabox.width)/float(page.mediabox.height)-16/9)<.001,"PDF page aspect")
    subprocess.run(["pdftoppm","-png","-r","120",str(PDF),str(PREVIEW/"slide")],check=True)
    for i in range(1,COUNT+1):
        with Image.open(PREVIEW/f"slide-{i:0{len(str(COUNT))}d}.png") as im:
            im.thumbnail((960,540), Image.Resampling.LANCZOS)
            im.save(PREVIEW/f"review-{i}.png")


def build():
    verify_sources()
    deck=Presentation()
    deck.slide_width, deck.slide_height = Pt(W),Pt(H)
    deck.core_properties.author="Team Nirvana"
    deck.core_properties.last_modified_by="Team Nirvana"
    deck.core_properties.title="Spend It Right | Campaign Budget Allocation Under Uncertainty"
    deck.core_properties.subject="EnCode × Live2.ai / UDGAM 27"
    for fn in (cover,problem,override,workspace,architecture,agents,planner,stress,limits):
        fn(deck)
    thanks(deck)
    require(len(deck.slides)==COUNT,"Wrong slide count")
    for sl in deck.slides:
        for a in sl.shapes:
            require(a.left >=0 and a.top >=0 and a.left+a.width<=Pt(W)+1 and a.top+a.height<=Pt(H)+1,
                    "Out of bounds: "+a.name)
    deck.save(PPTX)
    print(PPTX.name, len(Presentation(PPTX).slides), "slides",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export",action="store_true",help="Also convert to PDF and render all pages")
    args=parser.parse_args()
    build()
    if args.export:
        export_pdf()
