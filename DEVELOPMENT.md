# 开发与发布

## 环境

- macOS 14+、Apple Silicon（arm64）、Python 3.12。
- 生产依赖见 `requirements.txt`（已锁定版本）；开发依赖见 `requirements-dev.txt`。

## 本地开发

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m webui.server
```

WebUI 仅监听 `http://127.0.0.1:8000`。配置优先级为：内置默认值 < `config.json` < `MLXASR_*` 环境变量；复制 `config.example.json` 为 `config.json` 即可修改。禁止通过配置把服务绑定到非回环地址。

## 测试与门禁

```bash
python -m pytest -q
for file in *.sh; do bash -n "$file"; done
```

CI 在 `macos-14` 上运行，包含 Python 语法检查、Shell 语法检查、隐私哨兵（禁止提交音频/转写文件）和全部测试。PR 必须全部通过才可合并。测试使用合成数据，禁止使用真实录音。

新增功能若涉及「写文件、发网络、记日志、持久化」，必须同步更新 `PRIVACY.md` 和对应隐私回归测试。

## 版本与发布

- 采用语义化版本（SemVer），使用真实 Git tag，维护 CHANGELOG。
- `main` 为保护分支，功能/修复通过 PR 合并，禁止直接提交。
- 发布候选版本必须完成 `PRIVACY.md` 中的五项隐私检查，并打 tag。
- 历史清理后若需同步远端，由维护者协调协作者后执行 `git push --force-with-lease`，再通知所有人重新克隆。

## 架构约束

- 入口层：CLI 上游包 + WebUI；两者共享同一份配置与错误模型。
- 引擎适配层：`webui/engine.py` 隔离上游 CLI 契约，不使用 shell，结果只走 stdout。
- 任务与文件层：上传写入 0700 临时目录，引擎在该目录运行，成功/失败都清理。
- 可观测性：结构化日志只记录元数据，禁止记录正文或用户路径。
