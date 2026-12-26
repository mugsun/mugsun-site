# AGENTS.md — mugsun-site

本仓库用于维护 `mugsun.com` 静态跳转入口（重定向至 `https://docs.mugsun.com/`）。

## 开发与合入约定

- 修改页面或工作流后，确认 `Site CI` 与 `Security scan` 均通过再合入 `main`。
- 推送 `main` 时不 force-push，不改写已推送历史。
- 修改 `.github/` 下的工作流与权限配置前须完成安全复核，保持最小权限与固定 SHA 引用。
- 工作流默认按分支与提交 SHA 分组并发控制，`main` 与定时任务不互相取消。
