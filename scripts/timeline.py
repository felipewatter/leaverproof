"""Rebuild the exact timeline from the synthetic example, using the installed CLI library."""
from pathlib import Path

from leaverproof.engine import audit
from leaverproof.model import SECOND, instant, load, policy

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"


def render():
    raw = load(EX / "policy.json")
    p = policy(raw)
    r = audit(raw, load(EX / "incident.json"))
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 480" role="img">',
           '<title>LeaverProof | 10:00–10:30 UTC</title>',
           '<desc>Account closed at 10:02, session at 10:18, token at 10:12. Entitlement granted again at 10:22.</desc>',
           '<rect width="1120" height="480" rx="20" fill="#0a192c"/>']
    white, grey, ok, late = "#eff6ff", "#b5c7dd", "#52dfbd", "#ff9081"

    def label(x, y, text, color=white, size=18, weight=500, anchor="start"):
        out.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                   f'font-family="DejaVu Sans,sans-serif" text-anchor="{anchor}" '
                   f'font-weight="{weight}">{text}</text>')

    def pos(t):
        return 260 + (t - p.cutoff) * 780 // (p.as_of - p.cutoff)

    label(36, 50, "LeaverProof", white, 30, 700)
    label(36, 81, "BLOCK    /    10:00 – 10:30 UTC", late, 16, 700)
    summary = r["summary"]
    for x, key, name, col in [(505,"exposureUs","ACTIVE / ATIVO",white),
                              (780,"overdueUs","OVERDUE / ATRASO",late)]:
        label(x, 49, str(summary[key] // (60*SECOND))+" min", col, 27, 700)
        label(x, 79, name, grey, 15)
    for i in range(7):
        x=260+i*130
        label(x,129,f"10:{i*5:02}",grey,16,500,"middle")
        out.append(f'<path d="M{x} 143 V394" stroke="#364b63" stroke-dasharray="4 4"/>')
    for i, c in enumerate(sorted(r["controls"], key=lambda v: list(p.slas).index((v["system"],v["kind"])))):
        y=170+i*64
        key=c["system"], c["kind"]
        label(36,y+6," / ".join(key),white,17)
        limit=p.cutoff+p.slas[key]
        for span in c["intervals"]:
            a,b=instant(span["start"]),instant(span["end"])
            for start,end,col in [(a,min(b,limit),ok),(max(a,limit),b,late)]:
                if start<end:
                    out.append(f'<rect x="{pos(start)}" y="{y-12}" width="{pos(end)-pos(start)}" height="24" fill="{col}"/>')
            if b==p.as_of and c["openAtReview"]:
                label(pos(a)+12,y+5,"OPEN / ATIVO","#0a192c",15,700)
            else:
                label(pos(limit)+10 if 0 <= pos(limit)-pos(b) < 66 else pos(b)+9,y+6,span["end"][11:16],grey,16)
        out.append(f'<path d="M{pos(limit)} {y-20} v40" stroke="{white}" stroke-width="2"/>')
    for x,c,s in [(36,ok,"Within SLA / No prazo"),(400,late,"Past SLA / Fora do prazo"),(830,white,"SLA / Limite")]:
        out.append(f'<rect x="{x}" y="426" width="{3 if c==white else 18}" height="18" fill="{c}"/>')
        label(x+29,441,s,grey,17)
    out.append("</svg>")
    return ("\n".join(out)+"\n").encode()


if __name__ == "__main__":
    (ROOT / "docs/images/timeline.svg").write_bytes(render())
