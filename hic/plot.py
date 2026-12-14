"""Charts from results/test.json: quality against context size, and the ablations."""
from __future__ import annotations

import json

from . import pack

INK, SOFT, GRID, SURF = "#191919", "#666666", "#e4e4e4", "#ffffff"
BLUE, ORANGE = "#257de0", "#f47230"
TITLE = {"hac-en": "Hawrami to English", "en-hac": "English to Hawrami"}


def _style(ax):
    ax.set_facecolor(SURF)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#bbbbbb")
    ax.tick_params(colors=SOFT, length=0, labelsize=10)
    ax.set_axisbelow(True)


def context_curve(res: dict, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ds = [d for d in ("hac-en", "en-hac") if d in res["directions"]]
    fig, axes = plt.subplots(1, len(ds), figsize=(5.6 * len(ds), 4.6), facecolor=SURF, squeeze=False)
    for ax, d in zip(axes[0], ds):
        part = res["directions"][d].get("curve") or res["directions"][d]
        s = part["systems"]
        _style(ax)
        ax.grid(axis="y", color=GRID, lw=1)

        def pts(names):
            return [(s[n]["prompt_tokens_mean"], s[n]["chrf"], *s[n]["ci95"], n) for n in names if n in s and s[n].get("prompt_tokens_mean")]

        for names, c, lab in ((["T128", "T512", "T1M", "T2M", "FULL"], BLUE, "Random part of the corpus, then all of it"),
                              (["R32", "R128"], ORANGE, "Passages picked by the retriever")):
            p = pts(names)
            if not p:
                continue
            x, y, lo, hi, nm = zip(*p)
            ax.plot(x, y, color=c, lw=2, marker="o", ms=8, mec=SURF, mew=1.5, label=lab, zorder=3)
            ax.vlines(x, lo, hi, color=c, lw=1.5, alpha=.45, zorder=2)
            for a, b, n in zip(x, y, nm):
                end = n == "FULL"  # beside the point, so the number doesn't sit on the interval line
                ax.annotate(f"{b:.1f}", (a, b), xytext=(-9 if end else 9, 8 if n in ("FULL", "R128") else -15), textcoords="offset points",
                            ha="right" if end else "left", color=INK, fontsize=11, fontweight="bold")
        refs = [(s[n]["chrf"], t) for n, t in (("C0", "no context"), ("Glimmer-v2", "fine-tuned 30B model")) if n in s]
        for y, t in refs:
            ax.axhline(y, color="#8a8a8a", lw=1.2, ls=(0, (4, 3)), zorder=1)
            ax.annotate(f"{t}, {y:.1f}", (1, y), xycoords=("axes fraction", "data"), xytext=(0, 4), textcoords="offset points",
                        ha="right", color=SOFT, fontsize=9.5)
        ax.set_xscale("log")
        ax.set_xlim(90_000, 5_000_000)
        ax.set_xticks([128e3, 512e3, 3.6e6], ["128K", "512K", "3.6M"])
        ax.minorticks_off()
        ax.set_xlabel("Prompt tokens (log scale)", color=SOFT, fontsize=10)
        ax.set_title(f"{TITLE[d]}, {part['n']} sentences", loc="left", color=INK, fontsize=13, fontweight="bold", pad=12)
    axes[0][0].set_ylabel("chrF++", color=SOFT, fontsize=10)
    h, l = axes[0][0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper left", bbox_to_anchor=(0.04, 1.0), ncol=2, frameon=False, fontsize=10, labelcolor=INK)
    fig.tight_layout(rect=(0, 0, 1, .93))
    fig.savefig(path, dpi=170)
    plt.close(fig)


def ablations(res: dict, path) -> bool:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    name = {"FULL-noGRAM": "grammar", "FULL-noLRN": "working notes", "FULL-noLEX": "glossaries", "FULL-noPAR": "PARME pairs",
            "FULL-noBIT": "literary pairs", "FULL-noNEW": "new sentences", "FULL-noNT": "New Testament", "FULL-noNAR": "narratives", "FULL-noMONO": "untranslated prose",
            "FULL-bundled": "both book blocks"}
    ds = [d for d in ("hac-en", "en-hac") if any(n in name for n in res["directions"].get(d, {}).get("systems", {}))]
    if not ds:
        return False
    rows = max(sum(n in name for n in res["directions"][d]["systems"]) for d in ds)
    fig, axes = plt.subplots(1, len(ds), figsize=(5.6 * len(ds), 1.6 + .55 * rows), facecolor=SURF, squeeze=False, sharex=True)
    for ax, d in zip(axes[0], ds):
        s = res["directions"][d]["systems"]
        _style(ax)
        ax.grid(axis="x", color=GRID, lw=1)
        it = sorted(((s[n]["full_minus_this"], name[n], s[n]["n"]) for n in s if n in name), key=lambda x: x[0]["diff"])
        for i, (f, t, n) in enumerate(it):
            ax.barh(i, f["diff"], height=.5, color=BLUE, zorder=2)
            ax.plot(f["ci95"], [i, i], color=INK, lw=1.4, zorder=3)
        ax.axvline(0, color="#8a8a8a", lw=1.2)
        ax.set_yticks(range(len(it)), [f"{t} (n={n})" for _, t, n in it], color=INK, fontsize=10.5)
        ax.set_xlabel("chrF++ lost when removed (95% interval)", color=SOFT, fontsize=10)
        ax.set_title(TITLE[d], loc="left", color=INK, fontsize=13, fontweight="bold", pad=12)
    fig.tight_layout()
    fig.savefig(path, dpi=170)
    plt.close(fig)
    return True


def main():
    res = json.loads((pack.ROOT / "results/test.json").read_text(encoding="utf-8"))
    context_curve(res, pack.ROOT / "results/context_curve.png")
    ablations(res, pack.ROOT / "results/ablations.png")
