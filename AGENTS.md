# AGENTS.md — mugsun-site

本仓库是早期 GitHub Pages 跳转入口的归档，仅保留历史跳转页与工作流基线。
官网与文档由 `mugsun-docs` 发布到 `https://mugsun.com/`。请勿恢复 `CNAME`、将该域名绑定到本仓库或用本仓库覆盖生产站点。

## 开发与合入约定

- 修改页面或工作流后，确认 `Site CI` 与 `Security scan` 均通过再合入 `main`。
- 推送 `main` 时不 force-push，不改写已推送历史。
- 修改 `.github/` 下的工作流与权限配置前须完成安全复核，保持最小权限与固定 SHA 引用。
- 工作流默认按分支与提交 SHA 分组并发控制，`main` 与定时任务不互相取消。
