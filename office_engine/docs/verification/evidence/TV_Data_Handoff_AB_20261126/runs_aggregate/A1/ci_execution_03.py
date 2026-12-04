import os
for p in ['/home/oai/skills','/home/oai/share']:
    print(p, os.path.exists(p))
    if os.path.exists(p):
        print(os.listdir(p)[:20])
