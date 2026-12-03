# -*- coding: utf-8 -*-
"""Shared matplotlib style for every figure in the paper.

The previous review round flagged the figure text as illegible, and the same
objection came back in the current round (MJO comments 26 and 51). Every figure
script imports `apply()` from here so the nine figures share one type scale
instead of drifting apart.

    import paper_style
    paper_style.apply()
"""

import matplotlib.pyplot as plt

# Type scale. These are deliberately large: IEEE two-column reproduction shrinks
# a figure to ~3.5in wide, so anything set below ~16pt here becomes unreadable
# on the printed page.
RC = {
    "font.size":        18,
    "axes.labelsize":   22,
    "axes.titlesize":   22,
    "xtick.labelsize":  17,
    "ytick.labelsize":  17,
    "legend.fontsize":  16,
    "axes.linewidth":    1.4,
    "lines.linewidth":   3.0,
    "lines.markersize": 10,
    "figure.dpi":      100,
    "savefig.dpi":     300,
}

FIGSIZE = (14, 10)
SAVE = dict(dpi=300, bbox_inches="tight", facecolor="white")

LEGEND = dict(frameon=True, fancybox=True, framealpha=0.95,
              facecolor="white", edgecolor="#BDC3C7")


def apply():
    plt.rcParams.update(RC)
