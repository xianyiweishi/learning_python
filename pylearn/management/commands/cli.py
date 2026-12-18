import random
import re

from django.core.management.base import BaseCommand

from pylearn.libraries import LIBRARIES, display, sort_keys
from pylearn.models import LearningRecord, Question

SESSION = 'cli'
MASTER_COUNT = 3   # 3 回続けて正解で習得済み
QUIZ_SIZE = 10     # 通常クイズの 1 回の問題数 (集中モードは全問)
LEVEL_NAME = dict(Question.LEVEL_CHOICES)
QTYPE_NAME = dict(Question.QTYPE_CHOICES)
GROUP = {k: g for k, _, g in LIBRARIES}
NAME_W = 26        # ライブラリ名の列幅 (表示幅)


def clear():
    """画面をクリアしてカーソルを左上へ (ANSI エスケープ)"""
    print('\033[2J\033[H', end='', flush=True)


def pause(msg='[Enter]メニューに戻る'):
    return input(msg).strip()


def norm(s):
    """空白の違いを無視して比べるため、連続する空白を 1 つにまとめる"""
    return re.sub(r'\s+', ' ', s).strip()


def width(s):
    """表示幅 (全角は 2)"""
    return sum(2 if ord(c) > 0xff else 1 for c in s)


def ljust(s, n):
    return s + ' ' * max(n - width(s), 0)


def choose(title, options, zero='すべて', header=''):
    """番号選択。options は [(値, 表示名)]。0 (zero の表示) を選ぶと None を返す"""
    clear()
    print(f'--- {title} ---')
    if header:
        print(header)
    for i, (_, label) in enumerate(options, 1):
        print(f'  {i:>2}. {label}')
    print(f'   0. {zero}')
    while True:
        s = input('番号> ').strip()
        if s in ('', '0'):
            return None
        if s.isdigit() and 1 <= int(s) <= len(options):
            return options[int(s) - 1][0]
        print('番号で選んでください')


def mastered_ids():
    return LearningRecord.objects.filter(session_key=SESSION, is_mastered=True).values('question_id')


def stats(qs):
    """(習得済み, 学習中, 未着手, 合計)"""
    total = qs.count()
    recs = LearningRecord.objects.filter(session_key=SESSION, question__in=qs)
    m = recs.filter(is_mastered=True).count()
    learning = recs.filter(is_mastered=False).count()
    return m, learning, total - m - learning, total


def categories():
    return sort_keys(Question.objects.values_list('category', flat=True).distinct())


class Command(BaseCommand):
    help = 'Python 学習 CLI'

    def handle(self, *args, **opts):
        menu = {'1': ('クイズ（未習得から 10 問）', lambda: self.quiz(review=False)),
                '2': ('復習（習得済みから 10 問）', lambda: self.quiz(review=True)),
                '3': ('ライブラリ集中', self.focus_select),
                '4': ('進捗を見る', self.progress)}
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

    # ---- 通常クイズ・復習
    def quiz(self, review):
        qs = Question.objects.all()
        cat = choose('カテゴリ', [(c, display(c)) for c in categories()])
        if cat:
            qs = qs.filter(category=cat)
        level = choose('難易度', Question.LEVEL_CHOICES)
        if level:
            qs = qs.filter(level=level)
        src = choose('出典', Question.SOURCE_CHOICES)
        if src:
            qs = qs.filter(source=src)
        qs = qs.filter(id__in=mastered_ids()) if review else qs.exclude(id__in=mastered_ids())
        questions = list(qs)
        random.shuffle(questions)
        self.run_quiz(questions[:QUIZ_SIZE])

    # ---- ライブラリ集中
    def focus_select(self):
        while True:
            options = []
            for c in categories():
                m, _, _, total = stats(Question.objects.filter(category=c))
                options.append((c, f'{ljust(display(c), NAME_W)} 習得 {m:>2} / {total:>2}'))
            cat = choose('ライブラリ集中（ライブラリを選ぶ）', options, zero='戻る')
            if cat is None:
                return
            self.focus(cat)

    def focus(self, cat):
        base = Question.objects.filter(category=cat)
        while True:
            m, learning, new, total = stats(base)
            lines = [f'習得 {m} / 学習中 {learning} / 未着手 {new}（全 {total} 問）', 'トピック別（習得/全問）:']
            # トピックは登録順 (= 学ぶ順) に並べる
            topics = list(dict.fromkeys(t or '(なし)' for t in base.order_by('id').values_list('topic', flat=True)))
            for t in topics:
                tm, _, _, tt = stats(base.filter(topic='' if t == '(なし)' else t))
                lines.append(f'  {ljust(t, 20)} {tm:>2} / {tt:>2}')
            mode = choose(f'ライブラリ集中: {display(cat)}', [
                ('all', '未習得を全部（シャッフル）'),
                ('topic', 'トピックを選んで出題'),
                ('weak', '苦手だけ（間違えた回数が多い順）'),
            ], zero='戻る', header='\n'.join(lines) + '\n')
            if mode is None:
                return
            if mode == 'all':
                questions = list(base.exclude(id__in=mastered_ids()))
                random.shuffle(questions)
            elif mode == 'topic':
                t = choose('トピック', [(t, t) for t in topics], zero='戻る')
                if t is None:
                    continue
                qs = base.filter(topic='' if t == '(なし)' else t)
                questions = list(qs.exclude(id__in=mastered_ids()))
                if not questions:   # 全部習得済みなら復習として全問
                    questions = list(qs)
                random.shuffle(questions)
            else:
                recs = (LearningRecord.objects
                        .filter(session_key=SESSION, question__category=cat, wrong_count__gt=0)
                        .select_related('question').order_by('-wrong_count'))
                questions = [r.question for r in recs]
            self.run_quiz(questions)

    # ---- 出題ループ (共通)
    def run_quiz(self, questions):
        if not questions:
            clear()
            print('出題できる問題がありません')
            pause()
            return
        correct = answered = 0
        for n, q in enumerate(questions, 1):
            # 記録は回答した時に作る (表示だけで作ると、中断した問題が「学習中」に数えられる)
            rec = (LearningRecord.objects.filter(session_key=SESSION, question=q).first()
                   or LearningRecord(session_key=SESSION, question=q))
            clear()
            label = ' / '.join(x for x in (display(q.category), q.topic, LEVEL_NAME[q.level],
                                           QTYPE_NAME[q.qtype]) if x)
            print(f'--- 第 {n} / {len(questions)} 問 [{label}]  '
                  f'連続正解 {rec.correct_count}/{MASTER_COUNT} ---')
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
            self.record(rec, ok)
            if n < len(questions) and pause('[Enter]次の問題  q:中断> ') == 'q':
                break
        print(f'\n結果: {correct} / {answered} 問正解')
        pause()

    def record(self, rec, ok):
        if ok:
            rec.correct_count += 1
            if rec.correct_count >= MASTER_COUNT and not rec.is_mastered:
                rec.is_mastered = True
                print('★ 習得済みになりました')
        else:
            rec.correct_count = 0
            rec.wrong_count += 1
            if rec.is_mastered:
                rec.is_mastered = False
                print('習得済みから外れました')
        rec.save()

    # ---- 進捗
    def progress(self):
        clear()
        print(f'{ljust("ライブラリ", NAME_W)}{"習得済み":>6}{"学習中":>7}{"未着手":>7}{"合計":>8}')
        group = None
        for c in categories():
            if GROUP.get(c, 'その他') != group:
                group = GROUP.get(c, 'その他')
                print(f'[{group}]')
            m, learning, new, total = stats(Question.objects.filter(category=c))
            print(f'{ljust(display(c), NAME_W)}{m:>10}{learning:>10}{new:>10}{total:>10}')
        pause()
