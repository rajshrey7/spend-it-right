"""Build the companion slides without importing the project or reading its private data.

Requirements: python-pptx, Pillow, pypdf. Windows PowerPoint and pdftoppm are
needed for --export. Example: python scripts/build_presentation.py --export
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
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Pt
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "reports/final"
WORK = ROOT / "work"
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
    text(sl,825,505,93,21,f"{len(deck.slides):02}    /    09",11,muted,True,align="right")
    return sl


def grid(sl,x,y,widths,heights,rows,sizes,align_left=(0,),accent=()):
    """An editable PowerPoint table with compact, left-labelled rows."""
    table=sl.shapes.add_table(len(rows),len(widths),Pt(x),Pt(y),Pt(sum(widths)),Pt(sum(heights))).table
    table.first_row=table.horz_banding=table.vert_banding=False
    for j,w in enumerate(widths):
        table.columns[j].width=Pt(w)
    for i,values in enumerate(rows):
        table.rows[i].height=Pt(heights[i])
        for j,value in enumerate(values):
            cell=table.cell(i,j)
            cell.margin_left=cell.margin_right=Pt(9)
            cell.margin_bottom=cell.margin_top=Pt(1)
            cell.vertical_anchor=MSO_ANCHOR.MIDDLE
            bg=DEEP if not i else TINT if i in accent else "F2F6F7" if i%2==0 else PAPER_WHITE
            flat(cell,bg)
            p=cell.text_frame.paragraphs[0]
            p.alignment=PP_ALIGN.LEFT if j in align_left else PP_ALIGN.RIGHT
            p.space_after=p.space_before=Pt(0)
            p.line_spacing=Pt(sizes[i]*1.13)
            run=p.add_run()
            run.text=value
            font(run,sizes[i],PAPER_WHITE if not i else INK,not i or j==0 or i in accent)
            for side in "LRTB":
                line=OxmlElement("a:ln"+side)
                line.append(OxmlElement("a:noFill"))
                cell._tc.get_or_add_tcPr().append(line)


def cover(deck):
    sl=deck.slides.add_slide(deck.slide_layouts[6])
    flat(sl.background,DEEP)
    text(sl,44,31,660,24,"EnCode × Live2.ai    /    UDGAM 27",16,MINT,True)
    text(sl,684,31,232,24,"FINAL PRESENTATION",12,PALE,True,align="right")
    rect(sl,44,76,872,.9,"387570")
    text(sl,43,113,870,102,"Spend It Right",72,PAPER_WHITE,True,SERIF)
    text(sl,47,222,868,49,"Campaign Budget Allocation Under Uncertainty",27,PALE)
    text(sl,47,292,868,34,"Team Nirvana",21,MINT,True)
    text(sl,47,330,868,34,"Shreyansh Raj (Team Leader)   ·   Ashish Kumar   ·   Sourav Poddar",18,PAPER_WHITE)
    text(sl,47,389,273,36,"Open live prototype",18,MINT,True,url=LIVE)
    text(sl,344,389,271,36,"GitHub repository",18,MINT,True,url=REPO)
    rect(sl,44,460,872,.9,"387570")
    text(sl,45,476,500,25,"Frozen release   /   "+FREEZE[:7],13,PAPER_WHITE,True)
    text(sl,547,476,369,25,"PROVISIONAL    /    YouNiverse 2019",12,PALE,align="right")
    evidence(sl,"The prototype requires judge credentials.",
             LIVE+" and "+REPO+". Final report, pp. 1 and 6.")


def problem(deck):
    sl=page(deck,"The buying decision","Buying by follower count earned fewer views")
    text(sl,42,121,875,42,"A large audience alone cannot tell a buyer who will publish or how a post will perform.",18)
    data=totals()
    chartdata=CategoryChartData()
    chartdata.categories=["₹6 lakh","₹10 lakh"]
    for name,k in [("Most-followed",2),("Full system",0)]:
        chartdata.add_series(name,[r[k]/1e6 for r in data[::-1]],number_format='0.00"M"')
    chart=sl.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED,Pt(34),Pt(202),Pt(560),Pt(191),chartdata).chart
    chart.has_title=chart.has_legend=False
    chart.font.name=SANS
    chart.font.size=Pt(14)
    chart.value_axis.minimum_scale=0
    chart.value_axis.maximum_scale=31
    chart.value_axis.visible=False
    chart.value_axis.has_major_gridlines=False
    chart.category_axis.major_tick_mark=XL_TICK_MARK.NONE
    chart.category_axis.tick_labels.font.color.rgb=rgb(INK)
    chart.category_axis.format.line.fill.background()
    plot=chart.plots[0]
    plot.gap_width=60
    plot.has_data_labels=True
    plot.data_labels.position=XL_LABEL_POSITION.OUTSIDE_END
    plot.data_labels.number_format='0.00"M"'
    plot.data_labels.font.size=Pt(14)
    plot.data_labels.font.color.rgb=rgb(INK)
    for s,clr in zip(chart.series,("889FAD",GREEN)):
        flat(s.format,clr)
        s.format.line.fill.background()
    text(sl,42,174,212,20,"Full system",13,GREEN,True)
    text(sl,177,174,262,20,"Most-followed",13,SLATE,True)
    text(sl,618,174,300,20,"FULL / MOST-FOLLOWED",11.8,SLATE,True)
    for i,row in enumerate(data):
        text(sl,615,208+87*i,155,68,f"{row[0]/row[2]:.2f}×",39,GREEN,True,SERIF)
        text(sl,773,220+87*i,145,45,["at ₹10 lakh","at ₹6 lakh"][i],17,INK,True)
    text(sl,42,396,876,20,"Realized views across five overlapping 28-day windows. These totals do not measure unique reach.",13,SLATE)
    text(sl,42,435,880,45,"Every rupee gets a receipt, a downside range, and a flip point.",21,DEEP,True,SERIF)
    evidence(sl,"A flip point shows what would have to improve for a rejected creator to enter. The range is exploratory. The agent-free optimizer beat both plans, as shown on slide 6.",
             "Final report, pp. 1 and 4. "+RESULTS)


def architecture(deck):
    sl=page(deck,"System architecture","How the planner allocates a budget")
    text(sl,42,122,876,46,"Each agent sees only information available on the decision date. Intel predicts views, Trend Scout ranks topics and the Auditor flags unusual activity.",17)
    paper_chart(sl,1,495,42,177,876,"Temporal Guard → Influencer Intel, Trend Scout and Campaign Auditor → Gemini resolver → exact DP → workspace")
    text(sl,42,393,416,26,"Gemini reviews disagreements",17,GREEN,True)
    text(sl,42,424,406,56,"The live resolver must cite verified facts. An invalid ruling caps the creator at one post.",15)
    text(sl,489,393,427,26,"Dynamic programming selects the plan",17,GREEN,True)
    text(sl,489,424,426,56,"The solver weighs publication odds and downside risk. A buyer reviews the plan before approval.",15)
    evidence(sl,"Intel estimates post outcomes. Trend Scout ranks topic growth. The Auditor tests spikes, gaps and title shifts. The final replay held the review policy fixed. Live Gemini was available in the interactive workspace.",
             "Architecture chart and model controls from the final report, pp. 1–2.")


def timeline(deck):
    sl=page(deck,"Data and cutoff dates","Which posts could inform a prediction?")
    text(sl,42,122,876,41,"YouNiverse gaming and technology channels, 2019",19)
    phases=[("Train","Through 2 Jun","535,809 labels"),("Choose models","10 Jun – 7 Jul","Development only"),
            ("Calibrate","8–28 Jul","10,938 labels"),("Sealed final","5 Aug – 29 Sep","No fitting")]
    for i,(name,dates,sub) in enumerate(phases):
        x=42+220*i
        text(sl,x,185,216,24,name,15,SLATE,True)
        rect(sl,x,217,216,7,[GREEN,"419783","70BCA4",BLUE][i])
        text(sl,x,230,216,35,dates,20,INK,True)
        text(sl,x,267,216,27,sub,14.5,SLATE)
    for x,number,label in [(42,"32,108","eligible final posts"),(331,"1,228","creators with scored posts"),(647,"120","unseen creators scored")]:
        text(sl,x,307,270,60,number,36,GREEN,True,SERIF)
        text(sl,x,370,270,23,label,15,INK,True)
    text(sl,42,414,876,68,"We held out 150 creators and assumed a seven-day lag at a 29 September snapshot. The actual crawl ran 29 October–23 November, so posts had unequal exposure. The file prefix covered 16.715% of channels.",15,SLATE)
    evidence(sl,"The split used seed 42. Between training and selection, labels needed time to become visible. No fitted correction used 29 July–4 August. The 1,228 total comprises 1,108 seen and 120 eligible unseen creators. Plan mode saw no future captions. Later follower counts informed only pricing and most-followed selection.",
             "Final report, p. 2 and the public final summary.")


def agents(deck):
    sl=page(deck,"Final test results","Caption forecasts beat the usual result")
    text(sl,42,116,872,34,"Usual means the median of ten earlier visible posts. Lower mean absolute error (MAE) is better.",15.5,SLATE)
    grid(sl,42,164,[164,154,147,187,224],[32,39,39],[
        ["Creators","Caption MAE","Usual MAE","80% coverage","Width vs. baseline"],
        ["Seen","0.75353","0.77608","80.56%","2.4708 vs. 3.0237"],
        ["Unseen","0.78449","0.82065","79.00%","2.4483 vs. 3.0237"]],[13,16,16])
    text(sl,42,283,876,30,"Across both cohorts, the intervals were 18.35% narrower on a post-weighted basis.",16,GREEN,True)
    text(sl,42,329,372,26,"Caption vs. Gemini on 200 posts",17,INK,True)
    text(sl,42,365,364,27,"0.77960 vs. 0.82596 MAE",19,GREEN,True)
    text(sl,42,402,355,77,"Caption had the lower error, but the paired 95% interval for Gemini minus Caption included zero [−0.03411, 0.11016].",14.6)
    text(sl,432,329,486,26,"Trend Scout and Auditor hits out of ten",16.5,INK,True)
    paper_chart(sl,3,441,432,359,486,"Mean hits and bootstrap confidence intervals for LightGBM, last month, random, Auditor and jump")
    text(sl,432,459,484,25,"Trend Scout 5.60/10     •     Auditor 5.90/10",14,GREEN,True)
    evidence(sl,"The width reduction uses the unrounded, post-weighted mean across 29,546 seen and 2,562 unseen posts. The baseline predicts zero log change. Both paired improvements over zero exclude zero. The prompted Gemini comparison used 100 posts per cohort and is inconclusive. The Auditor missed the six-hit target. Intervals use 1,000 resamples with seed 42, clustered by creator for Intel and Scout, by seed for Auditor.",
             "Final report, pp. 2–3, and "+RESULTS)


def planner(deck):
    sl=page(deck,"Spending planner","The agent-free planner earned more views")
    text(sl,42,119,876,43,"The full system earned 3.08× as many views as most-followed at ₹10 lakh and 8.16× at ₹6 lakh.",17)
    text(sl,42,179,510,30,"₹10 lakh campaign views by plan date",17,INK,True)
    paper_chart(sl,4,712,37,220,536,"Five plan dates, full vs. agent-free vs. most-followed, from the final ₹10 lakh replay")
    text(sl,42,408,526,65,"The 2.36M-view loss on 5 August outweighed a net gain of 1.31M views across 12 August–2 September.",15.5,INK)
    text(sl,605,169,310,57,"−4.06%",34,RUST,True,SERIF)
    text(sl,605,225,313,62,"24.96M vs. 26.01M views at ₹10 lakh. The paired interval includes zero.",15)
    text(sl,605,297,310,46,"+4.76M",30,GREEN,True,SERIF)
    text(sl,605,348,315,83,"With 20% of eligible creators altered, the Auditor raised ₹10 lakh views by 28.94%. The 95% interval included zero.",14.8)
    text(sl,605,444,315,31,"80/80 plans passed all limits.",15,DEEP,True)
    evidence(sl,"The full system trailed the agent-free planner at both budgets. Neither paired gap excluded zero. The stress test yielded 21.20M vs. 16.44M at ₹10 lakh, but the Auditor lost 1.18M views at ₹6 lakh. The four limits cover creator count, large creators, slot count and budget share.",
             "Original per-date chart from the final report, p. 4. "+RESULTS)


def override(deck):
    sl=page(deck,"Interactive example    /    10 June 2019","Why Gemini capped C1288 at one post",dark=True)
    text(sl,42,119,876,52,"A shift in title content put C1288 above 98.77% of the clean reference group for distrust. All five live Gemini rulings passed the schema and citation checks.",16.5,PALE)
    crop(sl,"why",(107,348,1317,482),42,185,876,"Agent evidence, CAP 1 ruling and the three-to-one change in the exact DP allocation")
    text(sl,42,303,876,37,"The cap redirected ₹1,20,000 to C0230.",23,MINT,True)
    text(sl,42,344,876,35,"₹80,000 came from C1288 and ₹40,000 from C0906.",16,PAPER_WHITE)
    text(sl,42,404,260,60,"Ignore this ruling only",17,PALE,True)
    text(sl,320,390,263,54,"+9,04,066",28,PAPER_WHITE,True,SERIF)
    text(sl,320,447,258,24,"expected views",14.8,PALE)
    text(sl,605,390,311,54,"+0.3433 pp",28,PAPER_WHITE,True,SERIF)
    text(sl,605,447,311,24,"spend-weighted distrust",14.8,PALE)
    evidence(sl,"Development replay of the ₹6 lakh gaming headset brief. The ranking is not a fraud probability. The override holds the other decisions fixed, calls no model and measures a simulation, not a realized gain.",
             "Final report, p. 2. Original workspace capture: studio11-why.png.")


def workspace(deck):
    sl=page(deck,"Live prototype    /    Render Singapore","A buyer can question and revise the plan")
    text(sl,42,119,650,32,"Development replay of the ₹6 lakh gaming headset brief",16,SLATE)
    text(sl,710,117,208,35,"Open the workspace",15,GREEN,True,align="right",url=LIVE)
    crop(sl,"plan",(94,354,946,850),42,170,446,"Plan chart showing spend and view uncertainty for the six selected creators")
    crop(sl,"why",(113,687,870,831),509,167,409,"Override preview with counterfactual spend movement")
    text(sl,510,247,408,42,"Ignore one ruling to inspect the change in spend, views and risk.",14.3)
    crop(sl,"compare",(103,198,908,335),509,292,409,"Compare screen with questions, compound edits and scenario changes")
    text(sl,510,365,408,30,"“Why did C0275 miss the cut?”",15.8,DEEP,True)
    text(sl,510,393,408,46,"“Cut the budget to ₹6 lakh and limit everyone to two posts.”",14.7,INK)
    text(sl,42,451,874,32,"Check the changes, undo an edit or approve the plan and export an HTML or JSON receipt.",16,GREEN,True)
    evidence(sl,"Live mode uses LIVE_LLM=1. The screenshots show local replay of the reviewed decisions. Start the compound edit from a ₹10 lakh plan. Inspect each creator’s range, confirm the parsed change, then review the exact solver output before exporting.",
             "Final report, p. 6. Original workspace captures: studio11-plan.png, studio11-why.png and studio11-compare.png. "+LIVE)


def limits(deck):
    sl=page(deck,"Error analysis and running cost","What the results can and cannot tell us")
    text(sl,42,131,405,28,"5 August · ₹10 lakh",18,GREEN,True)
    text(sl,42,169,410,103,"The planner dropped six slots from C0417, C0906 and C0705 worth at least 2,015,252 views. It added one slot each for C0047 and C0053. The saved totals cannot isolate individual losses.",15)
    text(sl,42,288,411,28,"Largest misses in the matched 200",16,INK,True)
    grid(sl,42,326,[65,98,121,125],[26,29,29,29],[
        ["Post","Usual views","Actual views","Abs. log error"],["G167","35,340","1,679,660","4.01917"],
        ["G194","3,661","85","3.51639"],["G172","260.5","5,460","3.32020"]],[12.4,14,14,14])
    text(sl,492,131,426,28,"Gemini usage and recovery",18,GREEN,True)
    text(sl,492,171,426,53,"$0.010247 for 200 valid baseline replies\n$0.002465 for five resolver rulings",15.5,INK,True)
    text(sl,492,234,426,94,"The first request timed out at 60.344 s. Recovery took 222 attempts, including 20 timeouts and two HTTP 503s. Failed-call charges are unknown.",15)
    text(sl,492,335,426,101,"Human review of brief fit is pending. The range covered 5/10 tuning plans. We lack final portfolio coverage and post-level MAE for Plan mode.",15,SLATE)
    text(sl,42,452,876,32,"Past posts suggest but do not prove future results.",20,DEEP,True,SERIF)
    evidence(sl,"The baseline used 31,548 tokens. Recovery retained the frozen instructions and locked post IDs, reviewed titles again and expanded retries to transient errors. It was separate from local scoring. Organizer acceptance is unconfirmed. No ranking of misses outside the 200 matched posts is possible from the saved history. All results depend on the snapshot assumption.",
             "Final report, pp. 5–6. "+RESULTS)


def export_pdf():
    """Use PowerPoint's native PDF renderer without showing or closing any user deck."""
    PREVIEW.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,DECK_INPUT=str(PPTX),DECK_PDF=str(PDF))
    code=r"""
$ErrorActionPreference='Stop'
$app = New-Object -ComObject PowerPoint.Application
$pres = $null
try {
    $pres = $app.Presentations.Open($env:DECK_INPUT,-1,0,0)
    if ($pres.Slides.Count -ne 9) {throw 'Slide count changed'}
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
    require(len(pdf.pages)==9, "PDF page count")
    for page in pdf.pages:
        require(abs(float(page.mediabox.width)/float(page.mediabox.height)-16/9)<.001,"PDF page aspect")
    subprocess.run(["pdftoppm","-png","-r","120",str(PDF),str(PREVIEW/"slide")],check=True)
    for i in range(1,10):
        with Image.open(PREVIEW/f"slide-{i}.png") as im:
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
    for fn in (cover,problem,architecture,timeline,agents,planner,override,workspace,limits):
        fn(deck)
    require(len(deck.slides)==9,"Wrong slide count")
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
