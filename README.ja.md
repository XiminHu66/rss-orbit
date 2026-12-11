# RSS Orbit

[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

セルフホストできる RSS・Atom リーダーです。左で購読先を選び、中央で見出しを一覧し、右で概要を読めます。スマートフォンでは見出しをタップすると概要が全画面で開きます。画面の表記は中国語です。

[デモを開く](https://ximinhu66.github.io/rss-orbit/) · [スマートフォンの画面](evidence/demo-390.png)

![購読先、記事一覧、選択した記事の概要](evidence/demo-1920.png)

## 最初の記事を読む

1. デモを開き、**订阅源** から購読先を選びます。スマートフォンでは先に ☰ を開きます。
2. 見出しを選ぶと概要が表示されます。プレビュー下部のリンクから配信元に移動できます。公開デモは日付を固定したサンプルで、更新しても同じ内容を読み込みます。
3. **收藏** で保存し、**已收藏** で保存済みの記事を絞り込みます。**标为已读** で既読にできます。検索対象は見出し、概要、配信元です。**今日热点** には直近24時間の記事が新着順に並びます。
4. `/` で検索、`j`・`k` で記事の移動、`s` でお気に入りの切り替え、`Esc` でプレビューを閉じます。既読、お気に入り、テーマはブラウザーごとに保存されます。

## Docker で実際のフィードを読む

Git と Docker Compose が使える環境で Docker を起動し、ターミナルから実行します。

```sh
git clone https://github.com/XiminHu66/rss-orbit.git
cd rss-orbit
docker compose up -d --build
```

<http://localhost:8080> を開きます。初期設定の3件のフィードは個別に取得されます。**Rust Blog** を選び、見出しを開いて取得結果を確認してください。空のままなら <http://localhost:8080/api/feed> で状態を確認し、`docker compose logs orbit` でログを参照します。Compose の公開先はループバックです。外部からアクセスする場合はリバースプロキシで HTTPS を設定します。

## 購読先を追加する

[sources.json](sources.json) の配列には購読先ごとに1つのオブジェクトがあります。下は登録済みの設定例です。追加するときは固有の ID を割り当て、公開 HTTPS の RSS または Atom URL を指定します。登録後は ID を維持してください。

```json
{"id":"rust","name":"Rust Blog","category":"开发","url":"https://blog.rust-lang.org/feed.xml","enabled":true,"interval":3600}
```

サイドバーには名前とカテゴリーが表示されます。取得間隔の単位は秒で、3600 は1時間です。`enabled` を `false` にすると取得を休止します。保存後に以下を実行し、ページを再読み込みします。取得に失敗すると間隔を空けて再試行し、前回取得した記事を各フィード最大100件まで保持します。

```sh
python -m json.tool sources.json
docker compose up -d --force-recreate orbit
```

## バックアップ・復元・更新

リポジトリのディレクトリで POSIX シェルから実行し、2つのバックアップファイルを一緒に保管します。データベースには配信キャッシュが入ります。お気に入りと既読は各ブラウザーに保存されます。

```sh
cp sources.json sources.backup.json
docker compose stop orbit
docker compose cp orbit:/app/data/orbit.sqlite ./orbit-backup.sqlite
docker compose start orbit
```

復元すると対象のデータを上書きします。残したい現行データを先に退避し、復元先のリポジトリにバックアップを置いて実行します。

```sh
docker compose stop orbit
cp sources.backup.json sources.json
docker compose run --rm --no-deps -T orbit sh -c 'cat > data/orbit.sqlite' < orbit-backup.sqlite
docker compose up -d --force-recreate orbit
```

更新前にデータと購読設定を退避します。`git pull --ff-only` と `docker compose up -d --build` を実行し、記事を開いて確認します。

## ソースからの起動とテスト

Python 3.11 以上と curl 8.4 以上を用意し、リポジトリで `python orbit.py` を実行すると、ポート8080の全インターフェースで購読サービスが起動します。静的デモをビルドしてテストする場合は、Python の仮想環境で以下を実行します。

```sh
python -m unittest -v
python build.py dist
python -m pip install playwright
python -m playwright install chromium
python browser_test.py dist
```

[変更履歴](CHANGELOG.md) · [Apache License 2.0](LICENSE) · [第三者の権利表記](NOTICE.md)
