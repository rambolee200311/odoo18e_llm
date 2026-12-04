import os
matches=[]
for base in ['/home/oai','/usr/local/lib/python3.11/site-packages','/opt']:
    if os.path.exists(base):
        for dirpath, dirnames, filenames in os.walk(base):
            if 'artifact_tool' in dirpath.lower() or any('artifact_tool' in f.lower() for f in filenames):
                matches.append(dirpath)
            if len(matches)>20: break
        if len(matches)>20: break
print(matches[:20])
