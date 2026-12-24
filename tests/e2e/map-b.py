import re
p='docs/levels/data/4-1.json'; s=open(p).read()
s=s.replace('''    "1.........=",\n    "2.........D",''','''    "1.........=",\n    "=.........=",\n    "2.........D",''')
s=s.replace('"size": [11, 8]','"size": [11, 9]').replace('"spawns": [[2, 5], [4, 5], [6, 5], [8, 5]]','"spawns": [[2, 6], [4, 6], [6, 6], [8, 6]]')
open(p,'w').write(s)
