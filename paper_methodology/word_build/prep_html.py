"""Prepares the paper HTML for insertion into the journal Word template:
drops the screen CSS (the template styles take over) and makes image paths
absolute."""
import os
import re
import sys

src, dst = sys.argv[1:]
d = os.path.dirname(os.path.abspath(src))
h = open(src, encoding='utf8').read()
h = re.sub(r'<style>.*?</style>', '', h, flags=re.S)
h = re.sub(r'<img src="([^"]+)"[^>]*>',
           lambda m: '<img src="file:///%s">' % os.path.join(d, m.group(1)).replace('\\', '/'), h)
open(dst, 'w', encoding='utf8').write(h)
print('images:', len(re.findall('<img ', h)))
