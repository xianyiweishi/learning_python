from django.db import models


class Question(models.Model):
    LEVEL_CHOICES = [(1, '初級'), (2, '中級'), (3, '上級')]
    QTYPE_CHOICES = [
        ('output', '出力を答える'),
        ('fill', '空欄を埋める'),
        ('term', '用語・関数の意味'),
    ]
    SOURCE_CHOICES = [('sample', 'sample'), ('claude', 'claude')]

    # ライブラリ名 (表示名・並び順は libraries.py)。選択肢は固定しない
    category = models.CharField(max_length=30, db_index=True)
    topic = models.CharField(max_length=50, blank=True, default='')
    level = models.IntegerField(choices=LEVEL_CHOICES, default=1)
    qtype = models.CharField(max_length=10, choices=QTYPE_CHOICES)
    question = models.TextField()
    answer = models.TextField()
    explanation = models.TextField(blank=True, default='')
    source = models.CharField(max_length=10, choices=SOURCE_CHOICES, default='sample')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'[{self.category}/{self.qtype}] {self.question[:30]}'


class LearningRecord(models.Model):
    session_key = models.CharField(max_length=40, default='cli')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    correct_count = models.IntegerField(default=0)
    is_mastered = models.BooleanField(default=False)
    wrong_count = models.IntegerField(default=0)  # 間違えた回数の累計 (苦手モード用、リセットしない)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('session_key', 'question')
