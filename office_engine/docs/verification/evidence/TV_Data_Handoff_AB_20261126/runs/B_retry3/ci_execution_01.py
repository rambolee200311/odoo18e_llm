import os, json, glob, textwrap, pathlib
files = []
for p in glob.glob('/mnt/data/*'):
    files.append((p, os.path.getsize(p)))
files
