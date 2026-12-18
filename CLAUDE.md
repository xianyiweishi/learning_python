# Python 学習 CLI アプリ (learning_python)

## プロジェクト概要
Python（基礎文法 + numpy / pandas / tensorflow）を一問一答で学ぶ、**自分専用の CLI 学習アプリ**。
構成は english アプリ (`~/docker/english`) にそろえる。

## 技術スタック
| 項目 | 技術 |
|---|---|
| 言語 | Python 3.11 |
| フレームワーク | Django 4.2（ORM・管理コマンドのみ。Web 画面なし） |
| DB | MySQL 8.0 |
| 学習対象ライブラリ | 標準ライブラリ 15 種 + numpy, numpy.linalg (線形代数、独立カテゴリ `linalg`), pandas, matplotlib, scikit-learn, tensorflow (CPU 版)。一覧と表示名・並び順は `pylearn/libraries.py` |
| 実行環境 | Docker Compose |

## Dockerコンテナ
| コンテナ名 | ポート | 用途 |
|---|---|---|
| pylearn-app | (公開なし) | CLI・管理コマンドの実行用。`sleep infinity` で常駐させる |
| pylearn-mysql | 3323:3306 | MySQL |

- compose のサブネット: 指定しない。/etc/docker/daemon.json の default-address-pools (192.168.208.0/20) から自動で割り当てる

## 秘密情報 (.env)
- DB パスワード・DJANGO_SECRET_KEY は `.env`（git 管理外、権限 600）に置く。雛形は `.env.example`
- パスワードに `$` を使わない（compose が変数として展開してしまうため）

## アクセス
- CLI: `docker exec -it pylearn-app python manage.py cli`（エイリアス `pyl`、~/.bashrc に定義済み）

## 主要機能（CLI メニュー）
- **問題**: カテゴリ (= ライブラリ。固定の選択肢なし、DB の値からメニューを作る) / トピック / 難易度 (初級・中級・上級) / 形式 (`output` 出力を答える・`fill` 空欄 `____` を埋める・`term` 用語)
- **判定**: 空白の違いを無視して一致なら正解。不一致なら正答を表示して自己判定 (y で正解)。回答後に解説を表示し Enter 待ち。画面は切り替えのたびにクリア
- **1・2 クイズ / 復習**: 未習得 / 習得済みから 10 問。カテゴリ・難易度・出典で絞り込み。`q` で中断
- **3 ライブラリ集中**: 全体とトピック別 (登録順) の習得数を表示。未習得を全部 / トピック指定 (全部習得済みなら全問) / 苦手だけ (`wrong_count` 降順)
- **4 進捗**: 基礎 / 標準 / 外部 に分けてライブラリ別に 習得済み / 学習中 / 未着手
- **習得**: 3 回連続正解で習得済み。誤答で連続数は 0、習得済みなら外れる。記録は回答時に作る (中断した問題は未着手のまま)

## DBモデル
- `Question`: category, topic, level, qtype(output/fill/term), question(コード含む), answer, explanation, source(sample/claude)
- `LearningRecord`: session_key, question(FK), correct_count (連続正解、誤答で 0), is_mastered, wrong_count (誤答の累計、リセットしない)

## 管理コマンド
- `cli` — 学習メニュー
- `add_question` — 標準入力の JSON から問題を登録する（重複はスキップ、`--update` で上書き）。Claude が作った問題は source=claude で登録
- `load_sample_data` — `pylearn/data/questions/<ライブラリ>.json` (サンプル問題) を全部登録する。コンテナ起動時に entrypoint から自動で実行 (登録済みはスキップ、`--update` で上書き)
- `check_questions [file ...|-] [--category <key>|all]` — 正答を実行して確かめる (output は出力一致、fill はエラーなく動くか。term は対象外)
- `/py-q <ライブラリ> [難易度] [問題数] [トピック]` (プロジェクトのカスタムコマンド `.claude/commands/py-q.md`): Claude が問題を作り → `check_questions` で検証 → `add_question` で登録 (source=claude)

## 運用メモ
- モデル変更後: `docker exec pylearn-app python manage.py makemigrations pylearn`（次回起動時に migrate される）
- requirements.txt 変更後: `docker compose build && docker compose up -d`
- イメージは約 3.3GB (tensorflow-cpu ほか、ビルドは数分)。matplotlib は `MPLBACKEND=Agg` (画面なし)。コンテナ起動時に oneDNN のログが出るが無害
