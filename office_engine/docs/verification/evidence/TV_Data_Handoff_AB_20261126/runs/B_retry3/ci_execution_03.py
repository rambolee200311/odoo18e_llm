import os
for root, dirs, files in os.walk('/home/oai'):
    if 'skill.md' in files and 'spreadsheets' in root:
        print(os.path.join(root,'skill.md'))
