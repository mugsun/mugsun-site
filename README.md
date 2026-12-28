# mugsun-site

[官网与文档](https://mugsun.com/) | [在线演示](https://demo.mugsun.com) | [工程生成器](https://start.mugsun.com) | [Gitee 镜像](https://gitee.com/mugsun/mugsun-site)

[![Site CI](https://github.com/mugsun/mugsun-site/actions/workflows/site-ci.yml/badge.svg?branch=main)](https://github.com/mugsun/mugsun-site/actions/workflows/site-ci.yml)

`mugsun.com` 早期跳转入口归档仓库。官网与中英双语文档站现已正式上线于 <https://mugsun.com/>（源码维护在 [mugsun-docs](https://github.com/mugsun/mugsun-docs)），同时提供公网只读演示站 <https://demo.mugsun.com> 与在线工程生成器 <https://start.mugsun.com>。

> [!NOTE]
> 当前生产流量由 `mugsun-docs` 构建发布至 <https://mugsun.com/>；`docs.mugsun.com` 亦通过 301 重定向至 <https://mugsun.com/>。本仓库保留作为 GitHub Pages 历史跳转配置与工作流基线。

## 里面有什么

| 文件 | 作用 |
| --- | --- |
| `index.html` | 历史入口页，跳转到文档站 |
| `404.html` | 历史兜底页，保留路径、查询参数与锚点跳转到文档站 |
| `CNAME` | GitHub Pages 自定义域名配置（`mugsun.com`） |
| `.nojekyll` | 让 GitHub Pages 跳过 Jekyll，原样发布文件 |
| `scripts/check-workflows.py` | CI 用的检查脚本 |

## 检查

每次推送会运行两个工作流：

| 工作流 | 检查什么 |
| --- | --- |
| Site CI | 工作流文件的权限是否只读，action 是否固定到完整的提交 SHA |
| Security scan | 用 gitleaks 扫描全部提交历史里的密钥 |

本地运行检查：

```bash
python3 scripts/check-workflows.py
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
