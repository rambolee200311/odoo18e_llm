# inspect one with more keys / target
for r in records:
    ms=get_moves(r)
    if ms:
        print(ms[0]); break
