import os
import shutil

base_dir = os.path.join(os.path.dirname(__file__), "data", "celeb_mini_subset50")
unsorted_dir = os.path.join(base_dir, "unsorted")

moved = 0
skipped = 0

for filename in os.listdir(unsorted_dir):
    if "_" not in filename:
        skipped += 1
        continue

    folder_name = filename.split("_")[0]
    dest_folder = os.path.join(base_dir, folder_name)

    if not os.path.isdir(dest_folder):
        print(f"No folder for {filename}, skipping")
        skipped += 1
        continue

    shutil.move(os.path.join(unsorted_dir, filename), os.path.join(dest_folder, filename))
    moved += 1

print(f"Done — moved {moved} files, skipped {skipped}")
