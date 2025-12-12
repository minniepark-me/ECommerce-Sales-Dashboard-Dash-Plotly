import pandas as pd

# 1. Define File Names
INPUT_FILE = 'ecommerce_sales.csv'
OUTPUT_FILE = 'ecommerce_sales_CLEAN.csv' # This will be the new, fixed file

# 2. Load the messy data
df = pd.read_csv(INPUT_FILE)

# 3. Rename the column temporarily for the fix (using your column name)
df.rename(columns={'Date': 'Date_Number'}, inplace=True)

# 4. CRITICAL FIX: Convert the Excel date number back to a datetime object
# Excel date numbers start counting from 1900-01-01
df['Order_Date'] = pd.to_datetime(df['Date_Number'], unit='D', origin='1899-12-30')

# 5. Format the date column into the perfect 'DD-MM-YYYY' string
df['Order_Date'] = df['Order_Date'].dt.strftime('%d-%m-%Y')

# 6. Drop the old number column and prepare the final columns
df.drop(columns=['Date_Number'], inplace=True)

# 7. Rename the final date column back to 'Date' for consistency
df.rename(columns={'Order_Date': 'Date'}, inplace=True)

# 8. Save the CLEANED data to a new file
df.to_csv(OUTPUT_FILE, index=False)

print(f"\n✅ SUCCESS: Data cleanup complete!")
print(f"   A new file named '{OUTPUT_FILE}' has been created with clean dates.")
print(f"   You must now update your main dashboard.py script to use this new file.")