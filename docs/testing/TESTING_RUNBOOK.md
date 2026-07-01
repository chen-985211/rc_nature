# 测试运行手册

当前项目尚未创建 Python 包配置和依赖文件。以下命令是第一版 FastAPI + pytest 技术栈的预期运行方式，正式初始化 `pyproject.toml` 后需要同步更新。

## 命令清单

| 目的 | 预期命令 | 当前状态 |
| --- | --- | --- |
| 安装依赖 | `python -m pip install -e ".[dev]"` | 待创建 `pyproject.toml` |
| 安装 pre-commit hooks | `pre-commit install` | 待添加 pre-commit 和 `.pre-commit-config.yaml` |
| 运行 pre-commit 全量检查 | `pre-commit run --all-files` | 待添加 pre-commit 和 `.pre-commit-config.yaml` |
| 运行全部测试 | `python -m pytest` | 待添加 pytest |
| 运行 unit tests | `python -m pytest tests/unit` | 待添加 pytest |
| 运行 integration tests | `python -m pytest tests/integration` | 待添加 pytest |
| 运行 contract tests | `python -m pytest tests/contract` | 待添加 pytest |
| 覆盖率 | `python -m pytest --cov=notification_service` | 待添加 pytest-cov |
| lint | `python -m ruff check .` | 待添加 ruff |
| format check | `python -m ruff format --check .` | 待添加 ruff |
| type check | `python -m mypy src` | 待添加 mypy |

## Pre-commit 质量门

pre-commit 是本项目代码修改后的统一验证入口。后续创建 `.pre-commit-config.yaml` 时，必须至少包含：

- `ruff check .`
- `ruff format --check .`
- `mypy src`
- `pytest`

MVP 阶段项目规模较小，pre-commit 默认运行全部 pytest 测试。后续如果测试套件变慢，可以把 pre-commit 中的测试调整为 unit tests，同时让 CI 运行完整测试，但必须在本文档中说明分层原因。

AI 每次修改代码后必须运行：

```sh
pre-commit run --all-files
```

如果 pre-commit 尚未配置，第一次代码实现任务必须同时创建配置文件，或在最终说明中解释为什么本次无法配置。

## TDD 本地循环

开发新行为时：

```sh
python -m pytest tests/unit/path/to/test_file.py
```

确认失败原因正确后，实现最小代码，再运行：

```sh
python -m pytest tests/unit/path/to/test_file.py
```

功能完成前运行相关层级：

```sh
python -m pytest tests/unit tests/integration
```

然后运行最终质量门：

```sh
pre-commit run --all-files
```

## 当前注意事项

- 项目还没有依赖配置，因此上述命令暂时是目标命令。
- 第一次实现代码时，必须同时创建依赖配置、pre-commit 配置，并更新本文件。
- 不允许测试访问真实第三方供应商 API。
- 外部 HTTP 行为使用 fake、mock transport 或本地测试服务。

## 最终汇报要求

每次实现代码后，最终说明必须包含：

- Tests added。
- Tests run。
- Tests not run。
- Pre-commit result。
- Residual risk。
