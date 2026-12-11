# Python 学習 CLI アプリ (learning_python)

## プロジェクト概要
Python（基礎文法 + numpy / pandas / tensorflow）を一問一答で学ぶ、**自分専用の CLI 学習アプリ**。
構成は english アプリ (`~/docker/english`) にそろえる。

## 技術スタック
| 項目 | 技術 |
|---|---|
| 言語 | Python 3.11 |
| フレームワーク | Django 4.2（ORM・管理コマンドだけ使う。Web 画面は作らない） |
| DB | MySQL 8.0 |
| 学習対象ライブラリ | numpy, pandas, tensorflow (CPU 版) |
| 実行環境 | Docker Compose |

## Dockerコンテナ
| コンテナ名 | ポート | 用途 |
|---|---|---|
| pylearn-app | (公開なし) | CLI・管理コマンドの実行用。`sleep infinity` で常駐させる |
| pylearn-mysql | 3323:3306 | MySQL |

- compose のサブネット: 指定しない。/etc/docker/daemon.json の default-address-pools (192.168.208.0/20) から自動で割り当てる (2026-12-10)
- ⚠ DOCKER-USER チェーンで許可 IP 以外は DROP になる（グローバル CLAUDE.md 参照）。3323 も許可 IP 3 台からしか接続できない

## 秘密情報 (.env)
- DB パスワード・DJANGO_SECRET_KEY は `.env`（git 管理外、権限 600）に置く。雛形は `.env.example`
- パスワードに `$` を使わない（compose が変数として展開してしまうため）

## アクセス
- CLI: `docker exec -it pylearn-app python manage.py cli`（エイリアス `pyl`、~/.bashrc に定義済み）

## 主要機能（CLI メニュー）
### 1. 一問一答クイズ
- **カテゴリ**: 基礎文法 / numpy / pandas / tensorflow
- **難易度**: 初級・中級・上級
- **出題形式**:
  - `output`: コードを見て出力を答える
  - `fill`: コードの空欄（`____`）を埋める
  - `term`: 用語・関数の意味を答える
- 1 回 10 問。カテゴリ・難易度・出典(sample/claude)で絞り込める。`q` で中断
- **判定**: 空白の違いを無視して完全一致なら正解。一致しないときは正答を表示し、自分で判定する（y で正解扱い）。english と同じ方式

### 2. 学習履歴・進捗管理
- 3 回続けて正解すると「習得済み」。間違えるとカウントは 0 に戻る
- 進捗表示: カテゴリ別に 習得済み / 学習中 / 未着手 の件数
- 復習モード: 習得済みの問題だけを出す。間違えると未習得に戻る

### 3. 解説表示
- 回答後に解説（explanation）を表示する

## DBモデル
- `Question`: category, level, qtype(output/fill/term), question(コード含む), answer, explanation, source(sample/claude)
- `LearningRecord`: session_key, question(FK), correct_count, is_mastered

## 管理コマンド
- `cli` — 学習メニュー
- `add_question` — 標準入力の JSON から問題を登録する（重複はスキップ、`--update` で上書き）。Claude が作った問題は source=claude で登録
- `load_sample_data` — `pylearn/data/sample_questions.json`（4 カテゴリ × 5 問）を登録する。コンテナ起動時に entrypoint から自動で実行（登録済みはスキップ）
- 例: `echo '<JSON>' | docker exec -i pylearn-app python manage.py add_question`

## 注意
- tensorflow はイメージが大きい（数 GB）。ビルドに時間がかかる
- 問題の答えを確かめるときは、コンテナ内で実際にコードを実行して確認する

## ディレクトリ構成
```
learning_python/
├── config/settings.py      # Django 設定（ORM 用の最小構成）
├── pylearn/
│   ├── models.py           # Question / LearningRecord
│   ├── data/sample_questions.json
│   └── management/commands/  # cli / add_question / load_sample_data
├── Dockerfile / docker-compose.yml / entrypoint.sh
└── .env (600, git 管理外) / .env.example
```

## 運用メモ
- モデルを変えたら: `docker exec pylearn-app python manage.py makemigrations pylearn`（次回起動時に migrate される）
- requirements.txt を変えたら: `docker compose build && docker compose up -d`
- イメージは約 2.9GB (tensorflow-cpu)。コンテナ起動時に oneDNN のログが出るが無害
