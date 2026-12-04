import os
os.listdir('/home/oai/skills')[:20] if os.path.exists('/home/oai/skills') else 'no'
