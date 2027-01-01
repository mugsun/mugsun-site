# mugsun-site

[官网与文档](https://mugsun.com/) | [在线演示](https://demo.mugsun.com) | [工程生成器](https://start.mugsun.com) | [Gitee 镜像](https://gitee.com/mugsun/mugsun-site)

[![Site CI](https://github.com/mugsun/mugsun-site/actions/workflows/site-ci.yml/badge.svg?branch=main)](https://github.com/mugsun/mugsun-site/actions/workflows/site-ci.yml)

`mugsun.com` 早期跳转入口归档仓库。官网与中英双语文档站现已正式上线于 <https://mugsun.com/>（源码维护在 [mugsun-docs](https://github.com/mugsun/mugsun-docs)），同时提供公网只读演示站 <https://demo.mugsun.com> 与在线工程生成器 <https://start.mugsun.com>。

> [!NOTE]
> 当前生产流量由 `mugsun-docs` 构建发布至 <https://mugsun.com/>。`docs.mugsun.com` 亦通过 301 重定向至 <https://mugsun.com/>。请勿为本归档仓库恢复 `CNAME` 或在 Pages 设置中绑定 `mugsun.com`。

## 里面有什么

| 文件 | 作用 |
| --- | --- |
| `index.html`、`404.html` | 历史入口与兜底页，移除路径开头的 `/mugsun-site/`，保留其余路径、查询参数与锚点。在官网域名下或禁用 JavaScript 时仅提供手动链接 |
| `.nojekyll` | 让 GitHub Pages 跳过 Jekyll，原样发布文件 |
| `scripts/check-workflows.py` | 检查工作流权限、触发方式与依赖固定版本 |
| `scripts/test-site.py` | 验证跳转、工作流策略与镜像日志脱敏 |

## 检查

分支推送和拉取请求会运行以下检查。

| 工作流 | 检查什么 |
| --- | --- |
| Site CI | 校验工作流权限、Action 提交 SHA 和容器镜像摘要，运行站点回归测试 |
| Security scan | 用 gitleaks 扫描全部提交历史里的密钥 |

本地检查需要 Python 3、Node.js 和 Bash，无需安装第三方库。

```bash
python3 scripts/check-workflows.py
python3 scripts/test-site.py
```

## 相关链接

- 官网与文档：<https://mugsun.com/>
- 在线只读演示：<https://demo.mugsun.com>
- 在线工程生成器：<https://start.mugsun.com>
- 组织镜像：[Gitee](https://gitee.com/mugsun) · [GitHub](https://github.com/mugsun)

## 参与贡献

提交前请读[贡献指南](https://github.com/mugsun/.github/blob/main/CONTRIBUTING.md)。安全问题请按 [SECURITY.md](https://github.com/mugsun/.github/blob/main/SECURITY.md) 私下报告，不要开公开 Issue。

## 许可

MIT，见 [LICENSE](./LICENSE)。
