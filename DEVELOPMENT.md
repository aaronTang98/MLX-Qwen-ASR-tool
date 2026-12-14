# 开发与发布

面向维护者与贡献者。用户文档见 [README](README.md)、[使用指南](quickStart.md)、[故障排查](troubleshooting.md) 与 [隐私说明](PRIVACY.md)；本文档只讲开发与流程。

## 环境

- macOS 14+、Apple Silicon（arm64）、Python 3.12。
- 生产依赖：`requirements.txt`（版本锁定）；开发依赖：`requirements-dev.txt`。

## 本地开发

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m webui.server
```

WebUI 仅监听 `http://127.0.0.1:8000`。配置优先级为：内置默认值 < `config.json` < `MLXASR_*` 环境变量。复制 `config.example.json` 为 `config.json` 即可修改；配置层禁止非回环监听地址。

## 测试与门禁

```bash
python -m pytest -q
for file in *.sh; do bash -n "$file"; done
```

CI 在 `macos-14` 上运行 Python 语法检查、Shell 语法检查、隐私哨兵（禁止提交音频/转写文件）和全部测试。PR 必须全部通过才可合并。测试使用合成数据，禁止使用真实录音。

新增功能若涉及「写文件、发网络、记日志、持久化」，必须同步更新 `PRIVACY.md` 与对应隐私回归测试。

## 架构约束

- 入口层：上游 CLI + WebUI，共享配置与错误模型。
- 引擎适配层：`webui/engine.py` 隔离上游 CLI 契约，不使用 shell，结果只走 stdout。
- 任务与文件层：上传写入 0700 临时目录，引擎在该目录运行，成功/失败都清理。
- 可观测性：结构化日志只记录元数据，禁止记录转写正文或用户路径。

## 版本与发布

- 采用语义化版本（SemVer），使用 Git tag，维护 CHANGELOG。
- `main` 为保护分支，功能与修复通过 PR 合并，禁止直接提交。
- 发布候选版本必须通过以下**隐私门禁**：
  1. Git 全历史无真实音频/转写文件。
  2. 转写后安装目录无新增文件。
  3. 日志抽样不含转写正文或用户路径。
  4. 断网环境可完成转写。
  5. 网络监控仅在安装阶段出现白名单域名。
- 若因隐私事件重写历史，维护者需先协调协作者，再执行 `git push --force-with-lease`，并通知所有人重新克隆。

## 文档维护

用户可见的产品说明只保留五份：README、使用指南、故障排查、隐私说明、开发与发布。新增内容先判断归属，避免把同一信息写进多份文档；修改实现时同步更新对应文档。
