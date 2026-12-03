import numpy as np
import pandas as pd
import os

# Constants
num_fues = 120  # Total number of FUEs
num_runs = 500  # Number of files to generate
output_dir = "FUE_Bid_Files_4_digits"
os.makedirs(output_dir, exist_ok=True)

# Function to create random bids for FUEs
def generate_random_bids(num_fues):
    # Generate random bids between 0 and 1
    bids = np.random.rand(num_fues)
    # Assign FUE IDs
    fue_ids = [f"FUE_{i+1}" for i in range(num_fues)]
    # Create a DataFrame
    df = pd.DataFrame({"FUE_ID": fue_ids, "Bid": bids})
    return df

# Generate and save bids for each run
for run in range(1, num_runs + 1):
    bid_df = generate_random_bids(num_fues)
    file_name = f"FUE_database_36{num_fues}_{run}.csv"
    file_path = os.path.join(output_dir, file_name)
    bid_df.to_csv(file_path, index=False)
    print(f"Run {run}: FUE bids saved to {file_path}")

print(f"All {num_runs} random FUE bid files have been generated and saved in '{output_dir}'.")
