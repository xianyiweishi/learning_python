import json
from pathlib import Path

from django.core.management.base import BaseCommand

from pylearn.management.commands.add_question import register

DATA_DIR = Path(__file__).resolve().parents[2] / 'data' / 'questions'


class Command(BaseCommand):
    help = 'data/questions/*.json のサンプル問題を登録する (登録済みはスキップ)'

    def add_arguments(self, parser):
        parser.add_argument('--update', action='store_true', help='登録済みの問題も上書きする')

    def handle(self, *args, **opts):
        for path in sorted(DATA_DIR.glob('*.json')):
            with open(path, encoding='utf-8') as f:
                self.stdout.write(f'{path.name}: ', ending='')
                register(json.load(f), 'sample', opts['update'], self.stdout.write)
