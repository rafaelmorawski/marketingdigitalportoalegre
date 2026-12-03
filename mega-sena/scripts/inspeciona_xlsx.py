import sys, openpyxl
p = sys.argv[1]
wb = openpyxl.load_workbook(p, read_only=False, data_only=False)
for ws in wb.worksheets:
    print("SHEET:", repr(ws.title), "dims:", ws.dimensions, "max_row:", ws.max_row, "max_col:", ws.max_column)
    for r_i, row in enumerate(ws.iter_rows(min_row=1, max_row=6, values_only=True), 1):
        print(r_i, row)
    print("...")
    for r_i, row in enumerate(ws.iter_rows(min_row=max(1, ws.max_row-4), max_row=ws.max_row, values_only=True), max(1, ws.max_row-4)):
        print(r_i, row)
    # formulas?
    nform = 0
    for row in ws.iter_rows():
        for c in row:
            if isinstance(c.value, str) and c.value.startswith('='):
                nform += 1
    print("formulas:", nform)
    print("merged:", ws.merged_cells.ranges[:10] if ws.merged_cells.ranges else None)
