import pandas as pd
import matplotlib.pyplot as plt

# Load the CSV files into DataFrames
df1 = pd.read_csv('./HungarianCSV/Hungarian_alpha0.0_beta1.0OptimalGains.csv')  # First CSV file
df2 = pd.read_csv('./HungarianCSV/Hungarian_alpha0.1_beta0.9OptimalGains.csv')  # Second CSV file
df3 = pd.read_csv('./HungarianCSV/Hungarian_alpha0.2_beta0.8OptimalGains.csv')  # Third CSV file
df4 = pd.read_csv('./HungarianCSV/Hungarian_alpha0.3_beta0.7OptimalGains.csv')  # Fourth CSV file
# df5 = pd.read_csv('./WinnerSelectionCSV/alpha0.99_beta0.01OptimalGains.csv') # Fifth CSV file
df6 = pd.read_csv('./HungarianCSV/Hungarian_alpha1.0_beta0.0OptimalGains.csv')  # Sixth CSV file

# Function to calculate the averages for each unique Te_xxxx pattern
def calculate_averages(df):
    averages = {}
    for prefix in set(file.split('_')[0] + '_' + file.split('_')[1] for file in df['CSV_File']):
        subset = df[df['CSV_File'].str.startswith(prefix)]
        average = subset['Optimal_Gain'].mean()
        averages[prefix] = average
    return pd.DataFrame(list(averages.items()), columns=['Prefix', 'Average_Optimal_Gain']).sort_values(by='Prefix')


# Calculate averages for each CSV
avg_df1 = calculate_averages(df1)
avg_df2 = calculate_averages(df2)
avg_df3 = calculate_averages(df3)
avg_df4 = calculate_averages(df4)
# avg_df5 = calculate_averages(df5)
avg_df6 = calculate_averages(df6)

print("*****************************")
print("Hungarian_alpha0.0_beta1.0OptimalGains.csv", avg_df1)
print("HungarianCSV/Hungarian_alpha0.1_beta0.9OptimalGains.csv'", avg_df2)
print("HungarianCSV/Hungarian_alpha0.2_beta0.8OptimalGains.csv", avg_df3)
print("HungarianCSV/Hungarian_alpha0.3_beta0.7OptimalGains.csv", avg_df4)
print("HungarianCSV/Hungarian_alpha1.0_beta0.0OptimalGains.csv", avg_df6)
print("*****************************")

# Plotting the results
plt.figure(figsize=(10, 6))

plt.plot(avg_df1['Prefix'], avg_df1['Average_Optimal_Gain'], marker='o', linestyle='-', label='Hungarian alpha 0 betta 1')
plt.plot(avg_df2['Prefix'], avg_df2['Average_Optimal_Gain'], marker='s', linestyle='--', label='Hungarian alpha 0.2 betta 0.8')
plt.plot(avg_df3['Prefix'], avg_df3['Average_Optimal_Gain'], marker='*', linestyle='--', label='Hungarian alpha 0.5 betta 0.5')
plt.plot(avg_df4['Prefix'], avg_df4['Average_Optimal_Gain'], marker='^', linestyle='--', label='Hungarian alpha 0.8 betta 0.2')
# plt.plot(avg_df5['Prefix'], avg_df5['Average_Optimal_Gain'], marker='+', linestyle='--', label='Winner Selection alpha 0.99 betta 0.01')
plt.plot(avg_df6['Prefix'], avg_df6['Average_Optimal_Gain'], marker='v', linestyle='--', label='Hungarian alpha 0.8 betta 0.2')

plt.xlabel('Mue and Fue')
plt.ylabel('Average Optimal Utility')
# plt.title('Average Optimal Utility for hungerian and winner selection alpha 0.05 beta 0.95 ')
plt.xticks(rotation=45)
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.show()
