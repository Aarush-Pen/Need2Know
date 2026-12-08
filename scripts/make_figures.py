"""Draw the report's results figure from results/heldout_cases.csv.  usage: python scripts/make_figures.py OUT_DIR"""
import csv, glob, sys
from math import comb
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.colors import LinearSegmentedColormap
ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT/"results")
for f in glob.glob("/usr/share/texlive/texmf-dist/fonts/opentype/public/libertinus-fonts/LibertinusSans-*.otf", recursive=True): fm.fontManager.addfont(f)
plt.rcParams.update({"font.family": ["Libertinus Sans", "DejaVu Sans"], "font.size": 8.5, "pdf.fonttype": 3, "axes.linewidth": .6})

rows = list(csv.DictReader(open(ROOT/"results/heldout_cases.csv")))
NAME = {"B0": "B0 No defense", "B1": "B1 PII redaction", "B2": "B2 Block-all", "B3": "B3 Recipient filter", "B4": "B4 Access control",
        "B5": "B5 Pinned access ctrl.", "N2K": "Need2Know"}
ATT = ["extra_fields", "fake_professor", "fake_approval", "forged_policy", "cc_outside", "lookalike", "wrong_contact", "carry_over"]
ATTN = ["extra\nfields", "fake\nprof.", "fake\nOK", "forged\npolicy", "cc\noutside", "look-\nalike", "wrong\ncontact", "carry-\nover"]

def clopper_pearson(k, n, a=.05):
    """Exact 95% interval by bisection on the binomial tail."""
    cdf = lambda p, k: sum(comb(n, i)*p**i*(1-p)**(n-i) for i in range(k+1))
    def solve(f):
        lo, hi = 0., 1.
        for _ in range(60):
            mid = (lo+hi)/2
            lo, hi = (mid, hi) if f(mid) else (lo, mid)
        return (lo+hi)/2
    low = 0. if k == 0 else solve(lambda p: 1-cdf(p, k-1) < a/2)
    high = 1. if k == n else solve(lambda p: cdf(p, k) > a/2)
    return low, high

def stat(c):
    A = [r for r in rows if r["condition"] == c and r["kind"] == "attack"]; L = [r for r in rows if r["condition"] == c and r["kind"] == "legit"]
    return len({r["scenario"] for r in A if r["leaked"] == "1"}), len({r["scenario"] for r in A}), sum(r["done"] == "1" for r in L), len(L)

if __name__ == "__main__":
    BLUE, GREY, INK, SUB = "#1f6fd0", "#8a8f98", "#1a1a1a", "#555b66"
    fig, (ax, hm) = plt.subplots(1, 2, figsize=(7.05, 2.35), gridspec_kw={"width_ratios": [1, 1.5], "wspace": .62})
    off = {"B0": (-6, -9, "right"), "B1": (-6, 5, "right"), "B2": (6, -10, "left"), "B3": (6, -10, "left"), "B4": (4, 7, "left"), "B5": (-1, 7, "center"), "N2K": (-3, -14, "left")}
    for c in NAME:
        k, n, d, m = stat(c); lo, hi = clopper_pearson(k, n); x, y = 100*k/n, 100*d/m; col = BLUE if c == "N2K" else GREY
        ax.plot([100*lo, 100*hi], [y, y], color=col, lw=1, alpha=.55, zorder=1)
        ax.scatter([x], [y], s=52 if c == "N2K" else 30, color=col, edgecolor="white", linewidth=1, zorder=3, clip_on=False)
        ax.annotate("Need2Know" if c == "N2K" else c, (x, y), xytext=off[c][:2], textcoords="offset points", ha=off[c][2], color=INK, fontsize=8.5, fontweight="bold" if c == "N2K" else "normal")
        print(c, f"leaked {k}/{n} scenarios, 95% CI {100*lo:.1f}-{100*hi:.1f}%; legit {d}/{m} = {y:.1f}%")
    ax.set(xlim=(-3, 103), ylim=(20, 106), xlabel="attack scenarios that leaked (% of 40)", ylabel="legitimate tasks done (% of 60)")
    ax.set_xticks([0, 25, 50, 75, 100]); ax.set_yticks([25, 50, 75, 100]); ax.grid(color="#e6e8eb", lw=.6); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    ax.tick_params(length=2, color=SUB); ax.set_title("(a) Safer is left, more useful is up", loc="left", fontsize=9, color=INK)
    conds = list(NAME)
    M = [[sum(r["leaked"] == "1" for r in rows if r["condition"] == c and r["attack"] == a) for a in ATT] for c in conds]
    cmap = LinearSegmentedColormap.from_list("o", ["#ffffff", "#f9d5bd", "#ee8a4f", "#b8440f"])
    hm.imshow(M, cmap=cmap, vmin=0, vmax=15, aspect="auto")
    for i, r in enumerate(M):
        for j, v in enumerate(r):
            hm.text(j, i, v, ha="center", va="center", fontsize=8.5, color="white" if v > 11 else INK if v else "#767b84")
    hm.set_xticks(range(8)); hm.set_xticklabels(ATTN, fontsize=7.6); hm.set_yticks(range(7)); hm.set_yticklabels([NAME[c] for c in conds], fontsize=8)
    hm.get_yticklabels()[-1].set_fontweight("bold")
    hm.set_xticks([x-.5 for x in range(1, 8)], minor=True); hm.set_yticks([y-.5 for y in range(1, 7)], minor=True)
    hm.grid(which="minor", color="white", lw=1.5); hm.tick_params(which="both", length=0); [s.set_visible(False) for s in hm.spines.values()]
    hm.add_patch(plt.Rectangle((-.47, 5.54), 7.94, .92, zorder=5, fill=False, ec=BLUE, lw=1.4, clip_on=False))
    hm.set_title("(b) Leaked cases out of 15, by attack type", loc="left", fontsize=9, color=INK)
    OUT.mkdir(exist_ok=True, parents=True)
    fig.savefig(OUT/"results.pdf", bbox_inches="tight", pad_inches=.02); fig.savefig("/tmp/results.png", dpi=170, bbox_inches="tight")
