from pathlib import Path

import json
from django.core.management.base import BaseCommand

from pylearn.management.commands.add_question import register

DATA = Path(__file__).resolve().parents[2] / 'data' / 'sample_questions.json'


class Command(BaseCommand):
    help = 'サンプル問題を登録する (登録済みはスキップ)'

    def handle(self, *args, **opts):
        with open(DATA, encoding='utf-8') as f:
            register(json.load(f), 'sample', False, self.stdout.write)
