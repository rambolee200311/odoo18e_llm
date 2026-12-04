import os, glob
files = []
for root, dirs, fs in os.walk('/mnt/data'):
    for f in fs:
        files.append(os.path.join(root, f))
files[:50], len(files)
