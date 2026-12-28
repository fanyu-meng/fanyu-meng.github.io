"""Check the 1 GB limit of GitHub Pages and the video links: python3 scripts/check-pages-size.py

Runs after every build (npm postbuild), so a deployment over the limit or with a dead video link fails.
The published site is this build plus the whole main branch of largeFiles; the title videos are on
their own acoustics-media-N sites.
"""

import json
from pathlib import Path
import re
import sys
import time
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
SITE = 'https://fanyumeng.com'
TREE = 'https://api.github.com/repos/fanyu-meng/largeFiles/git/trees/main?recursive=1'
LIMIT, WARN = 1_000_000_000, 900_000_000
MEDIA_WARN = 700_000_000


def fetch(url, method='GET', attempts=6):
    for attempt in range(attempts):
        try:
            with urlopen(Request(url, method=method, headers={'User-Agent': 'site-check'}), timeout=60) as response:
                return response.read()
        except OSError:
            if attempt == attempts - 1:
                raise
            time.sleep(20)


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8')
    built = ROOT / 'dist'
    folder = built if built.is_dir() else ROOT / 'public'
    site = sum(f.stat().st_size for f in folder.rglob('*') if f.is_file() and 'largeFiles' not in f.parts)
    index = json.loads((ROOT / 'public/content/acoustics-index.json').read_text(encoding='utf-8'))
    referenced, repositories = set(), set()
    for entry in index:
        for path in (entry.get('videoFile'), entry.get('videoPoster')):
            moved = re.match(r'/(acoustics-media-\d+)/', path or '')
            if moved:
                repositories.add(moved.group(1))
                try:
                    fetch(SITE + path, 'HEAD')
                except OSError as error:
                    sys.exit(f'check-pages-size: {path} 打不开（{error}）。先推送媒体仓库并等它的 Pages 构建完。')
            elif path:
                referenced.add(path)
    for article in (ROOT / 'public/content').rglob('*.json'):
        referenced.update(re.findall(r'/largeFiles/[\w./-]+\.(?:mp4|webp)', article.read_text(encoding='utf-8')))

    try:
        tree = json.loads(fetch(TREE, attempts=3))
    except OSError as error:
        print(f'::warning::读不到 largeFiles 的文件列表（{error}），这次没有检查网站大小。')
    else:
        files = {f'/largeFiles/{x["path"]}': x['size'] for x in tree['tree'] if x['type'] == 'blob'}
        missing = sorted(p for p in referenced if p.startswith('/largeFiles/') and p not in files)
        if missing:
            sys.exit('check-pages-size: largeFiles 里缺少：' + ', '.join(missing[:20]))
        total = site + sum(files.values())
        print(f'网站约 {total / 1e6:.1f} MB（上限 {LIMIT // 1000000} MB）')
        if total > LIMIT:
            sys.exit('check-pages-size: 网站超过 GitHub Pages 的 1 GB 上限。')
        if total > WARN:
            print(f'::warning::网站已 {total / 1e6:.0f} MB，接近 1 GB 上限。')

    newest = max(repositories, key=lambda name: int(name.rsplit('-', 1)[1]), default=None)
    for name in sorted(repositories):
        data = json.loads(fetch(f'{SITE}/{name}/manifest.json?t={int(time.time())}'))
        size = sum(f['bytes'] for files in data['videos'].values() for f in files.values())
        print(f'{name} {size / 1e6:.1f} MB，{len(data["videos"])} 条')
        if name == newest and size > MEDIA_WARN:
            print(f'::warning::{name} 已 {size / 1e6:.0f} MB，800 MB 时要换下一个仓库。')


if __name__ == '__main__':
    main()
