# inspect unique keys, missing
from collections import Counter
Counter(tuple(x.keys()) for x in ml), sum(1 for x in ml if 'location_dest_id' not in x['fields'] or x['fields']['location_dest_id'] in (None, False, '', []))
