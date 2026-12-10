# RSS Orbit
[在线体验](https://ximinhu66.github.io/rss-orbit/) · [自托管](#自托管)

中文短讯阅读台。选来源、按关键词筛选、点标题在右侧预览摘要（手机上全屏阅读），再去原站阅读全文。今日热点显示过去 24 小时发布的条目，按发布时间倒序。缺日期的条目排在常看列表末尾。侧栏可按分类、订阅源、未读或今日热点筛选。收藏、已读状态和主题保存在当前浏览器。公开 Demo 采用固定日期的原创样例。刷新按钮会重新载入这份快照。

## 自托管
```bash
git clone https://github.com/XiminHu66/rss-orbit.git
cd rss-orbit
docker compose up -d --build
```
打开 http://localhost:8080 。首次抓取逐源完成。也可安装 Python 3.11+、curl 8.4+ 后运行 `python orbit.py`。Python 方式默认监听全部接口；Compose 默认仅在回环地址发布。互联网部署请在反向代理终止 HTTPS。

管理员编辑 sources.json，重启服务即可生效。每条配置含稳定 ID、显示名、分类、HTTPS URL、启用状态和以秒为单位的刷新间隔。条目先按同源 ID 去重，再回退到规范化链接，每源保留 100 条。最近抓取、最近成功和发布时间分别存储。手动刷新限频，失败退避，保留最后成功快照。网络出站默认解析和校验地址并固定连接 IP；每次重定向重新验证。有受控出站代理的部署可显式设置 ORBIT_TRUSTED_PROXY，该代理必须拦截私网目标，代理模式仅允许同源重定向。

## 备份与恢复
Compose 使用命名卷 orbit-cache。先备份 sources.json，再执行：
```bash
docker compose stop orbit
docker compose cp orbit:/app/data/orbit.sqlite ./orbit-backup.sqlite
docker compose start orbit
```
恢复时停止服务，把备份复制回同一路径，确认数据文件对容器用户 orbit 可写，恢复 sources.json 并启动。回退前先备份，再检出已验证版本，运行 `docker compose up -d --build`。首次发行需保留自己的上一部署副本。

## 测试与 Pages
```bash
python -m unittest -v
python build.py dist
python -m pip install playwright
python -m playwright install chromium
python browser_test.py dist
```
Pages Source 设为 GitHub Actions。推送 main 构建测试后部署，标签 v1.0.0 触发发行。链接使用相对资源路径和 hash 视图，可直接复制来源页。依赖和数据来源见 NOTICE.md；运行证据见 evidence。
