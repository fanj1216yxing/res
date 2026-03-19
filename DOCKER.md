# Docker 使用说明

这个项目已经整理为单容器部署模式：

- `FastAPI` 提供 `/api`
- 同一个进程直接托管 `frontend/dist`
- 数据库默认写入容器内 `/app/data/account_manager.db`
- 容器默认关闭本地 `Turnstile Solver` 自启动

## 直接构建运行

```bash
docker build -t any-auto-register .
docker run -d --name any-auto-register -p 8000:8000 -e AUTO_START_SOLVER=false -e DATA_DIR=/app/data -v ./data:/app/data any-auto-register
```

启动后访问：

```text
http://localhost:8000
```

健康检查：

```text
http://localhost:8000/healthz
```

## 使用 docker compose

```bash
docker compose up -d --build
```

## 环境变量

- `AUTO_START_SOLVER=false`
  容器内默认不自动启动本地浏览器 solver，避免额外浏览器依赖导致启动失败。

- `DATA_DIR=/app/data`
  SQLite 数据文件目录。默认数据库路径为 `/app/data/account_manager.db`。

- `DATABASE_URL`
  如需改用其他数据库连接串，可直接覆盖。设置后优先级高于 `DATA_DIR`。

## 说明

如果后续需要在容器内启用 Playwright 或 Camoufox 浏览器能力，需要额外安装系统依赖和浏览器二进制；当前镜像优先保证 Web UI 和常规 API 可以直接启动。
