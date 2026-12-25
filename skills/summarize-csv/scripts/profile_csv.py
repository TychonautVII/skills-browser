"""Print a short profile of a CSV file: shape, column types and missing values.

Usage: python profile_csv.py data.csv
"""
import sys

import pandas as pd

df = pd.read_csv(sys.argv[1])
print(f"{df.shape[0]} rows, {df.shape[1]} columns\n")
print(df.dtypes.to_string(), "\n")
print("Share missing:")
print(df.isna().mean().round(3).to_string())
