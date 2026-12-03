import os
import re

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

import paper_style


# Function to calculate the averages for each unique Te_xxxx pattern
def calculate_averages(df):
    averages = {}
    for prefix in set(
            file.split('_')[0] + '_' + file.split('_')[1]
            for file in df['CSV_File']):
        subset = df[df['CSV_File'].str.startswith(prefix)]
        averages[prefix] = subset['Optimal_Gain'].mean()

    result_df = pd.DataFrame(
        list(averages.items()),
        columns=['Prefix', 'Average_Optimal_Gain']
    )

    # Sort on the numeric part of the prefix
    result_df['Sort_Value'] = result_df['Prefix'].str.extract(
        r'(\d+)'
    ).astype(int)

    result_df = result_df.sort_values(by='Sort_Value')
    result_df = result_df.drop('Sort_Value', axis=1)

    return result_df


def fue_counts(prefixes):
    """'Te_3648' -> 48. The leading 36 is the fixed MUE count."""
    return [int(re.sub(r'^Te_36', '', p)) for p in prefixes]


# ---------------------------------------------------------------------------
# Paper figure selector
# ---------------------------------------------------------------------------

OUTPUT_DIR = 'figures_new'

FIGURES = [4, 5, 6, 7, 8, 9]

FIGURE_CONFIG = {
    4: dict(
        alpha=(0.00, 0.55),
        metric_dir='',
        ylabel='Average Utility',
        out='figure4_utility_alpha0.0-0.5.png'
    ),

    5: dict(
        alpha=(0.60, 1.05),
        metric_dir='',
        ylabel='Average Utility',
        out='figure5_utility_alpha0.6-1.0.png'
    ),

    6: dict(
        alpha=(0.00, 0.55),
        metric_dir='Benefit',
        ylabel='Sum of Normalized Bid Utility',
        out='figure6_bidbenefit_alpha0.0-0.5.png'
    ),

    7: dict(
        alpha=(0.50, 1.05),
        metric_dir='Benefit',
        ylabel='Sum of Normalized Bid Utility',
        out='figure7_bidbenefit_alpha0.5-1.0.png'
    ),

    8: dict(
        alpha=(0.00, 0.55),
        metric_dir='Gain',
        ylabel='Sum of Normalized Channel Gain Utility',
        out='figure8_channelgain_alpha0.0-0.5.png',
        legend_loc='lower left'
    ),

    9: dict(
        alpha=(0.50, 1.05),
        metric_dir='Gain',
        ylabel='Sum of Normalized Channel Gain Utility',
        out='figure9_channelgain_alpha0.5-1.0.png',
        legend_loc='lower left'
    ),
}

MARKER_HUNGARIAN = 'o'
MARKER_WINNER = 's'

LEGEND_FONTSIZE = 14
AXIS_LABEL_FONTSIZE = 18


def render(fig_num):
    cfg = FIGURE_CONFIG[fig_num]

    alpha_init = np.arange(
        cfg['alpha'][0],
        cfg['alpha'][1],
        0.10
    )

    alpha_values = [f"{x:.2f}" for x in alpha_init]
    beta_values = [f"{(1 - x):.2f}" for x in alpha_init]

    hungarian_dir = f"HungarianCSV{cfg['metric_dir']}"
    winner_dir = f"WinnerSelectionCSV{cfg['metric_dir']}"

    colors = plt.cm.Dark2(
        np.linspace(0, 1, len(alpha_values))
    )

    fig, ax = plt.subplots(figsize=paper_style.FIGSIZE)

    xticks = None

    for i, (alpha, beta) in enumerate(
            zip(alpha_values, beta_values)):

        for path, marker, ls, label in (
            (
                f'./{hungarian_dir}/Hungarian_alpha{alpha}_beta{beta}OptimalGains.csv',
                MARKER_HUNGARIAN,
                '-',
                f'Hungarian: $\\alpha$ = {alpha}, $\\beta$ = {beta}'
            ),
            (
                f'./{winner_dir}/alpha{alpha}_beta{beta}OptimalGains.csv',
                MARKER_WINNER,
                '--',
                f'Winner Selection: $\\alpha$ = {alpha}, $\\beta$ = {beta}'
            ),
        ):
            try:
                avg_df = calculate_averages(
                    pd.read_csv(path)
                )

            except FileNotFoundError:
                print(f"  File not found: {path}")
                continue

            x = fue_counts(avg_df['Prefix'])
            xticks = x

            ax.plot(
                x,
                avg_df['Average_Optimal_Gain'],
                marker=marker,
                linestyle=ls,
                color=colors[i],
                label=label,
                markeredgecolor='white',
                markeredgewidth=1.2
            )

    # X-axis
    ax.set_xlabel(
        "Number of FUEs Requiring Resource Sharing (F')",
        fontsize=AXIS_LABEL_FONTSIZE,
        fontweight='normal'
    )

    # Y-axis
    ax.set_ylabel(
        cfg['ylabel'],
        fontsize=AXIS_LABEL_FONTSIZE,
        fontweight='normal'
    )

    if xticks:
        ax.set_xticks(xticks)

    ax.grid(True, alpha=0.3)

    legend_loc = cfg.get(
        'legend_loc',
        'upper left'
    )

    anchor = (
        (0.01, 0.99)
        if legend_loc == 'upper left'
        else (0.01, 0.01)
    )

    ax.legend(
        ncol=2,
        loc=legend_loc,
        fontsize=LEGEND_FONTSIZE,
        bbox_to_anchor=anchor,
        frameon=True,
        framealpha=0.9,
        edgecolor='black'
    )

    os.makedirs(
        OUTPUT_DIR,
        exist_ok=True
    )

    out_path = os.path.join(
        OUTPUT_DIR,
        cfg['out']
    )

    fig.savefig(
        out_path,
        **paper_style.SAVE
    )

    plt.close(fig)

    print(f"Saved {out_path}")


if __name__ == '__main__':
    paper_style.apply()

    for fig_num in FIGURES:
        if fig_num not in FIGURE_CONFIG:
            raise ValueError(
                "FIGURES entries must be one of 4, 5, 6, 7, 8, 9"
            )

        render(fig_num)