import os
for root, dirs, fs in os.walk('/home/oai'):
    if 'skill.md' in fs and 'spread' in root:
        print(root)
