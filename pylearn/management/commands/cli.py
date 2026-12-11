import random
import re

from django.core.management.base import BaseCommand

from pylearn.models import LearningRecord, Question

SESSION = 'cli'
MASTER_COUNT = 3   # 3 回続けて正解で習得済み
QUIZ_SIZE = 10
LEVEL_NAME = dict(Question.LEVEL_CHOICES)
QTYPE_NAME = dict(Question.QTYPE_CHOICES)
CAT_NAME = dict(Question.CATEGORY_CHOICES)


def clear():
    """画面をクリアしてカーソルを左上へ (ANSI エスケープ)"""
    print('\033[2J\033[H', end='', flush=True)


def pause(msg='[Enter]メニューに戻る'):
    return input(msg).strip()


def norm(s):
    """空白の違いを無視して比べるため、連続する空白を 1 つにまとめる"""
    return re.sub(r'\s+', ' ', s).strip()


def choose(title, options):
    """番号選択。options は [(値, 表示名)]。0 は「すべて」"""
    clear()
    print(f'--- {title} ---')
    print('  0. すべて')
    for i, (_, label) in enumerate(options, 1):
        print(f'  {i}. {label}')
    while True:
        s = input('番号> ').strip()
        if s in ('', '0'):
            return None
        if s.isdigit() and 1 <= int(s) <= len(options):
            return options[int(s) - 1][0]
        print('番号で選んでください')


class Command(BaseCommand):
    help = 'Python 学習 CLI'

    def handle(self, *args, **opts):
        menu = {'1': ('クイズ（未習得から出題）', lambda: self.quiz(review=False)),
                '2': ('復習（習得済みから出題）', lambda: self.quiz(review=True)),
                '3': ('進捗を見る', self.progress)}
        try:
            while True:
                clear()
                print('===== Python 学習 =====')
                for k, (label, _) in menu.items():
                    print(f'  {k}. {label}')
                print('  0. 終了')
                s = input('番号> ').strip()
                if s == '0':
                    break
                if s in menu:
                    menu[s][1]()
        except (KeyboardInterrupt, EOFError):
            print()
        print('おつかれさまでした')

    def filtered(self):
        qs = Question.objects.all()
        cat = choose('カテゴリ', Question.CATEGORY_CHOICES)
        if cat:
            qs = qs.filter(category=cat)
        level = choose('難易度', Question.LEVEL_CHOICES)
        if level:
            qs = qs.filter(level=level)
        src = choose('出典', Question.SOURCE_CHOICES)
        if src:
            qs = qs.filter(source=src)
        return qs

    def quiz(self, review):
        qs = self.filtered()
        mastered = LearningRecord.objects.filter(
            session_key=SESSION, is_mastered=True).values('question_id')
        qs = qs.filter(id__in=mastered) if review else qs.exclude(id__in=mastered)
        questions = list(qs)
        if not questions:
            clear()
            print('出題できる問題がありません')
            pause()
            return
        random.shuffle(questions)
        questions = questions[:QUIZ_SIZE]
        correct = answered = 0
        for n, q in enumerate(questions, 1):
            clear()
            print(f'--- 第 {n} / {len(questions)} 問 [{CAT_NAME[q.category]} / {LEVEL_NAME[q.level]}'
                  f' / {QTYPE_NAME[q.qtype]}] ---')
            print(q.question)
            ans = input('答え(q:中断)> ')
            if ans.strip() == 'q':
                break
            ok = norm(ans) == norm(q.answer)
            if ok:
                print('○ 正解！')
            else:
                print(f'正答: {q.answer}')
                ok = input('正解扱いにしますか？ (y/N)> ').strip().lower() == 'y'
                print('○ 正解扱い' if ok else '× 不正解')
            if q.explanation:
                print(f'解説: {q.explanation}')
            correct += ok
            answered += 1
            self.record(q, ok)
            if n < len(questions) and pause('[Enter]次の問題  q:中断> ') == 'q':
                break
        print(f'\n結果: {correct} / {answered} 問正解')
        pause()

    def record(self, q, ok):
        rec, _ = LearningRecord.objects.get_or_create(session_key=SESSION, question=q)
        if ok:
            rec.correct_count += 1
            if rec.correct_count >= MASTER_COUNT and not rec.is_mastered:
                rec.is_mastered = True
                print('★ 習得済みになりました')
        else:
            rec.correct_count = 0
            if rec.is_mastered:
                rec.is_mastered = False
                print('習得済みから外れました')
        rec.save()

    def progress(self):
        # 全角は表示幅 2 なので見出しは空白で手合わせ
        clear()
        print('カテゴリ    習得済み    学習中    未着手      合計')
        for cat, name in Question.CATEGORY_CHOICES:
            total = Question.objects.filter(category=cat).count()
            recs = LearningRecord.objects.filter(session_key=SESSION, question__category=cat)
            m = recs.filter(is_mastered=True).count()
            learning = recs.filter(is_mastered=False).count()
            pad = ' ' * (12 - sum(2 if ord(c) > 0xff else 1 for c in name))
            print(f'{name}{pad}{m:>10}{learning:>10}{total - m - learning:>10}{total:>10}')
        pause()
