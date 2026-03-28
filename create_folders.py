import os

base_dir = os.path.join(os.path.dirname(__file__), "data", "celeb_mini_subset50")
paths_file = os.path.join(base_dir, "paths.txt")

with open(paths_file, "r") as f:
    for line in f:
        folder_name = line.strip()
        if folder_name:
            os.makedirs(os.path.join(base_dir, folder_name), exist_ok=True)

print("Done — folders created.")
