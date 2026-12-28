"""Where the title videos of acoustics articles live: the acoustics-media-N repositories.

Each repository is its own GitHub Pages site at /acoustics-media-N/, so the videos do not count
against the website's 1 GB. manifest.json lists what a repository holds; a sparse clone is enough.
Only publish videos that are already public elsewhere or going live now: the repositories are public.
"""

import hashlib
import json
from pathlib import Path
import re
import shutil

NAME = 'xiaohongshu'
CAP = 800 * 1000 * 1000  # stay well below the 1 GB limit of a Pages site


class MediaError(Exception):
    pass


def repositories(root):
    found = []
    for folder in Path(root).iterdir():
        match = re.fullmatch(r'acoustics-media-(\d+)', folder.name)
        if match and (folder / 'manifest.json').is_file():
            found.append((int(match.group(1)), folder.resolve()))
    if not found:
        raise MediaError(f'{root} 里没有 acoustics-media-N 仓库的克隆。')
    return sorted(found)


def manifest(folder):
    return json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))


def used(data):
    return sum(f['bytes'] for files in data['videos'].values() for f in files.values())


def describe(path):
    content = path.read_bytes()
    return {'bytes': len(content), 'gitBlob': hashlib.sha1(b'blob %d\0' % len(content) + content).hexdigest(),
            'sha256': hashlib.sha256(content).hexdigest()}


def locate(root, work_id):
    """(number, folder) of the repository that already holds this work, or None."""
    return next(((n, f) for n, f in repositories(root) if work_id in manifest(f)['videos']), None)


def web_path(number, work_id):
    return f'/acoustics-media-{number}/{work_id}/{NAME}'


def put(root, work_id, video, poster, replace=False):
    """Copy a video and its WebP poster into a media repository; return (number, repository folder)."""
    new = {f'{NAME}.mp4': describe(video), f'{NAME}.webp': describe(poster)}
    found = locate(root, work_id)
    number, folder = found or repositories(root)[-1]
    data = manifest(folder)
    old = data['videos'].get(work_id)
    if old and old[f'{NAME}.mp4'] != new[f'{NAME}.mp4'] and not replace:
        raise MediaError(f'{folder.name} 里 {work_id} 已有另一个视频，不覆盖。')
    data['videos'][work_id] = new
    if used(data) > CAP:
        raise MediaError(f'{folder.name} 放不下了（超过 {CAP // 1000000} MB）。新建公开仓库 acoustics-media-{number + 1}，'
                         '从上一个复制 README.md、.nojekyll，放一个 {"videos":{}} 的 manifest.json，开启 Pages（main / root），'
                         f'克隆到 {root} 下，再运行一次。')
    target = folder / work_id
    target.mkdir(exist_ok=True)
    shutil.copyfile(video, target / f'{NAME}.mp4')
    shutil.copyfile(poster, target / f'{NAME}.webp')
    (folder / 'manifest.json').write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    return number, folder
