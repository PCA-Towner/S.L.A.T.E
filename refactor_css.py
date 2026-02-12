import os

path = r"e:\11132025\slate_web\dashboard_template.py"
with open(path, "r", encoding="utf-8") as f:
    lines = f.readlines()

# Verify markers before proceeding to avoid destroying the file
# Dynamic search will handle it.

# Note: Line numbers might have shifted due to imports added at top (7 lines added, 2 removed? No, I replaced 2 lines with 8 lines).
# So lines shifted down by 6 lines.
# Line 53 becomes 53 + 6 = 59.
# Line 2502 becomes 2502 + 6 = 2508.

# Let's find the lines dynamically
start_idx = -1
end_idx = -1

for i, line in enumerate(lines):
    if "<style>" in line and start_idx == -1:
        start_idx = i
    if "</style>" in line and start_idx != -1:
        end_idx = i
        break # Found the matching end

if start_idx == -1 or end_idx == -1:
    print("Could not find <style> block")
    exit(1)

print(f"Replacing lines {start_idx+1} to {end_idx+1}")

new_lines = [
    "    <style>\n",
    "{get_dashboard_css(tokens_css)}\n",
    "    </style>\n"
]

final_lines = lines[:start_idx] + new_lines + lines[end_idx+1:]

with open(path, "w", encoding="utf-8") as f:
    f.writelines(final_lines)
print("Success")
