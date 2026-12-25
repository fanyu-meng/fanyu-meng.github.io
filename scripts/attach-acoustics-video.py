"""Interface for the scheduled publisher: put a published video on its article.

The publisher repository calls this script and never edits the site data itself.

  store  <work-id> <video> --cover <image>   copy the original file into largeFiles
  attach <work-id>                           show it on the article and add a "recently updated" entry
  link   <work-id> <label> <url>             add or replace one platform link

All commands accept --large-files <path> (default: the clone next to this one).
Commit and push largeFiles main before deploying the site.
"""

import argparse
from datetime import datetime
import filecmp
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / 'public/content/acoustics-index.json'
EN_INDEX = ROOT / 'public/content/en/acoustics-index.json'
UPDATES = ROOT / 'src/data/site-updates.json'
FOLDER = 'acoustics-media'
LABELS = ('知乎视频', '小红书视频笔记', '公众号视频')
LIMIT = 100 * 1000 * 1000  # GitHub refuses files over 100 MB


def fail(message):
    sys.exit('attach-acoustics-video: ' + message)


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def find(rows, work_id):
    row = next((r for r in rows if r.get('id') == work_id), None)
    if row is None:
        fail(f'网站索引里没有作品 {work_id}。')
    return row


def save_index(index):
    INDEX.write_text(json.dumps(index, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')


def media_folder(args):
    store = Path(args.large_files) if args.large_files else ROOT.parent / 'largeFiles'
    if not (store / 'README.md').is_file():
        fail(f'找不到 largeFiles 仓库：{store}。用 --large-files 指定。')
    return store.resolve() / FOLDER / args.work_id


def store(args):
    find(load(INDEX), args.work_id)
    if not args.video.is_file() or not args.cover.is_file():
        fail('找不到视频或封面文件。')
    if args.video.stat().st_size >= LIMIT:
        fail('视频超过 100 MB，GitHub 不接收。')
    if not shutil.which('ffmpeg'):
        fail('需要先安装 ffmpeg。')
    folder = media_folder(args)
    video, poster = folder / 'xiaohongshu.mp4', folder / 'xiaohongshu.webp'
    if video.exists() and not filecmp.cmp(args.video, video, shallow=False):
        fail(f'{video} 已有另一个视频，不覆盖。')
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(args.video, video)
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(args.cover),
                    '-frames:v', '1', '-c:v', 'libwebp', '-quality', '80', str(poster)], check=True)
    print(video)
    print(poster)


def attach(args):
    folder = media_folder(args)
    if not (folder / 'xiaohongshu.mp4').is_file():
        fail('largeFiles 里还没有这个视频，先运行 store。')
    index = load(INDEX)
    entry = find(index, args.work_id)
    web = f'/largeFiles/{FOLDER}/{args.work_id}/xiaohongshu'
    if entry.get('videoFile') not in (None, web + '.mp4'):
        fail(f'{args.work_id} 已挂了别的视频：{entry["videoFile"]}')
    translation = load(EN_INDEX).get(args.work_id)  # keyed by work ID
    if not translation:
        fail(f'英文索引里没有作品 {args.work_id}。')
    english = translation['title']
    updates = load(UPDATES)
    href = f'#/works?type=articles&item={args.work_id}'
    if not entry.get('links') and entry.get('url'):
        entry['links'] = [{'label': '原文', 'url': entry['url']}]
    entry['videoFile'], entry['videoPoster'] = web + '.mp4', web + '.webp'
    save_index(index)
    zh = f'《{entry["title"]}》上线视频版'
    if not any(u.get('zh') == zh for u in updates):
        updates.insert(0, {'at': datetime.now().astimezone().isoformat(timespec='seconds'), 'zh': zh,
                           'en': f'{english} now has a video edition', 'href': href})
        UPDATES.write_text(json.dumps(updates, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('已更新', args.work_id)


def link(args):
    if not args.url.startswith('https://'):
        fail('链接要以 https:// 开头。')
    index = load(INDEX)
    entry = find(index, args.work_id)
    links = entry.get('links') or ([{'label': '原文', 'url': entry['url']}] if entry.get('url') else [])
    entry['links'] = [r for r in links if r.get('label') != args.label] + [{'label': args.label, 'url': args.url}]
    save_index(index)
    print('已更新', args.work_id, args.label)


def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument('--large-files')
    common.add_argument('work_id')
    parser = argparse.ArgumentParser(description='把定时发布的视频挂到网站文章上。')
    sub = parser.add_subparsers(required=True)
    p = sub.add_parser('store', parents=[common])
    p.add_argument('video', type=Path)
    p.add_argument('--cover', type=Path, required=True)
    p.set_defaults(run=store)
    sub.add_parser('attach', parents=[common]).set_defaults(run=attach)
    p = sub.add_parser('link', parents=[common])
    p.add_argument('label', choices=LABELS)
    p.add_argument('url')
    p.set_defaults(run=link)
    args = parser.parse_args()
    args.run(args)


if __name__ == '__main__':
    main()
