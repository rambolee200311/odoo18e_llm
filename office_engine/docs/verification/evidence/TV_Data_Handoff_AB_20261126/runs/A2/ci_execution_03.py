import os
print(os.listdir('/home/oai/skills') if os.path.exists('/home/oai/skills') else 'no skills')
