import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import os

# Constants
num_mues = 36  # Number of MUEs
num_fues = 120  # Total number of FUEs
num_fbs = 6  # Number of Femtocells
fues_per_fbs = num_fues // num_fbs  # FUEs per FBS
r_m = 500  # Macrocell radius
r_f = 60  # Femtocell radius
P_max = 10 ** (-7 / 10)  # Maximum transmit power (W)
SINR_Th = -2.5  # SINR Threshold (dB)
Noise_Power = (10 ** (-204 / 10)) * 180000  # Noise power (W)

# Output directory
output_dir = "Te_matrices"
os.makedirs(output_dir, exist_ok=True)

# Function to create one Te matrix
def generate_te_matrix():
    # Macrocell base station center
    macrocell_center = (0, 0)

    # Femtocell base station positions
    angles = np.linspace(0, 2 * np.pi, num_fbs, endpoint=False)
    femtocell_positions = [(r_m * np.cos(theta), r_m * np.sin(theta)) for theta in angles]

    # Generate MUE positions
    mue_positions = []
    while len(mue_positions) < num_mues:
        d = r_m * np.sqrt(np.random.rand())
        theta = 2 * np.pi * np.random.rand()
        x, y = d * np.cos(theta), d * np.sin(theta)
        mue_positions.append((x, y, d))  # (x, y, distance)

    # Generate FUE positions
    fue_positions = []
    for fbs_idx, (fbs_x, fbs_y) in enumerate(femtocell_positions):
        for _ in range(fues_per_fbs):
            d = r_f * np.sqrt(np.random.rand())
            theta = 2 * np.pi * np.random.rand()
            x, y = d * np.cos(theta) + fbs_x, d * np.sin(theta) + fbs_y
            fue_positions.append((x, y, fbs_idx + 1, d))  # (x, y, FBS index, distance)

    # Convert to NumPy arrays
    mue_positions = np.array(mue_positions)
    fue_positions = np.array(fue_positions)

    # Calculate MUE-FUE pair distances and SINR
    Te_matrix = np.zeros((num_fues, num_mues))  # SINR matrix
    for i, (fue_x, fue_y, fbs_idx, fue_d) in enumerate(fue_positions):
        for j, (mue_x, mue_y, mue_d) in enumerate(mue_positions):
            # Calculate path loss and gains
            d_fue_mbs = np.sqrt(fue_x**2 + fue_y**2)
            g_fue_mbs = 1 / (10 ** ((127 + 30 * np.log10(d_fue_mbs / 1000)) / 10))
            d_mue_mbs = mue_d
            h_mue_mbs = 1 / (10 ** ((127 + 30 * np.log10(d_mue_mbs / 1000)) / 10))
            d_fue_fbs = fue_d
            h_fue_fbs = 1 / (10 ** ((127 + 30 * np.log10(d_fue_fbs / 1000)) / 10))
            d_mue_fbs = np.sqrt((mue_x - femtocell_positions[int(fbs_idx) - 1][0])**2 +
                                (mue_y - femtocell_positions[int(fbs_idx) - 1][1])**2)
            g_mue_fbs = 1 / (10 ** ((127 + 30 * np.log10(d_mue_fbs / 1000)) / 10))

            # Compute SINR
            p_fue = P_max
            p_mue_th = p_fue * g_fue_mbs * (10 ** (SINR_Th / 10)) / h_mue_mbs + Noise_Power * (10 ** (SINR_Th / 10)) / h_mue_mbs
            SINR_FUE = (p_fue * h_fue_fbs) / (Noise_Power + g_mue_fbs * p_mue_th)
            if SINR_FUE > (10 ** (SINR_Th / 10)):
                Te_matrix[i, j] = 10 * np.log10(SINR_FUE)  # Store SINR in dB

    # Normalize the SINR matrix to range [0, 1]
    Te_min = Te_matrix.min()
    Te_max = Te_matrix.max()
    Te_matrix_normalized = (Te_matrix - Te_min) / (Te_max - Te_min)

    return Te_matrix_normalized

# Generate 100 Te matrices
for run in range(1, 501):
    Te_matrix_normalized = generate_te_matrix()

    # Save each Te matrix to a CSV file
    file_name = f"Te_{num_mues}{num_fues}_{run}.csv"
    file_path = os.path.join(output_dir, file_name)
    Te_df = pd.DataFrame(Te_matrix_normalized, columns=[f'MUE_{i+1}' for i in range(num_mues)],
                         index=[f'FUE_{i+1}' for i in range(num_fues)])
    Te_df.to_csv(file_path)

    print(f"Run {run}: Te matrix saved to {file_path}")

print("All 100 normalized Te matrices have been generated and saved.")
