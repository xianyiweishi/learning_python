"""標準入力 (またはファイル) の JSON から問題を登録する。

形式: 問題オブジェクトの配列 (1 件ならオブジェクト単体でも可)
[
  {
    "category": "pathlib",           # ライブラリのキー (libraries.py 参照)
    "topic": "パス操作",              # ライブラリ内の分類 (省略可だが付ける)
    "level": 1,                      # 1=初級 2=中級 3=上級 (省略時 1)
    "qtype": "output|fill|term",
    "question": "print(1 + 2)",
    "answer": "3",
    "explanation": "解説 (省略可)"
  }
]
同じ category + question があればスキップ (--update で上書き。学習記録は残す)。
source は --source で指定 (既定 claude)。
"""
import json
import re
import sys

from django.core.management.base import BaseCommand, CommandError

from pylearn.libraries import NAME
from pylearn.models import Question

QTYPES = {q for q, _ in Question.QTYPE_CHOICES}


def register(items, source, update, log):
    added = updated = skipped = 0
    for i, it in enumerate(items, 1):
        cat, qtype = it.get('category'), it.get('qtype')
        q, a = (it.get('question') or '').strip('\n'), (it.get('answer') or '').strip()
        if not re.fullmatch(r'[a-z0-9_]+', cat or '') or qtype not in QTYPES or not q or not a:
            raise CommandError(f'{i} 件目の形式が不正です: {it}')
        level = int(it.get('level', 1))
        if level not in (1, 2, 3):
            raise CommandError(f'{i} 件目の level は 1〜3: {level}')
        if cat not in NAME:
            log(f'注意: {cat} は libraries.py にないカテゴリです (表示名はキーのまま)')
        fields = dict(level=level, qtype=qtype, answer=a, topic=it.get('topic', ''),
                      explanation=it.get('explanation', ''), source=source)
        obj = Question.objects.filter(category=cat, question=q).first()
        if obj is None:
            Question.objects.create(category=cat, question=q, **fields)
            added += 1
        elif update:
            for k, v in fields.items():
                setattr(obj, k, v)
            obj.save()
            updated += 1
        else:
            skipped += 1
    log(f'追加 {added} 件 / 上書き {updated} 件 / スキップ {skipped} 件')


class Command(BaseCommand):
    help = 'JSON から問題を登録する (形式はファイル冒頭の docstring 参照)'

    def add_arguments(self, parser):
        parser.add_argument('file', nargs='?', help='JSON ファイル (省略時は標準入力)')
        parser.add_argument('--source', default='claude', choices=['sample', 'claude'])
        parser.add_argument('--update', action='store_true', help='既存の問題を上書きする')

    def handle(self, *args, **opts):
        try:
            if opts['file']:
                with open(opts['file'], encoding='utf-8') as f:
                    data = json.load(f)
            else:
                data = json.load(sys.stdin)
        except json.JSONDecodeError as e:
            raise CommandError(f'JSON が読めません: {e}')
        if isinstance(data, dict):
            data = [data]
        register(data, opts['source'], opts['update'], self.stdout.write)
