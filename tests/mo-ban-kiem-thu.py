#!/usr/bin/env python3
"""Tạo bản sao index.html cho kiểm thử: bỏ lớp bọc (()=>{...})() để script kiểm thử gọi trực tiếp các hàm tính.
Không sửa mã tính toán. Chạy: python3 tests/mo-ban-kiem-thu.py <thư mục ra>; sau đó phục vụ thư mục ra ở cổng 8766."""
import os, re, sys, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/ban-kiem-thu'
os.makedirs(out, exist_ok=True)
h = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
spans = [(m.start(1), m.end(1)) for m in re.finditer(r'<script>(.*?)</script>', h, re.S)]
s, e = max(spans, key=lambda x: x[1] - x[0])
js = h[s:e]
head = '(()=>{"use strict";'
assert js.startswith(head)
body = js[len(head):].rstrip()
assert body.endswith('})();')
body = '"use strict";' + body[:-len('})();')]
open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(h[:s] + body + h[e:])
for d in ('data', 'config', 'fonts'):
    src = os.path.join(ROOT, d); dst = os.path.join(out, d)
    if os.path.isdir(src) and not os.path.exists(dst):
        os.symlink(src, dst)
print(out)
