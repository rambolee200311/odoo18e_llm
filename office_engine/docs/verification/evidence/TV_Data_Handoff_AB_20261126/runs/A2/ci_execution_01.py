import os, glob, json, textwrap, pathlib
files = []
for p in glob.glob('/mnt/data/*'):
    files.append((p, os.path.basename(p), os.path.getsize(p)))
files
