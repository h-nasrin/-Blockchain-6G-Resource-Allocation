#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
On-chain gas cost of the Winner Selection algorithm.

Standalone: reads nothing from the rest of the repo, writes
`figure10_gas_units.png`, `figure11_gas_fee_usd.png`, `figure12_latency.png`
and `gas_estimation_results.csv`. Latency is likewise analytical -- derived from
gas, block time and per-tx gas cap (see estimate_latency), not measured.

    uv run --with matplotlib python gas_fee_estimator.py

--------------------------------------------------------------------------------
METHOD
--------------------------------------------------------------------------------
No blockchain is deployed or queried. Gas is derived *analytically*: for each
algorithm we count the EVM operations it must perform as a function of the user
count, price each operation from a gas schedule, and sum. This is the same
approach used for the NOMA/SCALE study (`Noma-Scale/gas_fee_estimator.py`), so
the two papers report gas on a consistent basis.

The figure answers one question: as the femtocell population grows, does the
allocation step still fit in an Ethereum block?

Three methods are compared, all on the F' x M utility matrix T' of Section IV:

  Hungarian (on-chain)
      The optimal benchmark. `hungerian.py` pads the F'xM matrix with dummy
      columns to make it square before calling linear_sum_assignment, so the
      cost is the textbook O(F^3). Modelled as implemented, not as it could be.

  Winner Selection (on-chain)
      The paper's heuristic executed in the contract: one pass over T' to build
      the quality factors (12), an insertion sort of the F' QF values (this is
      what Section V says the contract does -- note it is O(F^2), not the
      O(F log F) claimed in Section IV), then the greedy argmax loop of Table I.

  Winner Selection (verify-only)   -- DISABLED, see METHODS below
      The ordering and allocation are computed off-chain by the RPS and
      submitted; the contract verifies rather than recomputes. Sortedness is
      checked in O(F) over calldata and only the M selected rows of T' are read
      back to confirm each greedy pick was the argmax over the remaining MUEs.
      This is a proposed refinement, not what the paper currently describes, so
      it is commented out of METHODS and does not appear in the figures.

Cost boundary: these figures cover the *selection* transaction only.
Registration, bid commit/reveal, gain-vector submission, ERC-4907 lease issuance
and payment settlement are separate transactions and are not included here.
"""

import csv
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# ==============================================================================
# CONFIGURATION
# ==============================================================================

NUM_MUES = 36                              # M, fixed (Table II)
FUE_COUNTS = list(range(48, 121, 6))       # F', matches the sweep in Figs. 4-9

VALUES_PER_SLOT = 4        # uint64 utility values packed into one 256-bit slot
SORT_CASE = "worst"        # insertion sort comparisons: "worst" (F^2/2) or "average" (F^2/4)
GAS_PROFILE = "berlin"     # "berlin" = EIP-2929 accounting; "legacy" = the NOMA study's table

# Ethereum per-transaction cap (EIP-7825).
ETH_TX_GAS_CAP = 16_777_216

# Rendered figures are tracked in the repo alongside the Fig. 4-9 outputs.
OUTPUT_DIR = 'figures_new'

# Price snapshots supplied by user, 27 Nov 2026 (not simultaneous).
# ETH: Etherscan/Arbiscan; POL and AVAX: CoinGecko.
TOKEN_PRICE_USD = {"ethereum_mainnet": 1721.63, "polygon": 0.07745,
                   "arbitrum": 1721.63, "avalanche_c": 6.62}
# Etherscan, Polygon Gas Station (base + max priority), Arbiscan, Snowtrace.
# Arbitrum excludes L1 data posting fees.
GAS_PRICES_GWEI = {"ethereum_mainnet": 2.082, "polygon": 267.956027249,
                   "arbitrum": 0.02, "avalanche_c": 11.25}

# Network timing, for the latency estimate. Like the gas prices these are
# PARAMETERS (snapshot Oct 2026) -- re-check before quoting latency in the paper.
#   block_time_s  mean block / slot interval
#   tx_gas_cap    the most gas ONE transaction may use: the per-tx cap where the
#                 chain has one, else the block gas limit
#   finality_s    extra delay from inclusion until the result cannot be reverted
#                 (L1-final for Ethereum; batch posted + L1-final for rollups;
#                 the 7-day fraud-proof window only gates withdrawals and is not
#                 counted)
NETWORK_TIMING = {
    # 12 s slots; EIP-7825 (Fusaka) caps a tx at 2^24 gas; finality = 2 epochs.
    "ethereum_mainnet": {"block_time_s": 12.0, "tx_gas_cap": 16_777_216, "finality_s": 768.0},
    # 1.5 s from supplied Polygon Gas Station snapshot; 5 s extra delay assumed.
    # tx_gas_cap = block gas limit after the Bhilai raise (unverified value).
    "polygon":          {"block_time_s":  1.5, "tx_gas_cap": 45_000_000, "finality_s":   5.0},
    # ~250 ms sequencer blocks, 32M block gas limit; illustrative additional L1-related confirmation delay, not full settlement.
    "arbitrum":         {"block_time_s":  0.25, "tx_gas_cap": 32_000_000, "finality_s": 1200.0},
    # Snowman consensus: a block is final once accepted (~1-2 s), so no extra
    # finality delay. Block time and gas cap are rough -- ACP-176 makes the gas
    # limit dynamic; 15M is the pre-Octane target (unverified).
    "avalanche_c":      {"block_time_s":  2.0, "tx_gas_cap": 15_000_000, "finality_s":    0.0},
}

# Gas schedules.
GAS_PROFILES = {
    # EIP-2929 (Berlin) accounting -- what a current client actually charges.
    "berlin": {
        "tx_base":       21000,
        "sload_cold":     2100,
        "sload_warm":      100,
        "sstore_set":    22100,   # zero -> non-zero, cold slot (20000 + 2100)
        "arithmetic":        3,
        "comparison":        3,
        "assignment":        3,
        "loop_iteration":   10,
        "calldata_byte":    16,
    },
    # The table used in the NOMA/SCALE study, kept so that study's numbers can
    # be reproduced exactly. Its SLOAD/SSTORE costs predate EIP-2929.
    "legacy": {
        "tx_base":           0,
        "sload_cold":      200,
        "sload_warm":      200,
        "sstore_set":    20000,
        "arithmetic":        3,
        "comparison":        3,
        "assignment":        3,
        "loop_iteration":   10,
        "calldata_byte":     0,
    },
}

G = GAS_PROFILES[GAS_PROFILE]


# ==============================================================================
# STORAGE HELPERS
# ==============================================================================

def read_values(n_values, cold=True):
    """Gas to read n packed utility values out of storage and unpack them.

    Values are stored VALUES_PER_SLOT to a slot, so the SLOAD count is the slot
    count, not the value count. Each value then costs a shift and a mask.
    """
    slots = math.ceil(n_values / VALUES_PER_SLOT)
    sload = G["sload_cold"] if cold else G["sload_warm"]
    return slots * sload + n_values * 2 * G["arithmetic"]


def matrix_load_gas(rows, cols):
    """First full read of the F' x M utility matrix -- every slot is cold."""
    return rows * read_values(cols, cold=True)


def sort_comparisons(n):
    """Insertion sort comparison count."""
    if SORT_CASE == "worst":
        return n * (n - 1) // 2
    return n * (n - 1) // 4


def greedy_scan_count(n_fues, n_mues):
    """Candidate inspections in the Table I greedy loop.

    Round k picks the argmax over the MUEs still unallocated, so it inspects
    (M - k + 1) candidates. The loop ends when the MUEs run out, which for
    F' > M happens after M rounds -- so this term is bounded by M, not F'.
    """
    rounds = min(n_fues, n_mues)
    return sum(n_mues - k + 1 for k in range(1, rounds + 1)), rounds


# ==============================================================================
# GAS ESTIMATORS
# ==============================================================================

def estimate_hungarian_gas(n_fues, n_mues):
    """Hungarian assignment executed on-chain, as implemented in hungerian.py."""
    b = {}
    b["tx_base"] = G["tx_base"]
    b["matrix_load"] = matrix_load_gas(n_fues, n_mues)

    # The matrix is padded to F' x F' before solving, so the augmenting-path
    # search runs over the square problem: O(F^3) inner iterations, each a
    # couple of arithmetic ops, a comparison and loop overhead.
    inner = n_fues ** 3
    b["assignment_core"] = inner * (
        2 * G["arithmetic"] + G["comparison"] + G["loop_iteration"]
    )

    rounds = min(n_fues, n_mues)
    b["result_store"] = rounds * G["sstore_set"]

    return sum(b.values()), b


def estimate_winner_selection_gas(n_fues, n_mues):
    """Winner Selection computed on-chain (Table I, with the Section V sort)."""
    b = {}
    b["tx_base"] = G["tx_base"]
    b["matrix_load"] = matrix_load_gas(n_fues, n_mues)

    # Quality factor (12): row sum over M, then one division per FUE.
    cells = n_fues * n_mues
    b["qf_accumulate"] = cells * (G["arithmetic"] + G["loop_iteration"])
    b["qf_divide"] = n_fues * G["arithmetic"]

    # Insertion sort of the F' quality factors, held in memory.
    ops = sort_comparisons(n_fues)
    b["sort"] = ops * (G["comparison"] + G["loop_iteration"]) + ops * 2 * G["assignment"]

    # Greedy argmax loop -- matrix entries are re-read, so these slots are warm.
    scans, rounds = greedy_scan_count(n_fues, n_mues)
    b["greedy_scan"] = scans * (G["comparison"] + G["loop_iteration"]) + read_values(scans, cold=False)

    b["result_store"] = rounds * G["sstore_set"]

    return sum(b.values()), b


def estimate_winner_selection_verify_gas(n_fues, n_mues):
    """Winner Selection verified on-chain, computed off-chain by the RPS."""
    b = {}
    b["tx_base"] = G["tx_base"]

    # Calldata: the claimed ordering (2 bytes per FUE index) and the claimed
    # quality factors (8 bytes each).
    b["calldata"] = n_fues * (2 + 8) * G["calldata_byte"]

    # Sortedness of the submitted permutation: one pass, no storage touched.
    b["verify_sorted"] = (n_fues - 1) * (G["comparison"] + G["loop_iteration"])

    # Confirm each greedy pick really was the argmax over the MUEs still free.
    # Only the M selected FUE rows are read back, not the whole matrix.
    scans, rounds = greedy_scan_count(n_fues, n_mues)
    b["verify_argmax"] = scans * (G["comparison"] + G["loop_iteration"])
    b["selected_rows_load"] = rounds * read_values(n_mues, cold=True)

    b["result_store"] = rounds * G["sstore_set"]

    return sum(b.values()), b


METHODS = {
    "Hungarian":                    estimate_hungarian_gas,
    "Winner Selection":             estimate_winner_selection_gas,
    # Verify-don't-compute variant. Not part of the paper as written -- it is a
    # proposed refinement, so it is left out of the figures for now. Re-enable
    # by uncommenting; everything downstream picks it up automatically.
    # "Winner Selection (verify)":    estimate_winner_selection_verify_gas,
}


# ==============================================================================
# FEES
# ==============================================================================

def gas_to_fee(gas_units, network):
    """Convert gas units to the network's fee token and USD at the configured prices."""
    fee_native = gas_units * GAS_PRICES_GWEI[network] / 1e9
    return fee_native, fee_native * TOKEN_PRICE_USD[network]


# ==============================================================================
# LATENCY
# ==============================================================================

def estimate_latency(gas_units, network):
    """Analytical latency of the selection step on one network.

    Latency is set by block time, not gas: a transaction under the gas cap waits
    for one block whatever it costs. Gas only matters once it exceeds the cap --
    the model hypothetically splits the computation into ceil(gas / cap) sequential
    transactions, each landing in a later block (actual partitioning is not validated; the extra gas for persisting
    intermediate state between them is not modelled). Expected wait for the
    first block is half a block interval. EVM execution time (~tens of ms for a
    few M gas) and mempool congestion are ignored.

    Returns (n_transactions, seconds to inclusion, seconds to finality).
    """
    t = NETWORK_TIMING[network]
    n_tx = math.ceil(gas_units / t["tx_gas_cap"])
    inclusion = 0.5 * t["block_time_s"] + n_tx * t["block_time_s"]
    return n_tx, inclusion, inclusion + t["finality_s"]


def build_results():
    """One row per (F', method, network), plus the operation breakdown."""
    rows = []
    for n_fues in FUE_COUNTS:
        for method, estimator in METHODS.items():
            gas, breakdown = estimator(n_fues, NUM_MUES)
            for network in GAS_PRICES_GWEI:
                fee_native, fee_usd = gas_to_fee(gas, network)
                n_tx, lat_incl, lat_final = estimate_latency(gas, network)
                rows.append({
                    "num_fues": n_fues,
                    "num_mues": NUM_MUES,
                    "method": method,
                    "network": network,
                    "gas_units": gas,
                    "fee_native": fee_native,
                    "fee_usd": fee_usd,
                    "fits_in_single_tx": gas <= NETWORK_TIMING[network]["tx_gas_cap"],
                    "n_transactions": n_tx,
                    "latency_inclusion_s": lat_incl,
                    "latency_finality_s": lat_final,
                    **{f"op_{k}": v for k, v in breakdown.items()},
                })
    return rows


def write_csv(rows, path="gas_estimation_results.csv"):
    fields = sorted({k for r in rows for k in r},
                    key=lambda k: (k.startswith("op_"), k))
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print(f"wrote {path}  ({len(rows)} rows)")


# ==============================================================================
# PLOTTING
# ==============================================================================

# One shared type scale across all nine figures -- see paper_style.py.
import paper_style
paper_style.apply()

METHOD_COLORS = {
    "Hungarian":                 "#E74C3C",
    "Winner Selection":          "#2E86C1",
    "Winner Selection (verify)": "#27AE60",
}

NETWORK_STYLES = {
    "ethereum_mainnet": {"marker": "o", "linestyle": "-",  "name": "Ethereum", "alpha": 1.0},
    "polygon":          {"marker": "s", "linestyle": "--", "name": "Polygon",  "alpha": 0.7},
    "arbitrum":         {"marker": "^", "linestyle": "-.", "name": "Arbitrum", "alpha": 0.5},
    "avalanche_c":      {"marker": "D", "linestyle": ":",  "name": "Avalanche C-Chain", "alpha": 0.85},
}


def plot_gas_units(rows, out="figure10_gas_units.png"):
    """Gas units vs FUE count, against the Ethereum transaction cap."""
    fig, ax = plt.subplots(figsize=paper_style.FIGSIZE)

    for method in METHODS:
        pts = sorted({(r["num_fues"], r["gas_units"]) for r in rows if r["method"] == method})
        ax.plot([p[0] for p in pts], [p[1] for p in pts],
                marker="o", color=METHOD_COLORS[method], label=method,
                markeredgecolor="white", markeredgewidth=1.5)

    ax.axhline(ETH_TX_GAS_CAP, color="#555555", linestyle=":", linewidth=2.5)
    ax.text(FUE_COUNTS[-1], ETH_TX_GAS_CAP * 0.86,
            f"Ethereum transaction gas cap ({ETH_TX_GAS_CAP/1e6:.2f}M)",
            fontsize=15, color="#555555", fontweight="normal",
            ha="right", va="top")

    ax.set_yscale("log")
    ax.set_xlabel("Number of Resource-Sharing FUEs (F')", fontweight="normal")
    ax.set_ylabel("Gas Units per Selection Transaction", fontweight="normal")
    ax.set_xticks(FUE_COUNTS)
    ax.grid(True, alpha=0.3, which="both")
    ax.legend(loc="upper left", **paper_style.LEGEND)

    fig.tight_layout()
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out_path = os.path.join(OUTPUT_DIR, out)
    fig.savefig(out_path, **paper_style.SAVE)
    plt.close(fig)
    print(f"wrote {out_path}")


def plot_fee_usd(rows, out="figure11_gas_fee_usd.png",
                 methods=("Hungarian", "Winner Selection"),
                 networks=("ethereum_mainnet", "polygon", "arbitrum", "avalanche_c")):
    """Fee in USD vs FUE count, per method and per network."""
    fig, ax = plt.subplots(figsize=paper_style.FIGSIZE)

    for method in methods:
        for network in networks:
            pts = sorted((r["num_fues"], r["fee_usd"]) for r in rows
                         if r["method"] == method and r["network"] == network)
            if not pts:
                continue
            st = NETWORK_STYLES[network]
            ax.plot([p[0] for p in pts], [p[1] for p in pts],
                    marker=st["marker"], linestyle=st["linestyle"],
                    color=METHOD_COLORS[method], alpha=st["alpha"],
                    label=f"{method} ({st['name']})",
                    markeredgecolor="white", markeredgewidth=1.5)

    ax.set_yscale("log")
    ax.set_xlabel("Number of Resource-Sharing FUEs (F')", fontweight="normal")
    ax.set_ylabel("Gas Fee per Selection Transaction (USD)", fontweight="normal")

    ax.set_xticks(FUE_COUNTS)
    ax.grid(True, alpha=0.3, which="both")
    legend = ax.legend(loc="upper left", **paper_style.LEGEND)
    legend.set_title("Method & Network", prop={"weight": "normal", "size": 17})

    fig.text(0.99, 0.01,
             f"ETH = ${TOKEN_PRICE_USD['ethereum_mainnet']:,.2f}, "
             f"POL = ${TOKEN_PRICE_USD['polygon']:.5f}, "
             f"AVAX = ${TOKEN_PRICE_USD['avalanche_c']:.2f}",
             ha="right", va="bottom", fontsize=13, color="#666666")

    fig.tight_layout()
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out_path = os.path.join(OUTPUT_DIR, out)
    fig.savefig(out_path, **paper_style.SAVE)
    plt.close(fig)
    print(f"wrote {out_path}")


# Colour per network for the single-method latency figure.
NETWORK_COLORS = {
    "ethereum_mainnet": "#34495E",
    "polygon":          "#8E44AD",
    "arbitrum":         "#2E86C1",
    "avalanche_c":      "#16A085",
}


def plot_latency(rows, out="figure12_latency.png",
                 method="Winner Selection",
                 networks=("ethereum_mainnet", "polygon", "arbitrum", "avalanche_c")):
    """Estimated Winner Selection latency vs FUE count, per network.

    Winner Selection only: the Hungarian selection outgrows the per-transaction
    gas cap (Ethereum from F' = 96, see NETWORK_TIMING) and is not a viable
    on-chain baseline. Solid = time to inclusion, dotted = time to finality.
    """
    fig, ax = plt.subplots(figsize=paper_style.FIGSIZE)

    # Some series coincide exactly (Avalanche is final on acceptance, ). Shift each repeat sideways by a
    # fraction of the FUE step so every marker stays visible.
    DODGE = (0.0, 1.5, -1.5, 3.0)
    seen = {}

    # Inclusion series first, then finality, so the two legend columns read
    # inclusion | finality for each network.
    for kind, col, style in (("inclusion", 1, "-"), ("finality", 2, ":")):
        for network in networks:
            sel = sorted((r["num_fues"], r["latency_inclusion_s"], r["latency_finality_s"])
                         for r in rows if r["method"] == method and r["network"] == network)
            if not sel:
                continue
            st = NETWORK_STYLES[network]
            ys = [p[col] for p in sel]
            key = tuple(round(y, 6) for y in ys)
            shift = DODGE[seen.get(key, 0) % len(DODGE)]
            seen[key] = seen.get(key, 0) + 1
            marker_style = (dict(markeredgecolor="white", markeredgewidth=1.5)
                            if kind == "inclusion" else
                            dict(markerfacecolor="white", markeredgewidth=2))
            ax.plot([p[0] + shift for p in sel], ys, marker=st["marker"],
                    linestyle=style, color=NETWORK_COLORS[network],
                    label=f"{st['name']} ({kind})", **marker_style)

    ax.set_yscale("log")
    ax.set_xlabel("Number of Resource-Sharing FUEs (F')", fontweight="normal")
    ax.set_ylabel("Estimated Winner Selection Latency (Sec.)", fontweight="normal")
    ax.set_ylim(0.1, 1e5)      # headroom above the finality curves for the legend
    ax.set_xticks(FUE_COUNTS)
    ax.grid(True, alpha=0.3, which="both")
    ax.legend(loc="upper center", ncol=2, **paper_style.LEGEND)

    fig.text(0.99, 0.01,
             "block time " + " / ".join(
                 f"{NETWORK_TIMING[n]['block_time_s']:g}" for n in networks)
             + " s, finality delay " + " / ".join(
                 f"{NETWORK_TIMING[n]['finality_s']:g}" for n in networks) + " s",
             ha="right", va="bottom", fontsize=13, color="#666666")

    fig.tight_layout()
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out_path = os.path.join(OUTPUT_DIR, out)
    fig.savefig(out_path, **paper_style.SAVE)
    plt.close(fig)
    print(f"wrote {out_path}")


# ==============================================================================
# SUMMARY
# ==============================================================================

def print_summary(rows):
    print()
    print("=" * 78)
    print(f"WINNER SELECTION GAS ANALYSIS   M = {NUM_MUES},  "
          f"F' = {FUE_COUNTS[0]}..{FUE_COUNTS[-1]},  profile = {GAS_PROFILE}")
    print("=" * 78)

    hdr = f"{'F':>5} | " + " | ".join(f"{m:>26}" for m in METHODS)
    print(hdr)
    print("-" * len(hdr))
    for n_fues in FUE_COUNTS:
        cells = []
        for method in METHODS:
            gas = next(r["gas_units"] for r in rows
                       if r["num_fues"] == n_fues and r["method"] == method)
            flag = " " if gas <= ETH_TX_GAS_CAP else "!"
            cells.append(f"{gas:>22,}{flag} ")
        print(f"{n_fues:>5} | " + " | ".join(cells))
    print("  ('!' = exceeds Ethereum transaction gas cap)")

    print()
    f_max = FUE_COUNTS[-1]
    get = lambda m: next(r["gas_units"] for r in rows
                         if r["num_fues"] == f_max and r["method"] == m)
    hun, win = get("Hungarian"), get("Winner Selection")
    print(f"At F' = {f_max}:")
    print(f"  Hungarian is {hun/win:.1f}x the gas of Winner Selection "
          f"({hun/ETH_TX_GAS_CAP:.1f}x the Ethereum transaction cap).")

    if "Winner Selection (verify)" in METHODS:
        ver = get("Winner Selection (verify)")
        store = next(r["op_result_store"] for r in rows
                     if r["num_fues"] == f_max and r["method"] == "Winner Selection (verify)")
        print(f"  Verifying instead of computing saves a further {(1 - ver/win)*100:.0f}%.")
        print(f"  Verification is storage-bound, not compute-bound: "
              f"{store/ver*100:.0f}% of its gas is the SSTOREs that record the result.")
    print()

    print("ESTIMATED LATENCY (inclusion / finality, s; [n] = transactions needed)")
    for network in NETWORK_TIMING:
        cells = []
        for method in METHODS:
            for n_fues in (FUE_COUNTS[0], f_max):
                r = next(r for r in rows if r["num_fues"] == n_fues
                         and r["method"] == method and r["network"] == network)
                cells.append(f"{method[:9]} F'={n_fues}: {r['latency_inclusion_s']:.2f}"
                             f" / {r['latency_finality_s']:.0f} [{r['n_transactions']}]")
        print(f"  {network:<17} " + "   ".join(cells))
    print()


def main():
    rows = build_results()
    write_csv(rows)
    plot_gas_units(rows)
    plot_fee_usd(rows)
    plot_latency(rows)
    print_summary(rows)


if __name__ == "__main__":
    main()
