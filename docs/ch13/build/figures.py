"""Figures for the Chapter 13 report, drawn from data13 and the measured results. Run: python docs/ch13/build/figures.py"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import data13 as D

OUT = os.path.join(D.ROOT, "docs", "ch13", "figures")
os.makedirs(OUT, exist_ok=True)
NAVY, TEAL, RED, GREY = "#1F3A5F", "#2A7F62", "#B3412F", "#8A94A6"


def sequence():
    fig, ax = plt.subplots(figsize=(11, 6.4))
    ax.set_xlim(0, 11); ax.set_ylim(0, 6.4); ax.axis("off")
    n = len(D.SEQUENCE)
    w, h = 1.12, 1.55
    for i, (sid, name, assets, ins, outs, ifs, stub) in enumerate(D.SEQUENCE):
        x = 0.15 + i * 1.2
        hot = i == 0
        ax.add_patch(FancyBboxPatch((x, 4.1), w, h, boxstyle="round,pad=0.02", fc="#FCEBE7" if hot else "#E8EEF6", ec=RED if hot else NAVY, lw=2 if hot else 1))
        ax.text(x + w / 2, 5.45, sid, ha="center", fontsize=9, weight="bold", color=RED if hot else NAVY)
        ax.text(x + w / 2, 4.88, "\n".join(_wrap(name, 14)), ha="center", va="center", fontsize=6.4)
        ax.text(x + w / 2, 4.22, ifs, ha="center", fontsize=6.4, color=GREY)
        if i:
            ax.annotate("", (x, 4.9), (x - 0.08, 4.9), arrowprops=dict(arrowstyle="->", color=NAVY))
        ax.text(x + w / 2, 3.78, "mechanisms", ha="center", fontsize=6, color=GREY)
        ax.text(x + w / 2, 3.5 - 0.05, "\n".join(assets[:6]), ha="center", va="top", fontsize=6.6, color=TEAL, weight="bold")
        ax.text(x + w / 2, 2.55, "in: " + "\n".join(_wrap(", ".join(ins), 15)), ha="center", va="top", fontsize=5.6)
        ax.text(x + w / 2, 1.55, "out: " + "\n".join(_wrap(", ".join(outs), 15)), ha="center", va="top", fontsize=5.6)
    ax.text(0.15, 0.55, "Risk-ordered thread integration: INT.1 is the highest-risk interface (I-08, C.4 to the local model), exercised first with every other\n"
            "component stubbed; each later step replaces one stub with the real mechanism. Green = mechanism (Asset), under 'performed by'; in/out = Input/Output.", fontsize=7.5, color=NAVY)
    fig.savefig(os.path.join(OUT, "fig_sequence.png"), dpi=200, bbox_inches="tight"); plt.close(fig)


def _wrap(s, n):
    out, cur = [], ""
    for wd in s.replace(", ", ",\u00a0").split():
        if len(cur) + len(wd) + 1 > n and cur:
            out.append(cur); cur = wd
        else:
            cur = (cur + " " + wd).strip()
    out.append(cur)
    return [o.replace("\u00a0", " ") for o in out]


def defects():
    fig, ax = plt.subplots(figsize=(6.2, 3.0))
    cls = D.DEFECT_CLASSES
    fixed = [sum(1 for d in D.DEFECTS if D.defect_class(d) == c and d[8] == "Fixed") for c in cls]
    openn = [sum(1 for d in D.DEFECTS if D.defect_class(d) == c and d[8] != "Fixed") for c in cls]
    ax.barh(cls, fixed, color=TEAL, label="fixed"); ax.barh(cls, openn, left=fixed, color=RED, label="open")
    for i, (a, b) in enumerate(zip(fixed, openn)):
        ax.text(a + b + 0.05, i, str(a + b), va="center", fontsize=9)
    ax.set_xlabel("defects found by integration (n = %d)" % len(D.DEFECTS)); ax.legend(frameon=False, fontsize=8); ax.set_xlim(0, 4)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    fig.savefig(os.path.join(OUT, "fig_defects.png"), dpi=200, bbox_inches="tight"); plt.close(fig)


def burst():
    r = D.results()
    secs = r["burst_16"]["seconds"]
    fig, ax = plt.subplots(figsize=(6.2, 3.0))
    ax.bar(range(1, len(secs) + 1), secs, color=[TEAL if s <= 3 else RED for s in secs])
    ax.axhline(3, color=NAVY, ls="--", lw=1); ax.text(0.6, 3.08, "3 s (requirement 3.4.2.1)", fontsize=8, color=NAVY)
    ax.set_xlabel("16 simultaneous plans, in order of completion"); ax.set_ylabel("seconds")
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    fig.savefig(os.path.join(OUT, "fig_burst16.png"), dpi=200, bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    sequence(); defects(); burst(); print("figures written to", OUT)
