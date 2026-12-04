for t in tables:
    print(t['name'], len(t.get('records',[])), t.keys())
    recs=t.get('records')
    print(recs[0] if recs else None)
