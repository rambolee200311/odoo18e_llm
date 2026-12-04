import os, json, hashlib, glob
print(glob.glob('/mnt/data/*'))
for p in glob.glob('/mnt/data/*'):
    print(p, os.path.getsize(p))
