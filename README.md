# GitHub TechRadar MVP

一个基于 `FastAPI + SQLite + SQLAlchemy + Jinja2` 的 GitHub 前沿技术发现工具。

![](./docs/image.png)

当前 MVP 支持：
- 抓取 GitHub 仓库
- 按研究方向分类展示
- 自动生成规则摘要
- 手动同步
- 定时刷新

覆盖方向：
- AI视频
- 大模型
- 多模态
- AI绘画
- Agent
- 具身智能

## 目录说明

```text
app/
  config.py               配置读取
  db/                     数据库初始化与会话
  models/                 SQLAlchemy 模型
  routers/                页面路由与 API 路由
  schemas/                Pydantic 输出结构
  seed/tracks.py          研究方向与搜索规则
  services/github_client.py  GitHub 请求封装
  services/classifier.py     规则分类
  services/summarizer.py     规则摘要
  services/sync_service.py   同步主流程
  services/scheduler.py      定时刷新
scripts/
  init_db.py              初始化数据库
  sync_once.py            手动执行一次同步
```

## 启动方式

1. 安装依赖

```bash
pip install -r requirements.txt
```

2. 配置环境变量

```bash
cp .env.example .env
```

建议至少配置：

```env
DATABASE_URL=sqlite:///./techradar.db
GITHUB_TOKEN=你的 GitHub Token
SYNC_INTERVAL_MINUTES=60
```

3. 初始化数据库

```bash
python3 scripts/init_db.py
```

4. 启动服务

```bash
uvicorn app.main:app --reload
```

打开：
- 页面首页：`http://127.0.0.1:8000/`
- API 文档：`http://127.0.0.1:8000/docs`

## 同步方式

### 方式 1：页面手动同步

首页点击“立即同步”按钮。

### 方式 2：脚本同步

```bash
python3 scripts/sync_once.py
```

### 方式 3：定时刷新

设置：

```env
SYNC_INTERVAL_MINUTES=60
```

应用启动后会按分钟间隔自动执行同步。

## 实现原则

- 优先同步代码，避免复杂异步模型
- 外部请求都带 timeout、异常处理和日志
- GitHub 字段读取做空值兼容
- README 抓取失败不会让整轮同步失败
- 数据写入采用先查后改的清晰 upsert 流程
- 页面模板优先保证信息清晰

## 说明

- 当前为 MVP，分类和摘要均为规则驱动
- SQLite 适合本地单机使用
- 定时任务适合单实例部署
- 如果未配置 `GITHUB_TOKEN`，仍可运行，但会更容易触发 GitHub 限流
