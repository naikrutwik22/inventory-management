
import pandas as pd

# Read the historical sales dataset
df = pd.read_csv(
    "data/store-sales-time-series-forecasting/train.csv"
)

# Display the number of rows and columns
print("Dataset Shape:")
print(df.shape)

# Display all column names
print("\nColumn Names:")
print(df.columns.tolist())

# Display the first 5 records
print("\nFirst 5 Records:")
print(df.head())

# Display the data types of each column
print("\nData Types:")
print(df.dtypes)
