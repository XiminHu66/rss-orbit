# RSS Orbit

[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

可自托管的 RSS 和 Atom 阅读器。左栏选订阅源，中栏浏览标题，右栏读摘要。手机上点标题即可全屏阅读。

[打开在线演示](https://ximinhu66.github.io/rss-orbit/) · [手机截图](evidence/demo-390.png)

![订阅导航、文章列表和选中文章的摘要](evidence/demo-1920.png)

## 第一次阅读

1. 打开演示，在**订阅源**下选一个来源。手机上先点 ☰。
2. 点标题读摘要，再点预览底部的来源链接打开原站。公开演示使用固定日期的样例，刷新会重新载入同一份快照。
3. 点**收藏**，再用**已收藏**筛选找回文章。点**标为已读**更新阅读状态。搜索覆盖标题、摘要和来源；**今日热点**按时间列出过去 24 小时的条目。
4. 按 `/` 搜索，`j`、`k` 切换文章，`s` 切换收藏，`Esc` 收起预览。已读、收藏和主题保存在当前浏览器。

## 用 Docker 运行实时订阅

安装 Git 和带 Compose 的 Docker，启动 Docker，然后在终端运行以下命令。

```sh
git clone https://github.com/XiminHu66/rss-orbit.git
cd rss-orbit
docker compose up -d --build
```

打开 <http://localhost:8080>。三个默认源会分别完成首次抓取。选 **Rust Blog**，点开一条标题即可检查结果。若列表仍为空，到 <http://localhost:8080/api/feed> 查看抓取状态，用 `docker compose logs orbit` 查看服务日志。Compose 默认仅监听本机回环地址，供外网访问时请通过反向代理提供 HTTPS。

## 添加订阅源

编辑 [sources.json](sources.json) 中的数组，每个对象对应一个订阅。下面是仓库中已有的一项。新增时追加一个对象，使用唯一且稳定的 ID，填写公开的 HTTPS RSS 或 Atom 链接。

```json
{"id":"rust","name":"Rust Blog","category":"开发","url":"https://blog.rust-lang.org/feed.xml","enabled":true,"interval":3600}
```

侧栏显示名称和分类。`interval` 以秒为单位，3600 表示每小时。将 `enabled` 设为 `false` 可暂停该源。保存后执行以下命令，再刷新网页。抓取失败会延迟重试，并保留上次成功的文章，每源最多 100 条。

```sh
python -m json.tool sources.json
docker compose up -d --force-recreate orbit
```

## 备份、恢复与更新

在仓库目录的 POSIX shell 中执行，两个备份文件一起保存。数据库保存服务端订阅缓存，收藏和已读记录保存在各自的浏览器。

```sh
cp sources.json sources.backup.json
docker compose stop orbit
docker compose cp orbit:/app/data/orbit.sqlite ./orbit-backup.sqlite
docker compose start orbit
```

恢复会覆盖目标数据。先备份要保留的当前数据，再将备份文件放到目标仓库目录运行以下命令。

```sh
docker compose stop orbit
cp sources.backup.json sources.json
docker compose run --rm --no-deps -T orbit sh -c 'cat > data/orbit.sqlite' < orbit-backup.sqlite
docker compose up -d --force-recreate orbit
```

升级前备份数据和自定义订阅配置，再运行 `git pull --ff-only` 和 `docker compose up -d --build`。打开一篇文章确认恢复正常。

## 源码运行与测试

准备 Python 3.11+、curl 8.4+，在仓库目录运行 `python orbit.py` 即可在 8080 端口提供订阅服务，此方式监听所有网络接口。要构建和测试静态演示，在 Python 虚拟环境中运行以下命令。

```sh
python -m unittest -v
python build.py dist
python -m pip install playwright
python -m playwright install chromium
python browser_test.py dist
```

[更新记录](CHANGELOG.md) · [Apache 2.0 许可证](LICENSE) · [第三方声明](NOTICE.md)
