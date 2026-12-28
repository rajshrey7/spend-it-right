"""Build the six-page submission from saved evidence, without importing project code.

Windows / Python 3.11. Requires reportlab, pypdf, matplotlib, Pillow, and Poppler's
pdftoppm on PATH. Run from the checkout with the original private combined.json,
the three studio11 screenshots and the approved desktop demo receipt available.
No network, training, scoring, or repository mutations outside report outputs.
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "reports/final"
PREVIEW = ROOT / "work/report_preview"
PREVIEW.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(PREVIEW / "mpl"))
if os.environ.get("PDF_PACKAGES"):
    sys.path.append(os.environ["PDF_PACKAGES"])  # Optional pure-Python ReportLab and pypdf.

from PIL import Image
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


summary = read("reports/final/final_results_summary.md")
readme = read("README.md")
decisions = read("docs/DECISIONS.md")
day12 = read("docs/DAY12.md")
declarations = read("docs/DECLARATIONS.md")
release = json.loads((Path.home()/".spend-it-right-release/journal/combined.json").read_bytes())
intel, gem, scout, audit, spend = (release[k] for k in ("intel", "paired", "trend", "auditor", "spending"))
seen, unseen = (intel[k]["caption"] for k in ("seen", "unseen"))
batch = gem["mae"]["all"]
frozen = release["frozen_commit"]
require(frozen == "b4a17b966a307f4e419dd80eddab8db2b45d5f0e" and frozen in summary, "Freeze mismatch")
require(gem["status"] == "COMPLETE" and gem["responses"] == 200 and not gem["invalid"], "Incomplete batch")
require(gem["model"] == "gemini-3.1-flash-lite" and gem["model"] in readme, "Different model")
require("222" in summary and "60.344" in summary and "80/80" in summary, "Missing release evidence")
for term in ("535,809", "June 2, 2019", "June 10 to July 7", "July 8-28", "28-leaf",
             "10.20 seconds", "6.00 seconds", "1.90 and 1.60", "4.02 and 3.24", "Stage 11A was dropped"):
    require(term in decisions, "Check decision record: " + term)
require("5/5" in readme and "1,20,000" in readme and "day12-freeze" in day12, "Check release notes")
require("0.00246525" in declarations and "1,063–2,047" in declarations, "Check resolver receipt")
demo = json.loads(next((ROOT/"work").glob("studio11-browser-*/desktop/campaign-2019-06-10-*.json")).read_bytes())
case = next(z for z in demo["ledger"] if z["creator_id"] == "C1288")
require(case["action"] == "cap_1" and case["counter_delta"] == {"C0230":-120000,"C0906":40000,"C1288":80000},
        "Incorrect decision record")
override_views = round(case["alternative"]["expected"] - demo["expected"])
exposure_pp = 100*(case["alternative"]["exposure"] - demo["exposure"])
distrust = demo["intelligence"]["C1288"]["distrust"]
require(override_views == 904066 and round(exposure_pp, 4) == .3433, "Scenario mismatch")
require(demo["limits"] == dict(max_posts=3, min_creators=4, max_large=2, share=35), "Limits changed")


# Only the approved development receipt supplies the buyer example.
flip = next(z for z in demo["flips"] if z["creator"] == "C0275")
require(flip["displaced"] == {"C0906":1} and round(flip["loss"]) == 88481, "Review the forced allocation")
require(demo["spent"] == 600000 and float(demo["llm_cost_usd"]) == 0 and len(demo["items"]) == 6, "Review the receipt")
require(len(demo["ledger"]) == 5 and round(sum(float(z["recorded"]["original_usd"]) for z in demo["ledger"]),8) == .00246525,
        "Check original resolver charges")


def markdown_rows(prefix):
    return [[cell.strip() for cell in ln.strip("|").split("|")]
            for ln in summary.splitlines() if ln.startswith("| "+prefix)]


daily = [r for r in markdown_rows("") if len(r)==8 and re.fullmatch(r"\d+ (Aug|Sep)", r[0])]
errors = [r for r in markdown_rows("G") if re.fullmatch("G[0-9]{3}", r[0])]
require(len(daily)==10 and len(errors)==3, "Review summary table format")
arms = ["full","planner","followers","minus_trend","minus_intel","minus_auditor"]
for k, group in (("600000", daily[:5]), ("1000000", daily[5:])):
    for i, name in enumerate(arms, 1):
        require(sum(int(r[i].replace(",", "")) for r in group)==spend[k]["clean"][name]["score"],
                "Daily total disagrees with aggregate")
require("2,015,252" in summary and "1,306,391" in summary, "Inspect saved slot decomposition")
URL = "https://github.com/rajshrey7/spend-it-right"
APP = re.search(r"https://[\w.-]+\.onrender\.com/", readme).group()
PDF = DEST/"Spend_It_Right_Final_Report.pdf"
FONTS = Path(os.environ.get("WINDIR","C:/Windows")) / "Fonts"
for name, file in (("Body","segoeui"), ("Bold","segoeuib"), ("Display","georgia"),
                   ("Title","georgiab"), ("Mono","consola")):
    pdfmetrics.registerFont(TTFont(name, str(FONTS/(file+".ttf"))))

INK, DEEP, GREEN, BLUE = "#102D38", "#073C3D", "#00765F", "#3759A2"
MUTED, EDGE, TINT, MINT = "#465F69", "#CCDCDE", "#F1F6F6", "#E0F4ED"
WHITE, PALE, RUST, SAND = "#FFFFFF", "#9BE7C8", "#9D432B", "#FCF1E9"
W, H = A4
L, R = (W-520)/2, (W+520)/2
MID = W/2


def width(s, size, face):
    return pdfmetrics.stringWidth(str(s),face,size)


def tx(x, y, s, size=10, face="Body", col=INK, align="left", fit=None):
    s = str(s)
    line_width = width(s, size, face)
    if fit is not None:
        require(line_width <= fit + .1, f"Too wide ({line_width:.1f}/{fit:.1f}): {s}")
    x -= {"left":0, "right":line_width, "center":line_width/2}[align]
    require(x >= L-1 and x+line_width <= R+1 and y< H-14, f"Off page: {s}")
    c.setFillColor(colors.HexColor(col))
    c.setFont(face,size)
    c.drawString(x,H-y,s)


def para(x,y,s,w=520,size=10.4,lead=14.25,col=INK,limit=4,face="Body"):
    lines = simpleSplit(s,face,size,w)
    require(len(lines) <= limit, f"{len(lines)} > {limit} lines: {s}")
    for i, ln in enumerate(lines):
        tx(x,y+i*lead,ln,size,face,col,fit=w)
    return y+len(lines)*lead


def box(x,top,w,h,col,r=0):
    c.setFillColor(colors.HexColor(col))
    c.roundRect(x,H-top-h,w,h,r,stroke=0,fill=1)


def line(x,y,x2,y2,col=EDGE,thick=.6):
    c.setLineWidth(thick)
    c.setStrokeColor(colors.HexColor(col))
    c.line(x,H-y,x2,H-y2)


def link(x,y,s,url,size=9.4,face="Bold"):
    tx(x,y,s,size,face,GREEN)
    w=width(s,size,face)
    line(x,y+2,x+w,y+2,GREEN,.45)
    c.linkURL(url,(x,H-y-4,x+w,H-y+size),relative=0,thickness=0)


def section(y,label,meta=""):
    tx(L,y,label,14,"Bold")
    if meta:
        tx(R,y,meta,8.4,"Bold",GREEN,"right",520-width(label,14,"Bold")-10)


def start(n,label,title=None,sub=None):
    c.bookmarkPage(str(n))
    c.addOutlineEntry(title or "Executive summary",str(n))
    for i in range(3):
        line(L+2+i*6,35,L+7+i*6,24,GREEN,3.2)
    tx(L+27,34,"SPEND IT RIGHT",9.5,"Bold")
    tx(R,34,label.upper(),8.7,"Bold",GREEN,"right")
    line(L,46,R,46)
    line(L,797,R,797)
    tx(L,815,"PROVISIONAL",8.1,"Bold",RUST)
    tx(L+72,815,"YouNiverse  /  2019      •      Frozen release  "+frozen[:7],8.3,"Body",MUTED)
    tx(R,815,f"{n:02}   /   06",9,"Mono",INK,"right")
    if title:
        tx(L,84,title,24,"Title",fit=520)
    if sub:
        para(L,107,sub,size=10.5,lead=14.3,col=MUTED,limit=2)


def table(top,headers,rows,spans,row=20,fs=9.3,left=(0,),highlight=(),header=8.4):
    require(sum(spans)==520, "Table width")
    for i,vals in enumerate([headers]+rows):
        require(len(vals)==len(spans), "Columns")
        strong=i in highlight
        y=top+i*row
        fill=DEEP if not i else MINT if strong else WHITE if i%2 else TINT
        box(L,y,520,row,fill)
        x=L
        for j,(s,w) in enumerate(zip(vals,spans)):
            f="Bold" if i==0 or strong or j==0 else "Body"
            size=fs if i else header
            align="left" if j in left else "right"
            col=WHITE if not i else DEEP if strong else INK
            tx(x+7 if j in left else x+w-7,y+row/2+size*.34,s,size,f,col,align,w-13)
            x+=w
    y=top+(len(rows)+1)*row
    line(L,y,R,y)
    return y


def note(top,height,title,text,warning=False):
    bg,fg=(SAND,RUST) if warning else (MINT,GREEN)
    box(L,top,520,height,bg,5)
    box(L,top+6,2.5,height-12,fg)
    tx(L+13,top+18,title,10,"Bold",fg)
    end=para(L+13,top+34,text,494,9.75,13.1,limit=5)
    require(end<=top+height+4, "Note overflow")


def fig(height):
    f=Figure(figsize=(520/72,height/72),dpi=300,facecolor="white")
    FigureCanvasAgg(f)
    return f


def embed(f,top,h):
    raw=io.BytesIO()
    f.savefig(raw,format="png",dpi=300,facecolor="white")
    raw.seek(0)
    c.drawImage(ImageReader(raw),L,H-top-h,520,h)
    f.clear()


def fp(size=9,bold=False):
    return FontProperties(fname=str(FONTS/("segoeuib.ttf" if bold else "segoeui.ttf")),size=size)


def architecture(top):
    h=119
    f=fig(h)
    ax=f.add_axes([0,0,1,1],xlim=(0,520),ylim=(0,h))
    ax.axis("off")
    def block(x,y,w,hh,name,desc="",color=TINT,ink=INK):
        ax.add_patch(FancyBboxPatch((x+.5,y),w-1,hh,boxstyle="round,pad=0,rounding_size=5",
                                   linewidth=0,facecolor=color))
        ax.text(x+w/2,y+hh/2+(6 if desc else 0),name,fontproperties=fp(9,True),
                color=ink,va="center",ha="center")
        if desc:
            ax.text(x+w/2,y+hh/2-7,desc,fontproperties=fp(8.2),color=ink,va="center",ha="center")
    def arrow(x,y,x2,y2):
        ax.add_patch(FancyArrowPatch((x,y),(x2,y2),mutation_scale=7,lw=1,arrowstyle="-|>",
                                     color=GREEN,shrinkA=0,shrinkB=1))
    block(0,34,88,50,"Temporal Guard","Visible history")
    for y,name in [(96,"Influencer Intel"),(59,"Trend Scout"),(22,"Campaign Auditor")]:
        block(106,y-15,98,30,name,color=MINT,ink=DEEP)
        arrow(88,59,106,y)
        arrow(204,y,222,59)
    block(222,34,89,50,"Gemini resolver","Cited ruling",DEEP,WHITE)
    arrow(311,59,328,59)
    block(328,34,85,50,"Exact DP","Allocation")
    arrow(413,59,430,59)
    block(430,34,90,50,"Workspace","Edit & approve",MINT,DEEP)
    embed(f,top,h)


def plot_axes(ax, ticks, xmax, labels=None):
    ax.set_xlim(0,xmax)
    ax.set_xticks(ticks,labels)
    ax.set_yticks([])
    ax.grid(axis="x",color=EDGE,lw=.5)
    ax.set_axisbelow(True)
    ax.tick_params(length=0,pad=2,labelcolor=MUTED)
    for t in ax.get_xticklabels():
        t.set_fontproperties(fp(8))
    for s in ax.spines.values():
        s.set_visible(False)


def chart_intel(top):
    # Benchmarks and fitted methods share a zero origin within each panel.
    h=107
    f=fig(h)
    for x,title,labels,groups,maximum,ticks in [
        (0,"Mean absolute error",["Seen","Unseen","Matched"],
         [(seen["mae"][0],intel["seen"]["zero"]["mae"][0]),
          (unseen["mae"][0],intel["unseen"]["zero"]["mae"][0]),
          (batch["caption"],batch["gemini"])],1,[0,.25,.5,.75,1]),
        (278,"Mean width of 80% interval",["Seen","Unseen"],
         [(seen["width"][0],intel["seen"]["zero"]["width"][0]),
          (unseen["width"][0],intel["unseen"]["zero"]["width"][0])],3.3,[0,1,2,3])]:
        f.text(x/520,.89,title,color=INK,fontproperties=fp(9.5,True))
        ax=f.add_axes([(x+48)/520,.165,186/520,.645])
        plot_axes(ax,ticks,maximum)
        ax.set_ylim(-.5,len(groups)-.5)
        for y,(name,(value,base)) in enumerate(reversed(list(zip(labels,groups)))):
            ax.text(-.04*maximum,y,name,ha="right",va="center",color=INK,fontproperties=fp(8.2),clip_on=False)
            ax.barh([y+.14,y-.14],[value,base],height=.22,color=[GREEN,"#8499AB"])
    embed(f,top,h)


def chart_agents(top):
    h=106
    f=fig(h)
    rows=[("LightGBM",scout["lightgbm"]),("Last month",scout["last_month"]),
          ("Random",scout["random"]),("Auditor",audit["total"]["auditor"]),("Rolling jump",audit["total"]["jump"])]
    ax=f.add_axes([89/520,.155,287/520,.83])
    plot_axes(ax,range(0,11,2),10)
    ax.set_ylim(-.55,4.55)
    for i,(name,a) in enumerate(rows):
        y=4-i
        val=a.get("score",a.get("mean"))
        lo,hi=a.get("ci95",a.get("seed_ci95"))
        best=i in (0,3)
        clr=GREEN if best else MUTED
        ax.text(-3.08,y,name,va="center",fontproperties=fp(8.9,best),color=clr)
        ax.hlines(y,lo,hi,color=clr,lw=1.8)
        ax.vlines([lo,hi],y-.15,y+.15,lw=1,color=clr)
        ax.scatter([val],[y],s=31,facecolors=clr,edgecolors=WHITE,linewidths=.65,zorder=3)
        ax.text(10.4,y,f"{val:.2f}    [{lo:.2f}, {hi:.2f}]",va="center",fontproperties=fp(9,best),color=clr)
    embed(f,top,h)


def chart_spend(top):
    h=171
    f=fig(h)
    ax=f.add_axes([.061,.134,.926,.705])
    ax.set_axisbelow(True)
    ax.grid(axis="y",lw=.5,color=EDGE)
    ax.set_xlim(-.55,4.55)
    ax.axvspan(-.49,.49,facecolor=SAND,zorder=-1)
    ax.set_ylim(0,7)
    ax.set_yticks([0,2,4,6],["0","2M","4M","6M"])
    ax.set_xticks(range(5),[r[0] for r in daily[5:]])
    ax.tick_params(length=0,labelcolor=INK)
    for t in ax.get_xticklabels()+ax.get_yticklabels():
        t.set_fontproperties(fp(9))
    for sp in ax.spines.values():
        sp.set_visible(False)
    for j,(name,color) in enumerate([("Full system",GREEN),("Agent-free",BLUE),("Most-followed","#94A6B4")]):
        vals=[int(row[j+1].replace(",",""))/1e6 for row in daily[5:]]
        ax.bar([k+(j-1)*.217 for k in range(5)],vals,.19,color=color,label=name)
    ax.legend(loc="upper left",bbox_to_anchor=(0,1.23),ncol=3,prop=fp(8.8),frameon=False,
              borderaxespad=0,handlelength=1.3,columnspacing=2.3)
    embed(f,top,h)


def ci(a,n=5):
    return f"{a[0]:.{n}f}  [{a[1]:.{n}f}, {a[2]:.{n}f}]"


def mil(value):
    return f"{value/1e6:.2f}M"


def arm(b,method,stress=False):
    return spend[str(b)]["stress" if stress else "clean"][method]["score"]


def overview():
    start(1,"EnCode × Live2.ai    /    UDGAM 27")
    tx(L,69,"CAMPAIGN PLANNING    /    FINAL REPORT",9.5,"Bold",GREEN)
    tx(L,114,"Spend It Right",41,"Title",DEEP)
    link(R-97,108,"Open live prototype",APP,9.4)
    tx(L,138,"Team Nirvana",10.8,"Bold",GREEN,fit=84)
    tx(L+90,138,"Shreyansh Raj (Team Leader)   ·   Ashish Kumar   ·   Sourav Poddar",10.5,"Body",INK,fit=430)
    para(L,161,"You have ₹10 lakh to launch a gaming headset. Which creators would you pay, and what would make you move their budget?",size=13.1,lead=17.5,limit=2)
    note(201,78,"The simpler planner earned more views. The workspace shows what the buyer gave up.",
         "At ₹10 lakh the full plan earned 3.08× as many views as buying by follower count. It trailed the agent-free planner by 4.06%. At ₹6 lakh the figures were 8.16× and an 8.03% deficit. Both paired gaps against the simpler planner include zero in their 95% intervals.")
    section(312,"Final scorecard","5 AUG – 29 SEP 2019   /   32,108 POSTS")
    rows=[]
    for name,k,z in [("Intel · seen","seen",seen),("Intel · unseen","unseen",unseen)]:
        rows.append([name,f"{z['mae'][0]:.5f} MAE",f"{intel[k]['zero']['mae'][0]:.5f} usual",f"{z['coverage'][0]:.2%} inside 80% range"])
    rows += [
        ["Matched posts",f"{batch['caption']:.5f} MAE",f"{batch['gemini']:.5f} Gemini","200 posts · inconclusive"],
        ["Trend Scout","5.60 / 10 hits","0.40 last month","1.60 random"],
        ["Campaign Auditor","5.90 / 10 found","2.05 rolling jump","Below 6.00 target"],
        ["Planner · ₹6 lakh","20.20M views","21.97M agent-free","2.48M most-followed"],
        ["Planner · ₹10 lakh","24.96M views","26.01M agent-free","8.10M most-followed"],
        ["Campaign limits","80 / 80 passed","10 primary plans","All arms and stress tests"]]
    table(326,["Measure","System","Comparator","Context"],rows,[121,111,126,162],
          row=21.8,fs=9.45,left=(0,1,2,3),highlight=(8,))
    para(L,540,"Lower error is better. Planner totals sum five overlapping windows. They do not measure unique reach.",size=9.15,col=MUTED,limit=1)
    section(580,"From a brief to a decision","INTERACTIVE WORKFLOW")
    architecture(590)
    para(L,730,"In the workspace, a buyer can question an exclusion, compare a one-post cap against an override and approve the spend. The final replay used a fixed review rule across variants. Live Gemini decisions belong to the separate development demonstration.",size=10.4,lead=14.8,limit=3)
    c.showPage()


def design():
    start(2,"01   /   Data and method","What the planner could know",
          "The YouNiverse sample covers gaming and technology channels. A seed-42 split kept 150 creators out of development. Of these, 120 had eligible final posts.")
    section(156,"Time boundaries","2019   /   PUBLICATION DATES")
    blocks=[("TRAIN","Through 2 Jun","535,809 labels"),("MODEL CHOICE","10 Jun – 7 Jul","Development only"),
            ("CALIBRATE","8–28 Jul","10,938 labels"),("FINAL TEST","5 Aug – 29 Sep","32,108 posts")]
    for i,(a,b,d) in enumerate(blocks):
        x=L+131*i
        box(x,170,127,64,DEEP if i==3 else TINT,4)
        tx(x+9,186,a,8.1,"Bold",PALE if i==3 else GREEN)
        tx(x+9,206,b,11,"Bold",WHITE if i==3 else INK)
        tx(x+9,223,d,8.9,"Body",WHITE if i==3 else MUTED)
    creators=sum(intel[k]["creators"] for k in ("seen","unseen"))
    para(L,254,f"Of 1,350 development creators, 1,108 had eligible posts, giving {creators:,} scored creators overall. No correction used 29 July–4 August. We assumed a 29 September snapshot and a seven-day delay for views.",limit=2)
    para(L,295,"YouNiverse collected counts from 29 October to 23 November. Exposure times differed. The file prefix covers 16.715% of channels. Median log ratio shifted from −0.0562 in June to −0.0350 on 1–7 July.",size=10,lead=14,limit=3,col=MUTED)
    section(347,"How the system screens creators and prices risk")
    blocks=[
        ("Influencer Intel","LightGBM estimates the 10th, 50th and 90th percentiles. Caption adds 24 train-only TF-IDF/SVD features and title similarity. Plan uses history only. We calibrated each mode separately."),
        ("Trend Scout","LightGBM ranks 80 fixed topics by predicted growth. A topic needs ten posts in eight weeks. A high rank can trigger review. It never multiplies the view forecast."),
        ("Campaign Auditor","The largest clean-reference percentile across sustained spikes, missing history and title shifts sets distrust. It measures how unusual activity looks, not the probability of fraud."),
        ("Who can enter the plan?","At least three recent posts in 28 days. Among up to 30 prior posts, at least 40% must match the brief and at most 10% may flag unsafe topics. Follower counts inform prices and the popularity benchmark.")]
    for i,(name,body) in enumerate(blocks):
        x=L+(i%2)*271
        y=375+96*(i//2)
        tx(x,y,name,11.3,"Bold",GREEN)
        para(x,y+17,body,249,9.7,12.9,limit=6)
    box(L,565,520,137,DEEP,5)
    tx(L+14,584,"EXACT DYNAMIC PROGRAMMING     /     BOUGHT SLOTS",9,"Bold",PALE)
    tx(L+14,610,"Maximize",13.5,"Bold",WHITE)
    for dx,idx in [(98,"i"),(130,"k = 1")]:
        tx(L+dx,611,"Σ",19,"Bold",WHITE,"center")
        tx(L+dx,622,idx,8.2,"Body",PALE,"center")
    tx(L+130,595,"n(i)",8.2,"Body",PALE,"center")
    tx(L+154,610,"p(i,k) × [ E(i) − 0.10 × ( E(i) − L(i) ) ]",14,"Bold",WHITE)
    para(L+14,639,"Choose n(i) slots per creator i. E is expected views per published post and L is the lower estimate. The score subtracts 10% of the gap between them before weighting each slot.",491,10,13.3,WHITE,2)
    para(L+14,671,"p(i,k) is the fraction of four historical activity windows with at least k posts. A missing post still costs its full price and earns zero views.",491,9.8,13.2,PALE,2)
    section(731,"Four limits apply within the buyer’s budget")
    para(L,753,"Book at least four creators, at most two with a million or more followers, and at most three posts per creator. No creator may receive more than 35% of the budget. Review can further restrict those slots.",size=10.25,lead=14,limit=3)
    c.showPage()


def predictions():
    start(3,"02   /   Prediction results","Post forecasts and agent accuracy",
          "The target is ln((views + 1) / (usual + 1)). Usual is the median of the latest ten visible posts. The baseline predicts zero. Lower mean absolute error (MAE) is better.")
    section(153,"Influencer Intel","MAE AND 95% INTERVALS")
    rows=[]
    for name,key,z in [("Seen","seen",seen),("Unseen","unseen",unseen)]:
        rows.append([name,f"{intel[key]['rows']:,}",ci(z["mae"]),ci(intel[key]["zero"]["mae"]),
                     f"{z['coverage'][0]:.2%}",f"{z['width'][0]:.4f}"])
    table(165,["Cohort","Posts","Caption MAE","Always-zero MAE","Inside 80%","Width"],rows,
          [59,53,135,135,76,62],20.5,8.85,header=8.25)
    tx(L,242,f"Paired MAE gain over zero     Seen  {ci(seen['baseline_minus_mae'])}     Unseen  {ci(unseen['baseline_minus_mae'])}",
       9.25,"Bold",GREEN,fit=520)
    para(L,256,"These are post-level ranges. Both met the 75–85% target and beat the baseline width of 3.0237. With only three earlier posts, unseen MAE rose to 0.9938 (diagnostic). See page 5 for portfolio uncertainty.",size=9.5,lead=12.3,limit=2)
    for x,color,name in [(L,GREEN,"Caption"),(L+73,"#8499AB","Always-zero or baseline range for cohorts · Gemini for matched posts")]:
        box(x,282,10,7,color,1)
        tx(x+15,289,name,8.4,"Body",MUTED)
    chart_intel(298)
    section(426,"Live Gemini comparison","100 SEEN   +   100 UNSEEN")
    table(439,["Sample","Caption MAE","Gemini MAE","Gemini − Caption [paired 95% CI]"],
          [[name,f"{z['caption']:.5f}",f"{z['gemini']:.5f}",
            ci([z['improvement']['gemini']['delta'],*z['improvement']['gemini']['ci95']])]
           for name,z in [(n,gem["mae"][k]) for n,k in (("All 200","all"),("Seen","seen"),("Unseen","unseen"))]],
          [88,99,99,234],18,9.2,highlight=(1,))
    gain=1-batch["caption"]/batch["gemini"]
    para(L,530,f"Caption MAE was {gain:.2%} lower on these posts. The paired interval includes zero, so the sample does not establish superiority. Gemini received the caption, date and ten earlier counts.",size=9.9,lead=13.1,limit=2)
    section(582,"Top-ten results","MEAN HITS OUT OF 10   /   95% INTERVALS")
    chart_agents(595)
    para(L,720,"Scout hit the fastest-growing fifth of topics 5.60 times on average. The Auditor found 0.60/3 spikes, 2.35/3 deletions and 2.95/4 title swaps. It missed the six-hit target by 0.10.",size=9.85,lead=13.5,limit=2)
    line(L,745,R,745)
    para(L,762,"Intervals use 1,000 paired bootstrap resamples with seed 42. Intel, Gemini and Scout resample creators. Auditor intervals resample the 20 locked draws (seeds 1000–1019).",size=9.15,lead=12.4,col=MUTED,limit=2)
    c.showPage()


def spending():
    start(4,"03   /   Allocation results","When the simpler planner won",
          "The full system beat buying by follower count at both budgets. The agent-free planner, using usual views and the baseline range under identical limits, earned more.")
    section(153,"Realized views by plan date","₹10 LAKH    /    MILLIONS OF VIEWS")
    chart_spend(166)
    rest = arm(1000000,"planner")-int(daily[5][2].replace(",",""))
    gap = sum(int(r[1].replace(",",""))-int(r[2].replace(",","")) for r in daily[6:])
    require(gap == 1306391 and round(100*gap/rest,1)==6.3, "Review date sensitivity")
    note(344,61,"The 5 August loss outweighed the next four dates combined",
         f"The full plan lost 2,362,137 views on 5 August. It led by {gap:,} ({gap/rest:+.1%}) across 12 August–2 September, leaving a 1,055,746-view deficit overall. The 28-day windows overlap. All five dates count.",True)
    section(437,"Five-date totals and ablations","M = MILLION VIEWS")
    methods=[("Full system","full"),("Most-followed","followers"),("Agent-free planner","planner"),
             ("Minus Trend","minus_trend"),("Minus Intel","minus_intel"),("Minus Auditor","minus_auditor")]
    rows=[]
    budgets=(1000000,600000)
    for label,k in methods:
        values=[label]
        for b in budgets:
            val=arm(b,k)
            gap=arm(b,"full")-val
            values.extend([mil(val),"Reference" if k=="full" else f"{gap/1e6:+.2f}M"])
        rows.append(values)
    table(450,["Method","₹10 lakh","Full − method","₹6 lakh","Full − method"],rows,
          [148,82,104,82,104],18.4,9.3,highlight=(1,))
    para(L,596,"Trend only prioritized reviews. Removing it left both totals unchanged. Usual views may reduce the winner’s curse of picking optimistic forecasts. Dropping conservative Auditor caps may retain productive creators. Both explanations are hypotheses. The paired 95% intervals for all four gains include zero.",size=9.75,lead=12.9,limit=4)
    section(657,"Stress test · 20% of eligible creators altered")
    rows=[]
    for b in budgets:
        z=spend[str(b)]["stress"]["stress_minus_auditor"]
        lo,hi=z["advantage_ci95"]
        rows.append([f"₹{b//100000} lakh",mil(arm(b,"stress_full",True)),mil(z["score"]),
                     f"{z['advantage']/1e6:+.2f}M",f"[{lo/1e6:.3f}, {hi/1e6:.3f}]"])
    table(667,["Budget","With Auditor","Without Auditor","Gain","95% CI (M)"],rows,
          [76,99,116,81,148],18.5,9.25)
    z=spend["1000000"]["stress"]["stress_minus_auditor"]
    para(L,739,f"We altered earlier views, posting history or titles. Altered creators scored zero. The Auditor gained {z['advantage']/z['score']:.2%} at ₹10 lakh but lost 1.18M views at ₹6 lakh. Both intervals include zero.",size=9.6,lead=12.4,limit=2)
    link(L,781,"Open every date, ablation and paired interval",URL+"/blob/main/reports/final/final_results_summary.md",9.1)
    tx(R,781,"80 / 80 allocations passed all limits",9.2,"Bold",GREEN,"right")
    c.showPage()


def failures():
    start(5,"04   /   Error analysis and cost","Where the forecasts broke down",
          "On 5 August both ₹10 lakh plans spent the full budget and missed one publication. The full system bought 14 slots versus 22 for the agent-free plan. They shared 12 slots.")
    section(153,"Which slots explain the 2,362,137-view loss?")
    para(L,174,"The full plan dropped C0417 slots 1–3, C0906 slots 1–2 and C0705 slot 1. Together these six slots were worth at least 2,015,252 views. It also cut four other slots and bought one each from C0047 and C0053.",limit=3)
    table(220,["Saved allocation change on 5 August","View difference"],[
        ["Agent-free ₹10 lakh to ₹6 lakh without Intel","−1,270,488"],
        ["Then drop the six slots above and restore C0152 slot 1","−2,015,252"],
        ["Add C0047 and C0053 in place of C0144 slot 3","+923,603"],
        ["Net change to the full ₹10 lakh allocation","−2,362,137"]],[383,137],18.6,9.3,highlight=(4,))
    para(L,332,"The intermediate ₹6 lakh plans isolate group differences. C0152 could only add views, hence the lower bound. Stored totals cannot identify each creator’s loss or which slot went unpublished.",size=9.5,lead=13.1,col=MUTED,limit=2)
    section(375,"Largest verifiable Caption misses","MATCHED 200 POSTS ONLY")
    table(386,["Post","Usual views","Actual views","Predicted log ratio","Observed","Abs. error"],
          [[r[0],r[3],r[4],r[5],r[6],r[7]] for r in errors],[57,89,89,115,83,87],17.8,9.15)
    para(L,475,"G167 and G172 surged while G194 collapsed. All three medians suggested modest declines. The remaining 31,908 posts lack saved usual counts, so we cannot rank errors across the full test.",size=9.45,lead=12.8,limit=2)
    section(529,"What one plan costs","RECORDED USD   /   ELAPSED TIME")
    table(540,["Task","Scope","Model cost","Time"],[
        ["₹6 lakh replay","Saved decisions","$0 incremental","0 ms of new API time"],
        ["Resolver for this plan","5 live calls · 5,111 tokens","$0.002465","1,063–2,047 ms per call"],
        ["Render · new plan","First / warm","Unavailable","10.20 s / 6.00 s"],
        ["Render · two trials","Question / edit","Unavailable","1.90, 1.60 s / 4.02, 3.24 s"],
        ["Gemini benchmark","200 replies · 31,548 tokens","$0.010247","1,180 ms median · 6,562 ms p95"]],[113,136,96,175],17.7,9.05,left=(0,1,2,3))
    para(L,661,"The first plan missed the 10 s target. Live plan cost varies with calls and appears on the receipt. The benchmark ran separately. After a 60.344 s timeout, 222 recovery attempts produced 200 replies, 20 timeouts and two HTTP 503s. Failed-call charges are unknown.",size=9.55,lead=12.6,limit=3)
    note(706,79,"Past posts suggest but do not prove future results.",
         "The 2,000-draw portfolio range covered only 5/10 tuning plans. It is exploratory, unlike the calibrated post intervals on page 3. Final portfolio coverage and Plan-mode post MAE are unavailable. Brief fit remains rule-based pending human review of 200 titles.",True)
    c.showPage()


def shot(name,crop,top):
    with Image.open(ROOT/f"work/studio11-{name}.png") as original:
        img=original.crop(crop).convert("RGB")
        height=img.height*520/img.width
        c.drawImage(ImageReader(img),L,H-top-height,520,height)


def workspace():
    start(6,"05   /   Prototype and reproducibility","A buyer’s decision workspace",
          "The public Render Singapore app needs no login. After 15 minutes idle, the free tier may take about 25 seconds or longer to wake. Screenshots show the 10 June development replay.")
    section(153,"01   Review the proposed spend")
    link(R-96,153,"Launch workspace",APP,9.7)
    shot("plan",(87,181,1339,342),164)
    para(L,248,"For a ₹6 lakh headset campaign the planner chose six creators. The 26,67,727-view downside is the simulated 10th percentile. The buyer can inspect each creator before approving.",size=9.9,lead=13.2,limit=2)
    section(293,"02   Challenge the C1288 ruling")
    shot("why",(106,675,1316,833),302)
    tx(L,387,f"C1288   /   {distrust:.2%} distrust   /   title shift   /   three posts to one",10.1,"Bold",GREEN)
    para(L,405,"The cap moved ₹80,000 from C1288 and ₹40,000 from C0906 to C0230 (₹1,20,000). Ignoring this ruling adds 904,066 expected views and 0.3433 percentage points of spend-weighted distrust. Recorded gemini-3.1-flash-lite rulings passed 5/5 schema and citation checks.",size=9.8,lead=13,limit=3)
    section(461,"03   Why did C0275 miss the cut?")
    shot("compare",(87,180,1339,350),470)
    para(L,557,"Forcing one C0275 post displaced one C0906 slot and cost 88,481 risk-adjusted points. From a ₹10 lakh plan, ask to cut the budget to ₹6 lakh and cap everyone at two posts. Check both changes, solve and compare. Undo or approve, then export HTML or JSON.",size=9.85,lead=13.25,limit=3)
    section(618,"Reproduce development results")
    link(R-96,618,"GitHub repository",URL,9.55)
    table(628,["Python 3.11 setup","What the command reproduces"],[
        ["make reproduce-fast","Public saved predictions → Stage 8 tables, bootstrap intervals and plot."],
        ["make reproduce","Private development bundle → offline replay from stored model fits."]], [136,384],18.6,9.05,left=(0,1))
    tx(L,702,"Saved final results   /   Neither command repeats the final test.",9.5,"Bold",INK)
    for x,name in [(L,"final_results_summary.md"),(L+251,"gemini_200_responses.jsonl")]:
        link(x,721,"reports/final/"+name,URL+"/blob/main/reports/final/"+name,8.75,"Mono")
    line(L,733,R,733)
    para(L,750,"Claude assisted with the blueprint and starter script. Codex/Sol supported implementation and Astra reviewed the build. Gemini handled language tasks and the comparison. After the timeout, the team recovered only the locked Gemini sample, reviewed titles again and broadened retry handling. The public file withholds 45 more captions. Organizer acceptance is unconfirmed.",size=9.05,lead=11.55,limit=4,col=MUTED)
    c.showPage()


def build():
    global c
    require(shutil.which("pdftoppm"), "Install Poppler to render the required previews")
    out=io.BytesIO()
    c=Canvas(out,pagesize=A4,pageCompression=1,invariant=1)
    c.setTitle("Spend It Right | Final evaluation | EnCode × Live2.ai")
    c.setAuthor("Team Nirvana")
    c.setSubject("UDGAM 27 / Campaign planning, evaluation and running costs")
    for render in (overview,design,predictions,spending,failures,workspace):
        render()
    c.save()
    doc=PdfReader(io.BytesIO(out.getvalue()))
    require(len(doc.pages)==6, "The report must be exactly six pages")
    for i,page in enumerate(doc.pages,1):
        text=page.extract_text()
        require("PROVISIONAL" in text and f"{i:02}   /   06" in text, "Missing footer")
        require(not re.search(r"(?i)AIza[\w-]{30}|[a-z]:\\|/Users/|/home/|\ufffd",text),"Check rendered text")
    PDF.write_bytes(out.getvalue())
    subprocess.run(["pdftoppm","-png","-r","150",str(PDF),str(PREVIEW/"page")],check=True)
    for i in range(1,7):
        with Image.open(PREVIEW/f"page-{i}.png") as thumb:
            thumb.thumbnail((840,1190),Image.Resampling.LANCZOS)
            thumb.save(PREVIEW/f"check-{i}.png")
    print(f"{len(doc.pages)} pages, {PDF.stat().st_size:,} bytes. {PDF.name}")


if __name__=="__main__":
    build()
