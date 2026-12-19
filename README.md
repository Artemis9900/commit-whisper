# commit-whisper

从 Git 暂存区 diff 生成 Conventional Commit 风格提交信息，支持英文和中文主题行。

## 功能

- 读取 `git diff --cached`，不调用任何远程模型或网络服务。
- 根据改动路径推断类型：`feat`、`refactor`、`docs`、`test`、`chore`。
- 根据目录推断 scope，例如 `app/main.py` → `feat(app): ...`。
- 支持英文主体与简体中文主体：
  - `--lang zh`；
  - `--zh` 快捷选项。
- 修正依赖文件分类：`requirements.txt`、`requirements-dev.txt`、`pyproject.toml`、`*.lock` 优先归为 `deps`，不会被 `.txt`/`.toml` 规则误判为文档或配置。
- 处理删除文件 diff（`+++ /dev/null` 时使用旧路径）。
- 无暂存改动、git 不可用或路径无效时返回清晰的非零错误。

## 安装

```bash
python -m pip install .
# 开发与测试
python -m pip install -e ".[dev]"
```

依赖上界：`click>=8.1,<9`；运行时需要本机可用的 `git`。安装后命令为 `commit-whisper`，也可以使用 `python -m commit_whisper`。

## 使用示例（真实运行输出）

在一个真实 Git 仓库中暂存 `README.md`：

```bash
python -m commit_whisper message --repo "$DEMO"
# docs: update documentation

python -m commit_whisper message --repo "$DEMO" --lang zh
# docs: 更新文档
```

改为暂存 `app/main.py` 后：

```bash
python -m commit_whisper message --repo "$DEMO" --zh
# feat(app): 更新源代码
```

以上输出来自实际初始化的临时 Git 仓库（`git init -b main`，`git add` 后执行 CLI）。

## 与上游项目的关系

本仓库是独立重写，不是上游官方仓库，未复制上游源码。上游许可证为 MIT，版权归原作者所有：

- [benogoulart/GitWhisper](https://github.com/benogoulart/GitWhisper)（MIT）

本实现的 MIT 许可证见 [LICENSE](LICENSE)。

## 限制说明

- 只生成单行 Conventional Commit 主题，不生成正文、脚注或 breaking change 描述。
- 类型和摘要来自确定性规则，不调用 LLM；适合作为提交信息草稿或本地默认方案。
- 当前类型推断优先顺序为源码 > 测试 > 依赖/配置 > 文档；源码改动按新增/删除行数判断 `feat` 或 `refactor`，不识别具体缺陷修复语义。
- 纯二进制改动、无文本 hunk 的 diff 可能落入 `chore`。
- 需要 Git 已安装并且仓库处于可读取状态；只读取暂存区，不自动执行 `git commit`。

## 开发与测试

```bash
python -m pytest -q
```

实测结果：`17 passed`。
