# RSS Orbit

[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

A self-hosted RSS and Atom reader. Pick a feed on the left, scan headlines in the middle and open a summary on the right. On a phone, tap a headline for a full-screen preview. The interface is in Chinese.

[Try the reader](https://ximinhu66.github.io/rss-orbit/) · [Mobile screenshot](evidence/demo-390.png)

![Feed navigation, headlines and the selected article](evidence/demo-1920.png)

## Read your first article

1. Open the demo and select a feed under **订阅源**. On a phone, open the ☰ menu first.
2. Select a headline to read its summary. Use the source link at the bottom of the preview to visit the publisher. The public demo contains dated sample stories; refreshing reloads that snapshot.
3. Choose **收藏** to save an item, then filter with **已收藏**. Use **标为已读** to update its read state. Search matches titles, summaries and source names. **今日热点** lists the past 24 hours in time order.
4. Press `/` to search, `j` or `k` to move between articles, `s` to toggle a favorite and `Esc` to close the preview. Read state, favorites and theme are saved in this browser.

## Run a live reader with Docker

Install Git and Docker with Compose, start Docker, then run these commands in a terminal.

```sh
git clone https://github.com/XiminHu66/rss-orbit.git
cd rss-orbit
docker compose up -d --build
```

Open <http://localhost:8080>. The three starter feeds populate independently. Select **Rust Blog** and open a headline to check the first fetch. If it is still empty, check the feed status at <http://localhost:8080/api/feed> and the service output with `docker compose logs orbit`. Compose publishes on the loopback interface. For remote HTTPS access, put a reverse proxy in front of the service.

## Add a subscription

Edit the JSON array in [sources.json](sources.json). Each object is one subscription. This working entry is already included. To add another, append an object with a unique, stable ID and its public HTTPS RSS or Atom URL.

```json
{"id":"rust","name":"Rust Blog","category":"开发","url":"https://blog.rust-lang.org/feed.xml","enabled":true,"interval":3600}
```

The sidebar shows the name and category. The interval is in seconds (3600 = hourly). Set `enabled` to `false` to pause a feed. After saving, run the following and reload the page. Failed requests retry with backoff and preserve the last successful articles, up to 100 per feed.

```sh
python -m json.tool sources.json
docker compose up -d --force-recreate orbit
```

## Back up, restore and update

In a POSIX shell, run this from the repository. Keep the two backup files together. The database contains the server feed cache. Favorites and read state belong to each browser.

```sh
cp sources.json sources.backup.json
docker compose stop orbit
docker compose cp orbit:/app/data/orbit.sqlite ./orbit-backup.sqlite
docker compose start orbit
```

To restore, first back up any current data you want to keep. From the target checkout run the following with the saved files.

```sh
docker compose stop orbit
cp sources.backup.json sources.json
docker compose run --rm --no-deps -T orbit sh -c 'cat > data/orbit.sqlite' < orbit-backup.sqlite
docker compose up -d --force-recreate orbit
```

To update, back up first, run `git pull --ff-only` and `docker compose up -d --build`, then check an article. Keep a copy of custom source settings before pulling.

## Run from source and test

With Python 3.11+ and curl 8.4+, run `python orbit.py` in the checkout to serve live feeds on port 8080. This mode listens on all interfaces. To build and test the static demo instead, run the following with Python in a virtual environment.

```sh
python -m unittest -v
python build.py dist
python -m pip install playwright
python -m playwright install chromium
python browser_test.py dist
```

[Release notes](CHANGELOG.md) · [Apache License 2.0](LICENSE) · [Third-party notices](NOTICE.md)
