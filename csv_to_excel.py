import pandas as pd

# Load the CSV file as a DataFrame (with no special separator)
df = pd.read_csv('data/test.csv', dtype=str)

def split_cells(row):
    # For each cell in the row, if it contains a comma, split into multiple columns
    new_row = []
    for cell in row:
        if pd.isna(cell):
            new_row.append('')
        else:
            parts = cell.split(',')
            new_row.extend(parts)
    return new_row

# Apply splitting for all rows and collect results
all_rows = []
max_cols = 0

for _, row in df.iterrows():
    new_row = split_cells(row)
    all_rows.append(new_row)
    max_cols = max(max_cols, len(new_row))

# Normalize row lengths by padding with empty strings
normalized_rows = [r + [''] * (max_cols - len(r)) for r in all_rows]

# Create new DataFrame from expanded rows
df_expanded = pd.DataFrame(normalized_rows)

# Save to Excel
df_expanded.to_excel('output/output.xlsx', index=False, header=False)
