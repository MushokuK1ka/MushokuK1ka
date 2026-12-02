---
title: "学习通实验批改工作流的开发：从作业附件到评分表"
date: "2026-11-19"
description: "从空目录建一条离线批改流水线：把三份虚构 Word 附件归成两人，提取匿名正文，手工填扣分，再生成保留学号前导零的 Excel。"
---

三份作业附件，最后应该在成绩表里占几行？这个练习的答案是两行。学生甲分两次交了同一个实验，学生乙交了一份报告，但用的章节标题和模板不同。按文件计数会给甲记两次成绩，把没读到的正文当成没写又会给乙错扣分。下面从一个空目录做起，亲手处理这两种情况。

<figure class="workflow-map">
<a href="/images/project-guides/chaoxing-lab-grading-workflow.svg" aria-label="打开作业归组和评分原图"><img src="/images/project-guides/chaoxing-lab-grading-workflow.svg" width="500" height="602" decoding="async" alt="甲的首次报告和补件共用 R0001，乙的报告编为 R0002。评阅人按编号给分，教师在导表时用对照表还原学号。"></a>
<figcaption>跟着甲的两份附件走一遍。初稿和补件都保留，到成绩表里只占一行。乙的材料也占一行，教师复核前，分数留空。</figcaption>
</figure>

## 第一次运行：造三份报告，不用账号

准备 Python 3.10 或更高版本。教学脚本只读自己生成的虚构 DOCX，全程在本机运行。Windows 打开 PowerShell，在准备放练习的目录执行下面的命令。如果电脑用 `python` 启动 Python，把第三行的 `py -3` 换成 `python`。也可以直接下载这个单文件放到练习目录。<a href="/examples/grade-lab.py" download="grade-lab.py">下载教学源码 grade-lab.py</a>

```powershell
mkdir grading-lab
cd grading-lab
py -3 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install python-docx==1.2.0 openpyxl==3.1.5
Invoke-WebRequest 'https://tsumugi.cc.cd/examples/grade-lab.py' -OutFile grade-lab.py
& $python grade-lab.py init
```

`init` 创建两个文件。打开 `rubric.json` 可以看到“实现扣分”上限是 60，“测试扣分”上限是 40。再用压缩软件打开 `submissions.zip` 看一眼目录。所有姓名和学号都是虚构的。

```text
01-首次/00000001-学生甲.docx
01-首次/00000002-学生乙.docx
02-补交/00000001-学生甲.docx
```

练习题要求在顺序表的指定位置插入一个数，报告要覆盖中间插入、表尾插入、位置越界三种输入。本次约定每缺少一种测试记录扣 5 分。先确定这一尺度，再开始读报告，才能让同一个漏项在不同学生的表里扣相同的分。

## 第二次运行：按学号归组，再提取正文

```powershell
& $python grade-lab.py prepare
Get-ChildItem .\batch\review
Get-Content -Encoding utf8 .\batch\review\R0001-01.txt
Get-Content -Encoding utf8 .\batch\review\batch.json
```

终端应显示「已将 3 份附件归入 2 个编号」。脚本先从 ZIP 成员的文件名取出学号，用学号归组，再给排好序的组编上 `R0001`、`R0002`。甲的两份报告各保留一个尾号，因而可以回到具体附件查一句评语的出处。换一个班级时重新建批次，同一个 `R0001` 在两个批次中可能是不同的人。

DOCX 里的标题也是段落。`archive` 是已打开的 ZIP，`member` 是其中一份报告的文件名。把这份报告读入内存后，从指定标题的下一段开始取正文。练习里的 DOCX 只有段落，所以这里不处理表格和图片。[python-docx 文档读写说明](https://python-docx.readthedocs.io/en/latest/user/documents.html)

```python
doc = Document(io.BytesIO(archive.read(member)))
lines = [p.text.strip() for p in doc.paragraphs]
if "五、实验过程" in lines:
    # 跳过封面和标题本身，只把后续段落交给评阅人。
    start = lines.index("五、实验过程") + 1
    body = "\n".join(lines[start:])
```

打开 `R0001-01.txt`，封面已经略去，正文里的虚构姓名也换成了「〔姓名〕」。`R0001-02.txt` 保留了甲补交的表尾测试。乙的报告用「实验步骤」作标题，所以没有生成 `R0002-01.txt`；`batch.json` 中仍保留 `R0002` 和原因。读不到规定章节只说明提取器没有找到入口，此时应查看原件。

## 手工评两行，让脚本负责算术

先读甲的两份正文。第一份说明了位置检查、移动方向，还记录了把 20 插入 `[10, 30]` 的过程。补件覆盖了在表尾插入 40。两份合起来仍少一条越界测试，按本次尺度，实现在这一例不扣分，测试扣 5 分。乙的提取问题还在，保留空分数。

用文本编辑器打开 `batch/review/grades.csv`，保留第一行表头，填成下面这样。用英文逗号分列，保存为 UTF-8；评语本身如果含英文逗号，要用英文双引号括起整段评语。

```csv
编号,状态,实现扣分,测试扣分,依据或复核原因
R0001,已评,0,5,首次报告与补件各覆盖一种正常输入，缺少位置越界测试
R0002,复核,,,报告使用其他标题，教师需查看原件
```

```powershell
& $python grade-lab.py export
```

打开 `batch/private/评分结果.xlsx`。第一条成绩的学号应当完整显示为 `00000001`，分数是 **95**。下一条是 `00000002`，分数单元格为空。待复核如果填成数字 0，计算平均分时就会把它算作一次零分。程序把学号写成文本，把待复核的分数留空。

写成绩表时，`ref` 是当前行的评阅编号，`mapping` 是教师保存的学号对照表。评分分支已经算好分数。遇到待复核的行，就把 `score` 设为 Python 的空值 `None`。

```python
# 到教师侧才换回学号。score 为 None 时，第二列就是空单元格。
sheet.append([mapping[ref], score, deductions, note])
sheet.cell(sheet.max_row, 1).data_type = "s"  # 学号列写作文本，保留开头的零。
```

可以故意改两次，看看哪里值得让程序把关。

- 把甲的「测试扣分」从 5 改成 45，再运行 `export`。测试项上限是 40，本次导出会被拒绝，已有成绩表仍保留上一份结果。把 45 改回 5 后可重新导出；如果 Excel 正打开文件，先关掉它。
- 用另一份练习目录试一次标准变更。在 `prepare` 之后，把 `rubric.json` 的分值从 60、40 调为 50、50。虽然合计仍是 100，出表时文件摘要已经变了。新标准要另开批次，不能把按旧标准评出的扣分直接套过来。

## 接回学习通时，保留哪几个交接点

真实项目把这条本机流程做成了助教插件。教师在学习通的作业批阅页选「更多 → 导出作业附件」，确认班级、作业和附件命名方式，然后到下载中心取回**本次**生成的 ZIP。点导出只会提交打包任务，旧的同名文件可能还排在列表里。若等待中断，先查这次的记录，再决定是否重试。项目开发时用已有 ZIP 跑过本地提取，同一人的两份 Word 报告确实归到了同一编号；自动下载模块当时只用模拟响应走通过，下载中心字段还需按真实成功记录核对。

已安装原插件时，可在插件根目录的 `skills/chaoxing-lab-grading/scripts/` 找到 `lab_workflow.py` 和它的 `requirements.txt`。原插件用 JSON 保存逐条扣分和报告位置，下面是它接受的命令。这里的 `requirements.md` 写实验要求，`submissions.zip` 是这次实验的导出件。

```powershell
$runner = 'C:\插件安装目录\skills\chaoxing-lab-grading\scripts\lab_workflow.py'
& $python -m pip install -r (Join-Path (Split-Path $runner) 'requirements.txt')
& $python $runner init --run .\real-batch --requirements .\requirements.md
# 依据 agent/rubric.example.json 写好 real-batch/agent/rubric.draft.json，由教师确认
& $python $runner lock-rubric --run .\real-batch
& $python $runner prepare --run .\real-batch --zip .\submissions.zip
# 按锁定标准评阅，再把结果写入 real-batch/agent/grades.json
& $python $runner report --run .\real-batch
```

<details>
<summary>用同一份虚构 ZIP 试原插件时，两个 JSON 怎么填？</summary>

先在 `requirements.md` 写下本例的要求：检查插入位置，移动元素，并记录中间插入、表尾插入、位置越界三组输入和结果。运行 `init` 后，把下面的评分标准存为 `real-batch/agent/rubric.draft.json`。运行 `lock-rubric` 时核对标题，输入 `LOCK`。这里的分值和扣法只用于上面的练习。

```json
{
  "title": "顺序表插入（虚构报告练习）",
  "full_score": 100,
  "items": [
    {"id":"A","title":"插入实现","max_score":60,"full_credit":"说明合法位置、移动方向和越界处理","deduction_rules":"位置判断缺失扣20分，移动方向错误扣40分"},
    {"id":"B","title":"测试记录","max_score":40,"full_credit":"提供三种指定输入及结果","deduction_rules":"每缺一种用例的输入或结果扣5分，单项最多扣40分"}
  ]
}
```

`prepare` 完成后，打开 `real-batch/agent/batch.json`。复制其中的 `batch_id`、`rubric_sha256` 填进下例两个占位符，检查 R0001 的报告文件名，再保存为 `real-batch/agent/grades.json`。A、B 来自已确认的评分标准。正式脚本还会检查 `score` 是否等于满分减去各项扣分之和。

```json
{
  "batch_id": "从本次 batch.json 复制",
  "rubric_sha256": "从本次 batch.json 复制",
  "results": [
    {"report_id":"R0001","status":"graded","score":95,
     "deductions":[{"item":"B","points":5,"reason":"缺少越界用例","evidence":"R0001 的首次报告和补件只记录中间插入与表尾插入"}],
     "comment":"请补上非法位置的输入和程序返回值。"},
    {"report_id":"R0002","status":"review","score":null,"deductions":[],
     "comment":"未找到指定章节，请对照原件。"}
  ]
}
```

运行 `report`，打开 `real-batch/private/评分结果.xlsx`，可以和教学脚本导出的两行逐一对照。

</details>

正式流程还要处理教学脚本刻意简化的两件事。一个是**正文以外的身份信息**。真实 Word 可能含表格、截图、队友姓名或联系方式，替换文件名和本人姓名仍不够；插件把待检查的截图留在教师侧，人工遮盖后才加入评阅材料。另一个是**报告与名单的差别**。导出包只说明谁提交了附件。要统计缺交人数，需要另拿本次课程名单核对。出表后由教师复核登记，程序不会把成绩自动回写学习通。

<figure style="margin:1.5em 0">
<img src="/images/chaoxing-lab-grading/workflow.png?v=walkthrough" width="960" height="568" loading="lazy" decoding="async" alt="插件从确认标准、整理与脱敏附件、按报告评分，到核对分数并生成 Excel 的完整流程。">
<figcaption>插件中的一次实验批次。教师确认标准和复核材料的两个位置，也是教学程序留给人工决定的地方。</figcaption>
</figure>
