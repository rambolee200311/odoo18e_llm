from collections import Counter
Counter(('HOYMILES' if (p[1] or '').startswith('HOYMILES') else 'other') for p in prod_names), [p for p in prod_names if not (p[1] or '').startswith('HOYMILES')]
