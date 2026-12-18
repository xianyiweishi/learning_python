"""出題カテゴリ (ライブラリ) の表示名と並び順。

ここにないカテゴリも DB にあれば出題できる (表示名はキーのまま)。
"""
LIBRARIES = [
    # キー, 表示名, 区分
    ('basic', '基礎文法', '基礎'),
    ('pathlib', 'pathlib', '標準'),
    ('os', 'os', '標準'),
    ('collections', 'collections', '標準'),
    ('itertools', 'itertools', '標準'),
    ('functools', 'functools', '標準'),
    ('re', 're (正規表現)', '標準'),
    ('datetime', 'datetime', '標準'),
    ('json', 'json', '標準'),
    ('csv', 'csv', '標準'),
    ('math', 'math', '標準'),
    ('random', 'random', '標準'),
    ('dataclasses', 'dataclasses', '標準'),
    ('typing', 'typing', '標準'),
    ('logging', 'logging', '標準'),
    ('argparse', 'argparse', '標準'),
    ('numpy', 'numpy', '外部'),
    ('linalg', 'numpy.linalg (線形代数)', '外部'),
    ('pandas', 'pandas', '外部'),
    ('matplotlib', 'matplotlib.pyplot', '外部'),
    ('sklearn', 'scikit-learn', '外部'),
    ('tensorflow', 'tensorflow', '外部'),
]
ORDER = {k: i for i, (k, _, _) in enumerate(LIBRARIES)}
NAME = {k: n for k, n, _ in LIBRARIES}


def display(key):
    return NAME.get(key, key)


def sort_keys(keys):
    return sorted(keys, key=lambda k: (ORDER.get(k, len(ORDER)), k))
