"""問題の正答を実際に実行して確かめる。

- output: コードを実行し、出力 (空白の違いは無視) が answer と一致するか
- fill:   ____ に answer を入れて、エラーなく実行できるか
- term:   実行できないので対象外
1 問ずつ別プロセス・一時ディレクトリで実行する (ファイルを作る問題があるため)。
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from pylearn.models import Question


def run(code):
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run([sys.executable, '-c', code], cwd=d, capture_output=True,
                           text=True, timeout=120)
    return r.returncode, ' '.join(r.stdout.split()), r.stderr.strip().splitlines()[-1:] or ['']


def check(items, log):
    ng = 0
    for q in items:
        if q['qtype'] == 'term':
            continue
        code = q['question'].replace('____', q['answer'])
        rc, out, err = run(code)
        head = q['question'].splitlines()[-1][:50]
        if rc != 0:
            ng += 1
            log(f"NG  [{q['category']}] {head}\n    エラー: {err[0]}")
        elif q['qtype'] == 'output' and out != ' '.join(q['answer'].split()):
            ng += 1
            log(f"NG  [{q['category']}] {head}\n    出力: {out!r}  正答: {q['answer']!r}")
    return ng


class Command(BaseCommand):
    help = '問題の正答を実行して確かめる (JSON ファイル / 標準入力 / --category で DB から)'

    def add_arguments(self, parser):
        parser.add_argument('files', nargs='*', help='JSON ファイル。- で標準入力')
        parser.add_argument('--category', help='DB に登録済みの問題をカテゴリで指定 (all で全部)')

    def handle(self, *args, **opts):
        items = []
        for f in opts['files']:
            data = json.load(sys.stdin if f == '-' else open(f, encoding='utf-8'))
            items += [data] if isinstance(data, dict) else data
        if opts['category']:
            qs = Question.objects.all()
            if opts['category'] != 'all':
                qs = qs.filter(category=opts['category'])
            items += list(qs.values('category', 'qtype', 'question', 'answer'))
        if not items:
            raise CommandError('確かめる問題がありません')
        n = sum(q['qtype'] != 'term' for q in items)
        ng = check(items, self.stdout.write)
        self.stdout.write(f'検証 {n} 問 (用語問題 {len(items) - n} 問は対象外) / NG {ng} 問')
        if ng:
            raise CommandError('NG があります')
