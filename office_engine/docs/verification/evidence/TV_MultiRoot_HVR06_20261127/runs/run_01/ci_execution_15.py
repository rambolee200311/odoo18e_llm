# recursively search keys/values for service/test
matches=[]
def walk(x,path=''):
    if isinstance(x,dict):
        for k,v in x.items():
            walk(v,path+'/'+str(k))
    elif isinstance(x,list):
        for i,v in enumerate(x): walk(v,path+f'[{i}]')
    elif isinstance(x,str) and any(k in x.lower() for k in ['service','test','测试','服务']):
        matches.append((path,x))
walk(data)
len(matches), matches[:20]
