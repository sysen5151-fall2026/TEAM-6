"""Figures of the Chapter 14 report, drawn from the model export and the results file (nothing typed).

    python docs/ch14/build/figures14.py
"""
import collections
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import criteria14 as C  # noqa: E402
import data14 as D  # noqa: E402
import modelquery as MQ  # noqa: E402

OUT = os.path.join(D.ROOT, "docs", "ch14", "figures")
NAVY, TEAL, ORANGE, RED, GREY = "#1F3A5F", "#2A9D8F", "#E9A03B", "#C0392B", "#666666"


def chain(model_path):
    ents, rels = MQ.load(model_path)
    traced = collections.defaultdict(list)
    for s, r, t in rels:
        if r == "traced to":
            traced[ents[s]["number"]].append(ents[t])
    out = {}
    for need, _, sr in C.SELECTED_NEEDS:
        down = {"SF": [], "SN": [], "SS": []}
        for e in traced[sr]:
            n = e["number"]
            if n.startswith("3.3"):
                down["SF"].append(n)
            elif n.startswith("3.4"):
                down["SN"].append(n)
            elif n[:2] in ("4.", "5."):
                down["SS"].append(n)
        out[need] = {k: sorted(v, key=lambda x: [int(p) for p in x.split(".")]) for k, v in down.items()}
    return ents, out


def box(ax, x, y, w, h, text, fc, ec=NAVY, size=7.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.01,rounding_size=0.02", fc=fc, ec=ec, lw=1.0))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color="black", fontweight="bold" if bold else "normal", wrap=True)


def fig_trace(model_path):
    import textwrap
    ents, ch = chain(model_path)
    by_num = {}
    for e in ents.values():
        if e["class"] in ("Requirement", "Statement"):
            by_num.setdefault(e["number"], e["name"])
    vr_of = collections.defaultdict(list)
    for v in C.VRS:
        vr_of[v["verifies"]].append(v["number"])
    fig, ax = plt.subplots(figsize=(12.5, 7.2))
    ax.set_xlim(-0.01, 1.01)
    ax.set_ylim(0, 1)
    ax.axis("off")
    xs = [0.0, 0.205, 0.41, 0.615, 0.82]
    w = 0.17
    heads = ["Stakeholder need", "Stakeholder requirement", "System functional (3.3)", "System non-functional (3.4)", "System specification (4.x, 5.x)"]
    for x, h in zip(xs, heads):
        ax.text(x + w / 2, 0.985, h, ha="center", fontsize=8, fontweight="bold", color=NAVY)
    bh = 0.084

    def node(x, ycenter, num, name, verified, kind):
        label = textwrap.fill("%s %s" % (num, name), 26)
        if verified:
            label += "\nverified by " + ", ".join("V %s" % v for v in verified)
        fc = {"need": "#DCE8F5", "sr": "#EAF3FB"}.get(kind, "#D6EFE9" if verified else "#F4F4F4")
        ec = NAVY if kind in ("need", "sr") else (TEAL if verified else "#BBBBBB")
        box(ax, x, ycenter - bh / 2, w, bh, label, fc, ec=ec, size=6.8, bold=bool(verified) or kind == "need")

    tops = {"1.1.2": 0.50, "1.1.3": 0.0}  # lower edge of each need's band
    for need, name, sr in C.SELECTED_NEEDS:
        base = tops[need]
        cols = {"SF": ch[need]["SF"], "SN": ch[need]["SN"], "SS": ch[need]["SS"]}
        height = max(len(v) for v in cols.values())
        y_mid = base + 0.215
        ax.add_patch(plt.Rectangle((-0.02, base + 0.015), 1.04, 0.455, fc="none", ec="#DDDDDD", lw=0.8, ls="--"))
        node(xs[0], y_mid, need, name, [], "need")
        node(xs[1], y_mid, sr, by_num.get(sr, ""), vr_of.get(sr, []), "sr")
        ax.annotate("", xy=(xs[1], y_mid), xytext=(xs[0] + w, y_mid), arrowprops=dict(arrowstyle="->", color=NAVY))
        for key, x in (("SF", xs[2]), ("SN", xs[3]), ("SS", xs[4])):
            nums = cols[key]
            n = len(nums)
            span = 0.092 * max(n, 1)
            for i, num in enumerate(nums):
                yc = y_mid + (n - 1) * 0.052 - i * 0.104 if n > 1 else y_mid
                node(x, yc, num, by_num.get(num, ""), vr_of.get(num, []), key)
                ax.plot([xs[1] + w, x], [y_mid, yc], color="#AAAAAA", lw=0.6, zorder=0)
    ax.text(0.0, -0.025, "Green: verified by a verification requirement of Chapter 14 (V 6.n). Grey: on the trace and verified by the Chapter 13 tests only. Source: the traced-to relationships of model 11.6.", fontsize=8, color=GREY)
    fig.savefig(os.path.join(OUT, "fig_trace.png"), dpi=200, bbox_inches="tight")
    plt.close(fig)


def fig_response(res):
    import numpy as np
    A = res["activities"]
    fig, ax = plt.subplots(figsize=(8.2, 3.4))
    series = [("one user (n=%d)" % len(A["TC.5"]["trials"]), [t["seconds"] for t in A["TC.5"]["trials"]], TEAL),
              ("8 users at once (n=%d)" % len(A["TC.6"]["trials"]), [t["seconds"] for t in A["TC.6"]["trials"]], ORANGE),
              ("16 users at once (n=%d)" % len(A["TC.7"]["trials"]), [t["seconds"] for t in A["TC.7"]["trials"]], RED)]
    for name, v, col in series:
        v = np.sort(v)
        ax.step(v, np.arange(1, len(v) + 1) / len(v), where="post", color=col, label=name, lw=1.8)
    ax.axvline(C.RESPONSE_LIMIT_S, color="black", ls="--", lw=1)
    ax.text(C.RESPONSE_LIMIT_S + 0.03, 0.5, "3 s (requirement 3.4.2.1)", fontsize=8)
    ax.set_xlabel("seconds from plan request to complete page")
    ax.set_ylabel("share of trials at or below")
    ax.grid(alpha=0.3)
    ax.legend(loc="lower right", fontsize=8)
    fig.savefig(os.path.join(OUT, "fig_response.png"), dpi=200, bbox_inches="tight")
    plt.close(fig)


def fig_sim_vs_measured(res):
    import numpy as np
    sys.path.insert(0, os.path.join(D.ROOT, "docs", "ch10", "sim"))
    import engine as E
    A = res["activities"]
    mc = E.run_many(2, C.N_MC, C.MC_SEED)
    sim = [r["times"]["wx"][1] - r["times"]["wx"][0] for r in mc]
    meas = [t["seconds"] for t in A["TC.8"]["trials"]]
    fig, ax = plt.subplots(figsize=(8.2, 3.4))
    bins = np.linspace(0, max(max(sim), max(meas), 1.3), 45)
    ax.hist(sim, bins=bins, density=True, alpha=0.55, color=NAVY, label="simulated weather call (Chapter 10 model, 1000 runs)")
    ax.hist(meas, bins=bins, density=True, alpha=0.65, color=ORANGE, label="measured weather call, operating product (n=%d)" % len(meas))
    ax.axvline(C.REFDATA_LIMIT_S, color="black", ls="--", lw=1)
    ax.text(C.REFDATA_LIMIT_S + 0.02, ax.get_ylim()[1] * 0.85, "1.2 s (5.5.3)", fontsize=8)
    ax.set_xlabel("seconds")
    ax.set_ylabel("density")
    ax.legend(fontsize=7.5)
    fig.savefig(os.path.join(OUT, "fig_sim_vs_measured.png"), dpi=200, bbox_inches="tight")
    plt.close(fig)


def fig_matrix(res):
    vrs = [v["number"] for v in C.VRS]
    acts = [a["id"] for a in C.ACTIVITIES]
    import textwrap
    fig, ax = plt.subplots(figsize=(9.6, 6.0))
    ax.set_xlim(0, len(vrs))
    ax.set_ylim(0, len(acts))
    ax.invert_yaxis()
    for i, a in enumerate(C.ACTIVITIES):
        passed = res["activities"][a["id"]]["passed"]
        for j, v in enumerate(vrs):
            hit = v in a["verifies"]
            ax.add_patch(plt.Rectangle((j, i), 1, 1, fc=("#D6EFE9" if passed else "#F6D5D1") if hit else "white", ec="#CCCCCC"))
            if hit:
                ax.text(j + 0.5, i + 0.5, "✓" if passed else "✗", ha="center", va="center", fontsize=10, color=TEAL if passed else RED)
    ax.set_xticks([j + 0.5 for j in range(len(vrs))])
    ax.set_xticklabels(["V %s" % v for v in vrs], fontsize=8)
    ax.xaxis.tick_top()
    ax.set_yticks([i + 0.5 for i in range(len(acts))])
    ax.set_yticklabels([textwrap.fill("%s %s" % (a["id"], a["name"]), 46) for a in C.ACTIVITIES], fontsize=7)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.savefig(os.path.join(OUT, "fig_matrix.png"), dpi=200, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    res = D.results()
    fig_trace(D.MODEL_116)
    fig_response(res)
    fig_sim_vs_measured(res)
    fig_matrix(res)
    print("figures written to", OUT)
