# PocketList · 新项目第一次交付

用 Python 3.11+ 标准库和 Git 练习自动任务模式。目标是让待办列表忽略空白标题并保留输入顺序。下面只操作本地示例仓库，无需数据库、联网服务或依赖安装。获取模板需要网络。测试与 Git 命令使用当前账户权限，请先审阅脚本。每一步出错就停下核对。

## 1. 获取本版并创建独立仓库

在空的练习目录执行 PowerShell，确保两个目标目录都不存在。

```powershell
git clone --single-branch --branch feat/v0.5-h02-gates https://github.com/meantrick11/ai-native-project-template.git template-src
git -C template-src rev-parse HEAD
New-Item -ItemType Directory -Path PocketList -ErrorAction Stop
Copy-Item -LiteralPath template-src/.harness -Destination PocketList/.harness -Recurse
Copy-Item -LiteralPath template-src/.gitignore,template-src/.gitattributes,template-src/LICENSE -Destination PocketList
Set-Location PocketList
git init -b trunk
```

这里仅演示可执行引擎。随附手册中指向模板维护记录和上游配置的链接请回到模板仓库查看。保留上游许可，记录上一步打印的来源 SHA。需要完整 Agent 导航时，按[接入指南](ADOPTION.md)一同适配 AGENTS.md、.agents、docs 和 work 的通用材料。不要复制模板的 .git、.cache、governance.json 或 ARCH-005。示例使用自己的命令，不运行依赖模板目录结构的自检。

## 2. 接入真实测试

在 PocketList 根目录创建下列两个文件。本文代码均用 UTF-8 无 BOM、LF 保存。

**harness.json**

```json
{
  "version": 1,
  "required": ["unit"],
  "checks": {
    "unit": {
      "argv": ["{python}", "-B", "-m", "unittest", "discover", "-s", "tests", "-v"],
      "parser": "unittest"
    }
  }
}
```

**rules.json**

```json
{
  "version": 1,
  "scope": "changed",
  "quality": {"test": "unit"},
  "tasks": {"base": "trunk", "checks": ["unit"]}
}
```

```powershell
python -B .harness/harness.py doctor
python -B .harness/harness.py rules
git add -- .harness .gitignore .gitattributes LICENSE harness.json rules.json
git diff --cached --stat
```

人工核对后在这个全新练习仓创建引导提交。这里还没有业务用例和任务，不能声称通过了 ready。真实项目若已有受保护基线，请沿用其接入流程。

```powershell
git commit -m "chore: 初始化待办项目与本地检查"
python -B .harness/harness.py task create R1 --branch feat/R1 --goal "过滤空白待办并保持顺序"
```

## 3. 先审批计划

用下列内容填写生成的 `work/active/R1/plan.json`，保留 `task.json` 原样。

```json
{
  "version": 1,
  "revision": 1,
  "objective": "过滤空白待办并保持顺序",
  "background": "导入列表可能含空行",
  "outcomes": "返回去掉两端空白且非空的标题列表",
  "scope": "仅标题处理函数和测试",
  "approach": "逐项去掉空白，再过滤空字符串",
  "steps": ["先验证空白和顺序", "实现标题处理函数"],
  "risks": "误删重复标题或改变顺序",
  "permissions": "仅本地文件及标准库单元测试",
  "decisions": "确认保留同名待办",
  "acceptance": [{"id":"AC1","expect":"空标题消失，重复项和顺序保留","checks":["unit"]}]
}
```

```powershell
python -B .harness/harness.py plan
python -B .harness/harness.py task submit R1 --reason "申请审核过滤规则"
python -B .harness/harness.py brief
```

在 PLAN_REVIEW 停止。拿到明确批准后，用实际含 R1 的原话替换下方占位，不能把示例当成授权。

```powershell
python -B .harness/harness.py task start R1 --reason "<负责人批准 R1 的原话>"
```

## 4. 先看到失败，再验证修复

先创建 **tests/test_titles.py**。

```python
import unittest
from titles import clean


class Titles(unittest.TestCase):
    def test_order_and_duplicates(self):
        self.assertEqual(clean([" b ", "", " a", " b", "  "]), ["b", "a", "b"])

    def test_empty(self):
        self.assertEqual(clean([" ", ""]), [])
```

运行 `python -B .harness/harness.py verify`。此时应因缺少 titles 模块失败。核对失败原因后创建 **titles.py**。

```python
def clean(titles):
    return [s for s in map(str.strip, titles) if s]
```

```powershell
python -B .harness/harness.py task review R1 --reason "提交顺序与重复项检查"
python -B .harness/harness.py verify
python -B .harness/harness.py brief
python -B .harness/harness.py ready
```

期望两项用例通过，brief 中 AC1 关联 unit。此时 ready 仍应阻断，等待人工验收。验收后执行以下动作，每次暂存前先检查范围。

```powershell
python -B .harness/harness.py task accept R1 --reason "<负责人验收 R1 的原话>"
python -B .harness/harness.py verify
python -B .harness/harness.py ready
git add -- titles.py tests/test_titles.py work/active/R1
python -B .harness/harness.py gate --staged --subject "feat: [R1] 过滤空白待办标题"
```

只有最后两次门禁均返回 ALLOW 且获准提交后，才执行 `git commit -m "feat: [R1] 过滤空白待办标题"`。验收会写入封存信息，因此需要第二次 verify。

## 5. 集成与归档

仅在允许本地集成的练习仓执行。实际项目应沿用已批准的 PR、发布及远端核验流程。

```powershell
git switch trunk
git merge --no-ff feat/R1 -m "chore: 集成待办过滤功能"
python -B .harness/harness.py verify
python -B .harness/harness.py task archive R1 --branch archive/R1
python -B .harness/harness.py verify
git add -A -- work/active/R1 work/archive/R1
python -B .harness/harness.py gate --staged --subject "chore: [R1] 归档待办过滤任务"
```

核对移动范围，门禁允许且获得提交与集成授权后继续。

```powershell
git commit -m "chore: [R1] 归档待办过滤任务"
git switch trunk
git merge --ff-only archive/R1
python -B .harness/harness.py task recover R1
```

回执应包含任务集成与归档的提交 ID。`remote_verified` 为 false，因为整个练习没有发布到远端。重复 recover 不应新增提交。后续任务可用 `--depends R1` 引用这一成果。
