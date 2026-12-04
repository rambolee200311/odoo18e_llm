import os
for p in ['/home/oai/skills','/home/oai/share']:
    print(p, os.listdir(p)[:20] if os.path.exists(p) else 'missing')
