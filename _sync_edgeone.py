# -*- coding: utf-8 -*-
"""把 build.py 产物同步到 EdgeOne 静态部署副本（排除 .py/.git/.zip 等开发文件）。"""
import os, shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
DEP = os.path.join(ROOT, '_deploy_edgeone', '莞促集团官网_EdgeOne')
SKIP_DIRS = {'.git', '.workbuddy', '_dev', '.edgeone', '__pycache__'}
SKIP_FILES = {'.gitignore', 'CNAME', '.nojekyll'}


def collect(base):
    out = {}
    dep_abs = os.path.abspath(DEP)
    for dp, dns, fns in os.walk(base):
        dp_abs = os.path.abspath(dp)
        if dp_abs == dep_abs or dp_abs.startswith(dep_abs + os.sep):
            dns[:] = []
            continue
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for f in fns:
            if f.endswith(('.py', '.zip')) or f in SKIP_FILES:
                continue
            full = os.path.join(dp, f)
            rel = os.path.relpath(full, ROOT).replace(os.sep, '/')
            out[rel] = full
    return out


src = collect(ROOT)
print('source files:', len(src))

# 删除部署副本中已不存在的旧文件，避免列表页与文章页链接断裂
removed = 0
for dp, dns, fns in os.walk(DEP):
    for f in fns:
        full = os.path.join(dp, f)
        rel = os.path.relpath(full, DEP).replace(os.sep, '/')
        if rel not in src:
            os.remove(full)
            removed += 1
print('removed stale files:', removed)

# 复制最新产物
copied = 0
for rel, full in src.items():
    dst = os.path.join(DEP, rel.replace('/', os.sep))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(full, dst)
    copied += 1
print('copied files:', copied)

for rel in ('news/trade-secret-asset-2026.html', 'news/data-ip-registration-2026.html',
            'sitemap.xml', 'news.html', 'news-2.html'):
    p = os.path.join(DEP, rel.replace('/', os.sep))
    print('check', rel, os.path.exists(p))
print('DONE')
