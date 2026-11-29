#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""莞促集团官网 SEO / GEO 自检脚本。
检查：llms.txt、robots.txt 全爬虫放行、sitemap 一致性、JSON-LD、
HTTPS、TDK、语言、首页唯一化。退出码 0 表示 0 错误 0 提示。
"""
import os, re, json, glob, sys
from collections import Counter

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
SITE = 'https://www.guancu.com'
errors, notes = [], []

def E(msg): errors.append(msg)
def N(msg): notes.append(msg)

def read(p):
    with open(p, encoding='utf-8') as f:
        return f.read()

# ---------- 0. 页面清单 ----------
htmls = [h.replace(os.sep, '/') for h in glob.glob('**/*.html', recursive=True)
         if not h.startswith(('_deploy_edgeone', 'baidu-miniprogram', '_tmp_preview'))]
content = [h for h in htmls if h not in ('404.html', 'baidu_verify_codeva-7wpK7NFah7.html')]

# ---------- 1. 语言 ----------
for h in content:
    if not re.search(r'<html lang="zh-CN"', read(h)):
        E(f'{h}: html lang 非 zh-CN')

# ---------- 2. llms.txt ----------
if not os.path.exists('llms.txt'):
    E('llms.txt 缺失')
else:
    ll = read('llms.txt')
    if not ll.startswith('# '): E('llms.txt 首行不是 Markdown 标题')
    for sec in ['企业概览', '官方渠道', '核心页面导航', '引用指引']:
        pass  # 用下面的实际标题匹配
    must = ['## 官方渠道', '## 核心页面导航', '## 引用指引', SITE + '/', 'v@guancu.com']
    for m in must:
        if m not in ll: E(f'llms.txt 缺少: {m}')
    links = re.findall(r'\]\((https://[^)]+)\)', ll)
    if len(links) < 8: N(f'llms.txt 页面导航链接偏少: {len(links)}')

# ---------- 3. robots.txt ----------
rb = read('robots.txt') if os.path.exists('robots.txt') else ''
rb_lines = [x.strip() for x in rb.splitlines()]
uas = ['*', 'Baiduspider', 'Googlebot', 'Bingbot', 'GPTBot', 'OAI-SearchBot',
       'ChatGPT-User', 'Bytespider', 'ClaudeBot', 'Google-Extended', 'PerplexityBot']
for ua in uas:
    if f'User-agent: {ua}' not in rb_lines:
        E(f'robots.txt 未放行 UA: {ua}')
if re.search(r'^Disallow:\s*/\s*$', rb, re.M): E('robots.txt 含 Disallow: / 全站屏蔽')
if 'Host: www.guancu.com' not in rb: E('robots.txt 缺 Host')
if f'Sitemap: {SITE}/sitemap.xml' not in rb: E('robots.txt 缺 Sitemap')

# ---------- 4. sitemap.xml ----------
sm = read('sitemap.xml')
locs = set(re.findall(r'<loc>(.*?)</loc>', sm))
real = {SITE + '/' if h == 'index.html' else SITE + '/' + h for h in content}
if locs != real:
    E(f'sitemap URL 与实际页面不一致: 多{len(locs-real)} 少{len(real-locs)}')
_blocks = re.findall(r'<url>(.*?)</url>', sm, re.S)
lms = re.findall(r'<lastmod>(.*?)</lastmod>', sm)
if any('<lastmod>' not in b for b in _blocks): E('sitemap 部分 URL 缺 lastmod')
if not lms: E('sitemap 无 lastmod')

# ---------- 5. JSON-LD ----------
for h in content:
    t = read(h)
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', t, re.S)
    if not m: E(f'{h}: 无 JSON-LD'); continue
    try:
        d = json.loads(m.group(1))
    except Exception as ex:
        E(f'{h}: JSON-LD 解析失败 {ex}'); continue
    types = [n.get('@type') for n in d.get('@graph', [])]
    if 'Organization' not in types: E(f'{h}: JSON-LD 缺 Organization')
    if 'WebSite' not in types: E(f'{h}: JSON-LD 缺 WebSite')
    if h.startswith('news/') and 'NewsArticle' not in types:
        E(f'{h}: 文章页缺 NewsArticle')
    if h == 'contact.html' and 'FAQPage' not in types:
        E('contact.html: 缺 FAQPage')
    if h.startswith('services/') and 'Service' not in types:
        E(f'{h}: 服务页缺 Service')
    org = next((n for n in d['@graph'] if n.get('@type') == 'Organization'), {})
    if 'availableLanguage' not in org: E(f'{h}: Organization 缺 availableLanguage')
    web = next((n for n in d['@graph'] if n.get('@type') == 'WebSite'), {})
    if 'availableLanguage' not in web: E(f'{h}: WebSite 缺 availableLanguage')

# ---------- 6. HTTPS ----------
for h in htmls + ['sitemap.xml', 'robots.txt', 'llms.txt']:
    if not os.path.exists(h): continue
    for m in re.finditer(r'http://(?:www\.)?guancu\.com', read(h)):
        E(f'{h}: 存在 HTTP 内部链接')

# ---------- 7. TDK ----------
for h in content:
    t = read(h)
    ti = re.search(r'<title>(.*?)</title>', t)
    de = re.search(r'<meta name="description" content="(.*?)"', t)
    kw = re.search(r'<meta name="keywords" content="(.*?)"', t)
    if not ti or not ti.group(1).strip(): E(f'{h}: 缺 title')
    elif len(ti.group(1)) > 60: E(f'{h}: title 过长 {len(ti.group(1))}')
    if not de or not de.group(1).strip(): E(f'{h}: 缺 description')
    elif not (20 <= len(de.group(1)) <= 200): N(f'{h}: description 长度 {len(de.group(1))}')
    if not kw or not kw.group(1).strip(): E(f'{h}: 缺 keywords')
    if re.search(r'续费|旧价格|www\.guancu\.net', t): E(f'{h}: 含过时词')

# ---------- 8. canonical ----------
for h in content:
    t = read(h)
    m = re.search(r'<link rel="canonical" href="(.*?)"', t)
    if not m: E(f'{h}: 缺 canonical')
    elif not m.group(1).startswith(SITE): E(f'{h}: canonical 非 HTTPS 正确域名')

# ---------- 9. 首页唯一化 ----------
js = read('assets/js/main.js')
if '/index.html' not in js or 'replaceState' not in js:
    E('客户端首页唯一化脚本缺失')

# ---------- 输出 ----------
print('=== SEO/GEO 自检报告 ===')
print(f'内容页: {len(content)} | sitemap URL: {len(locs)} | HTML 总数: {len(htmls)}')
print(f'llms.txt 导航链接: {len(links) if os.path.exists("llms.txt") else 0}')
print(f'AI 爬虫放行: {sum(1 for u in uas if f"User-agent: {u}" in rb_lines)}/{len(uas)}')
print(f'错误: {len(errors)} | 提示: {len(notes)}')
for x in errors[:30]: print('  [错误]', x)
for x in notes[:30]: print('  [提示]', x)
if errors or notes:
    sys.exit(1)
print('0 错误 0 提示，全部通过。')
