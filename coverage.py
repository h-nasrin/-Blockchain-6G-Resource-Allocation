import pandas as pd
import matplotlib.pyplot as plt
import numpy as np


# ==============================
# AVERAGE PER PREFIX
# ==============================
def calculate_averages(df):
    averages = {}

    for prefix in set(
            file.split('_')[0] + '_' + file.split('_')[1]
            for file in df['CSV_File']):

        subset = df[df['CSV_File'].str.startswith(prefix)]
        averages[prefix] = subset['Optimal_Gain'].mean()

    result_df = pd.DataFrame(list(averages.items()),
                             columns=['Prefix', 'Average_Optimal_Gain'])

    result_df['Sort_Value'] = result_df['Prefix'].str.extract('(\d+)').astype(int)
    result_df = result_df.sort_values(by='Sort_Value')
    result_df = result_df.drop('Sort_Value', axis=1)

    return result_df


# ==============================
# UTILITY-GAP BASED CONVERGENCE
# ==============================
def calculate_convergence(hungarian_df, winner_df):

    merged = pd.merge(
        hungarian_df,
        winner_df,
        on='Prefix',
        suffixes=('_H', '_W')
    )

    gap = np.abs(
        merged['Average_Optimal_Gain_H'] -
        merged['Average_Optimal_Gain_W']
    )

    conv = (1 - (gap / (merged['Average_Optimal_Gain_H'] + 1e-9))) * 100

    return conv.mean()


# ==============================
# CONFIG
# ==============================
alpha_init = np.arange(0.0, 1.01, 0.1)

alpha_values = [f"{x:.2f}" for x in alpha_init]
beta_values  = [f"{1-x:.2f}" for x in alpha_init]


file_paths = [
    f'./HungarianCSV/Hungarian_alpha{a}_beta{b}OptimalGains.csv'
    for a, b in zip(alpha_values, beta_values)
]

file_paths_winner = [
    f'./WinnerSelectionCSV/alpha{a}_beta{b}OptimalGains.csv'
    for a, b in zip(alpha_values, beta_values)
]


# ==============================
# PLOT SETUP
# ==============================
plt.figure(figsize=(14, 10))
colors = plt.cm.Dark2(np.linspace(0, 1, len(file_paths)))

convergence_results = []


# ==============================
# MAIN LOOP
# ==============================
for i, (h_path, w_path) in enumerate(zip(file_paths, file_paths_winner)):

    try:
        df_h = pd.read_csv(h_path)
        df_w = pd.read_csv(w_path)

        avg_h = calculate_averages(df_h)
        avg_w = calculate_averages(df_w)

        # ---------------- Plot Hungarian ----------------
        plt.plot(avg_h['Prefix'],
                 avg_h['Average_Optimal_Gain'],
                 marker='o',
                 linestyle='-',
                 color=colors[i],
                 label=f'Hungarian α={alpha_values[i]}')

        # ---------------- Plot Winner ----------------
        plt.plot(avg_w['Prefix'],
                 avg_w['Average_Optimal_Gain'],
                 marker='s',
                 linestyle='--',
                 color=colors[i],
                 label=f'Winner α={alpha_values[i]}')

        # ---------------- Convergence ----------------
        conv = calculate_convergence(avg_h, avg_w)
        convergence_results.append([alpha_values[i], conv])

    except FileNotFoundError:
        print(f"Missing files for α={alpha_values[i]}")


# ==============================
# PLOT FORMATTING
# ==============================
plt.xlabel('Total Number of FUEs')
plt.ylabel('Average Utility')
plt.grid(True, alpha=0.3)
plt.legend(ncol=2, loc='upper left')
plt.tight_layout()

plt.savefig("utility_comparison.png", dpi=300)
plt.show()


# ==============================
# FINAL TABLE (FOR PAPER)
# ==============================
conv_table = pd.DataFrame(
    convergence_results,
    columns=['α', 'Avg. Convergence (%)']
)

print("\n===== Convergence Table (0 ≤ α ≤ 1) =====")
print(conv_table)