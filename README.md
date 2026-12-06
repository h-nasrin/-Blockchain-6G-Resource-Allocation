# A Blockchain-Based Resource Allocation Framework for Heterogeneous 6G Wireless Networks

Simulation and assignment experiments for 6G MUE/FUE pairing. This repository compares the Hungarian algorithm against the proposed Winner Selection (WS) heuristic across a sweep of `(alpha, beta)` weight combinations.

The evaluation considers average utility, normalized financial bid benefit, normalized channel gain, and approximation performance relative to the optimal Hungarian benchmark. The manuscript also presents a scenario-based analytical assessment of blockchain deployment feasibility.

## Repository Layout

Tracked in Git:

- `simulation_gain_creation.py` — generates SINR (`Te`) matrices into `Te_matrices/`.
- `simulation_bid_creation.py` — generates random FUE bid files.
- `hungerian.py` — runs the Hungarian assignment over the inputs and writes summary CSVs.
- `coverage.py` — compares average utility and calculates relative approximation performance percentages.
- `increment.py` — reads the summary CSVs and generates simulation result figures.
- `calculate_and_plot_averages.py` — alternative plotting script (interactive `plt.show`).
- `HungarianCSV/`, `HungarianCSVBenefit/`, `HungarianCSVGain/` — committed Hungarian summary outputs for each `(alpha, beta)` combination.
- `WinnerSelectionCSV/`, `WinnerSelectionCSVBenefit/`, `WinnerSelectionCSVGain/` — committed Winner Selection summary outputs.

Not tracked (gitignored):

- `Te_matrices/`, `FUE_Bid_Files/` — raw inputs to the pipeline that can be regenerated locally.
- `newOutPut/` — per-run pairing CSVs written by `hungerian.py`. These files are not required by the subsequent plotting and performance analysis scripts and are intentionally excluded from the repository.
- `plot.png` — generated locally when needed.
- `scripts/`, `outputPairing/` — local working directories.

## Plotting

The `increment.py` script reads the committed summary CSVs in `HungarianCSV*/` and `WinnerSelectionCSV*/` and plots a selected metric versus the total number of FUEs, comparing the Hungarian and Winner Selection methods.

The simulation result figures (Figs. 4–9) can be reproduced directly from the provided summary CSV files without regenerating the raw simulation inputs.

Set `FIGURE = 4..9` in `increment.py`, according to the table below, and run:

`python increment.py`

## Paper Figures: Simulation Results

The six simulation result figures (Figs. 4–9) in the manuscript are generated using the same `increment.py` script.

Each figure represents one performance metric over a specific range of `alpha` values. Select the desired figure using the `FIGURE` parameter at the beginning of the script and rerun it.

For each `(alpha, beta)` combination, two curves are plotted:

- Hungarian: solid line with circular markers (`o`).
- Winner Selection: dashed line with square markers (`s`).

Both curves share the same color from the `Dark2` color palette for each weighting combination.

The total number of FUEs ranges from 48 to 120, while the number of MUEs is fixed at 36.

The parameter `alpha` weights the FUEs' financial bids, while `beta = 1 - alpha` weights the channel gain component.

The three performance metrics are:

- **Average Utility** — the combined objective `W = alpha × bid + beta × gain` (`HungarianCSV/`, `WinnerSelectionCSV/`).
- **Normalized Bid Benefit** — the financial component only (`HungarianCSVBenefit/`, `WinnerSelectionCSVBenefit/`).
- **Normalized Channel Gain** — the data-rate/throughput component only (`HungarianCSVGain/`, `WinnerSelectionCSVGain/`).

| FIGURE | Paper Reference | Metric | Alpha / Beta Range | Output File |
|---|---|---|---|---|
| 4 | Fig. 4 | Average Utility | α: 0.00–0.50; β: 1.00–0.50 | `figure4_utility_alpha0.0-0.5.png` |
| 5 | Fig. 5 | Average Utility | α: 0.60–1.00; β: 0.40–0.00 | `figure5_utility_alpha0.6-1.0.png` |
| 6 | Fig. 6 | Normalized Bid Benefit | α: 0.00–0.50; β: 1.00–0.50 | `figure6_bidbenefit_alpha0.0-0.5.png` |
| 7 | Fig. 7 | Normalized Bid Benefit | α: 0.50–1.00; β: 0.50–0.00 | `figure7_bidbenefit_alpha0.5-1.0.png` |
| 8 | Fig. 8 | Normalized Channel Gain | α: 0.00–0.50; β: 1.00–0.50 | `figure8_channelgain_alpha0.0-0.5.png` |
| 9 | Fig. 9 | Normalized Channel Gain | α: 0.50–1.00; β: 0.50–0.00 | `figure9_channelgain_alpha0.5-1.0.png` |

### Interpretation of Simulation Results

**Average Utility (Figs. 4–5)**

Average utility increases with the number of FUEs and approaches saturation beyond approximately 100 users.

At low `alpha` values, the Hungarian algorithm outperforms Winner Selection. As `alpha` increases, Winner Selection approaches optimality, and at `alpha = 1.0`, the two methods converge.

The highest utility (approximately 30) is achieved at high `alpha` values and high user density, while the lowest utility (approximately 22–23) occurs at low `alpha` values.

**Normalized Bid Benefit (Figs. 6–7)**

At `alpha = 0`, financial bids have no weight in the objective function, and the bid benefit remains approximately constant at 18.

As `alpha` increases, economic performance improves, and for `alpha ≥ 0.5`, the economic performance of the two algorithms becomes closely aligned.

Bid benefit also increases with the number of FUEs because more candidate FUE–MUE pairs become available.

**Normalized Channel Gain (Figs. 8–9)**

This metric represents the data-rate component of the trade-off between financial incentives and network performance.

At higher `alpha` values, greater emphasis is placed on financial bids, and the overall channel gain decreases as economically favorable pairings replace higher-rate pairings.

Winner Selection closely follows the Hungarian benchmark, with a difference of approximately 2–2.5%.

## Regenerating Simulation Inputs and Hungarian Results

This procedure is required only when regenerating the raw simulation inputs and Hungarian assignment outputs. It is not required for reproducing the figures from the committed summary CSV files.

Run the following commands in order:

1. `python simulation_gain_creation.py`

   Generates 500 SINR matrices in `Te_matrices/`.

2. `python simulation_bid_creation.py`

   Generates 500 random FUE bid files.

3. `python hungerian.py`

   Reads the SINR matrices and FUE bid files, writes per-run pairing results into `newOutPut/`, and updates the Hungarian summary CSV files in `HungarianCSV*/`.

4. `python increment.py`

   Generates a selected simulation result figure (Figs. 4–9), using the Hungarian and Winner Selection summary CSV files.

The corresponding Winner Selection summary outputs must also be available for the comparative plots and approximation performance analysis.

### Known Issue: Bid Output Path Mismatch

The `simulation_bid_creation.py` script currently writes its output files to:

`FUE_Bid_Files_4_digits/`

However, `hungerian.py` reads its input files from:

`FUE_Bid_Files/`

To resolve this mismatch, either rename the output directory after step 2 or change the `output_dir` variable in `simulation_bid_creation.py` to `FUE_Bid_Files` before running the script.

## Approximation Performance Analysis

Run the following command from the repository root:

`python coverage.py`

The script reads the summary CSV files in `HungarianCSV/` and `WinnerSelectionCSV/`, groups simulation runs by filename prefix, and computes the mean utility for each group.

In the manuscript, the Performance Gap relative to the optimal Hungarian benchmark is defined as:

`Gap (%) = 100 × (U_H - U_WS) / U_H`

where:

- `U_H` denotes the utility obtained by the Hungarian algorithm.
- `U_WS` denotes the utility obtained by the Winner Selection algorithm.

The `coverage.py` script calculates the relative approximation performance using:

`Performance (%) = 100 × (1 - abs(U_H - U_WS) / (U_H + 1e-9))`

The term `1e-9` is included as a numerical safeguard against division by zero.

When the Hungarian solution is optimal and its utility is positive, the two metrics are related, apart from the numerical safeguard, as follows:

`Approximation Performance (%) = 100 - Gap (%)`

The analysis considers 11 weighting combinations, with `alpha` ranging from 0.00 to 1.00 in steps of 0.10 and `beta = 1 - alpha`.

For each weighting combination, the script averages the relative approximation performance scores across matched groups.

As reported in the manuscript, the proposed Winner Selection algorithm achieves an average approximation ratio of approximately **99.2%**, corresponding to an average Performance Gap of approximately **0.8%**.

### Outputs

- A table of approximation performance percentages printed to the terminal, corresponding to the approximation performance results reported in the manuscript. This table is labeled "Convergence Table" in the current implementation.
- An auxiliary visualization (`utility_comparison.png`, 300 dpi) generated by the script for performance comparison. This visualization is not part of the manuscript's reported figures.

All 11 input file pairs are required for complete reproduction of the approximation performance results. Missing files are reported and skipped.

## Blockchain Deployment Feasibility Analysis

The manuscript presents a scenario-based analytical assessment of the feasibility of deploying the proposed resource allocation framework on blockchain platforms.

The analysis considers four blockchain networks:

- Ethereum
- Polygon PoS
- Arbitrum One
- Avalanche C-Chain

The following metrics are evaluated:

- **Gas Consumption:** estimated computational gas requirements of the Hungarian and Winner Selection algorithms.
- **Transaction Fees:** estimated transaction costs in USD across the selected blockchain platforms.
- **Transaction Latency:** estimated transaction inclusion and confirmation latency under the adopted network assumptions.

### Paper Figures: Blockchain Analysis

| Paper Reference | Metric | Output File |
|---|---|---|
| Fig. 10 | Estimated Gas Consumption | `figure10_gas_units` |
| Fig. 11 | Estimated Transaction Fees (USD) | `figure11_gas_fee_usd` |
| Fig. 12 | Estimated Transaction Latency | `figure12_latency` |

The results provide insights into the computational efficiency, transaction costs, and potential scalability of the proposed Winner Selection algorithm for prospective blockchain-based resource allocation.

## Dependencies

The following Python libraries are required for the simulation and plotting scripts:

- `numpy`
- `pandas`
- `scipy`
- `matplotlib`

Install the required dependencies using:

`pip install numpy pandas scipy matplotlib`
