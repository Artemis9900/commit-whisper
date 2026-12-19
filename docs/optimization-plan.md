# 改造说明：commit-whisper

## 改造目标

把原始只输出英文提交信息的 GitWhisper 独立实现，改造成支持中文主题行、路径分类更准确、可安装的发布成品。

## 新增与改动

1. 新增 `--lang zh` 与 `--zh`，输出中文 Conventional Commit 主题行。
2. 新增中英文摘要标签表，保持 type/scope 使用 Conventional Commits 标识，subject 使用所选语言。
3. 修正文件分类顺序：
   - 依赖文件先于 `.txt`/`.toml` 文档/配置规则；
   - 补充 `requirements-dev.txt`、`*.lock`、`Pipfile` 等依赖文件；
   - 测试目录按路径段识别。
4. 修正混合改动类型优先级，源码改动优先于纯文档改动。
5. 支持删除文件 diff：`+++ /dev/null` 时回退到 `--- a/` 路径。
6. `git diff` 增加 `--no-color --no-ext-diff`，并捕获 git 缺失、命令失败等错误。
7. `__init__.py` 不导入 `cli`，避免模块入口 RuntimeWarning。
8. `pyproject.toml` 为 `click` 增加依赖上界，并提供 `dev` 可选依赖。

## 未做/限制

- 不调用 LLM，不生成多行提交正文。
- 不解析 Git 历史或自动暂存文件。
- 不做语义级 bug fix 识别。

## 验证

- `python -m pytest -q`：17 个测试通过。
- 真实 CLI 示例：在临时 Git 仓库分别暂存 README 与 Python 源文件，输出 `docs: update documentation`、`docs: 更新文档`、`feat(app): 更新源代码`。
