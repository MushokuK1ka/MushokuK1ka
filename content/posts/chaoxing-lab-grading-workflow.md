---
title: "学习通实验批改工作流的开发：从作业附件到评分表"
date: "2026-11-19"
description: "以顺序表实验为例，演示如何准备作业压缩包、锁定评分标准、整理匿名报告，并在本机生成 Excel 成绩表。"
---

「学习通实验批改工作流」把实验附件整理、报告评阅和成绩汇总放进了一个 Codex 插件。下面用两份虚构的顺序表实验报告演示完整操作。Python 脚本整理文件、检查分数和生成 Excel，助教按报告内容评分，教师确认评分标准并复核疑难项。

<figure style="margin: 1.5em 0;">
  <img src="/images/chaoxing-lab-grading/workflow.png?v=walkthrough" width="960" height="568" loading="lazy" decoding="async" alt="学习通实验批改流程依次为确认评分标准、整理和脱敏附件、按报告评分、核对结果并生成 Excel。">
  <figcaption>教师确认标准后，助教评阅匿名报告，本地脚本检查分数并生成 Excel。 <a href="/images/chaoxing-lab-grading/workflow.png?v=walkthrough" aria-label="查看学习通实验批改流程大图">查看大图</a></figcaption>
</figure>

## 1. 准备实验要求和附件包

新建一个本地工作目录，将实验要求保存为 UTF-8 编码的 `requirements.md`。本例使用下面这份简化要求。

```text
实验名称：顺序表插入
实现按位置插入元素，并在位置越界时返回错误。
在报告中记录正常插入、表尾插入和非法位置三种输入及运行结果。
报告从「五、实验过程」开始记录代码和测试。
```

如果已有学习通导出的附件包，放入工作目录即可。需要导出时，在作业批阅页打开「更多 → 导出作业附件」，核对课程、班级和作业，选择提交附件，命名字段按「学号、姓名」排列。确认打包后，到下载中心等待本次作业的压缩包生成，再下载对应的 ZIP。等待中断时继续查看已提交的任务，可以避免重复打包。

练习时也可以制作一个 `submissions.zip`，放入两份虚构的 `.docx`。文件名采用「数字学号-姓名.docx」。以下姓名为化名，学号仅展示末两位。

| 附件名 | 报告内容 |
| --- | --- |
| `******01-学生甲.docx` | 有「五、实验过程」。实现中检查位置上下界并移动元素，测试小节记录了正常插入和表尾插入 |
| `******02-学生乙.docx` | 使用了其他章节标题，脚本按默认标题找不到实验过程 |

自行制作练习包时，用同一个虚构数字前缀替换两处星号，末两位分别保留 01 和 02。脚本按学号排序后分配匿名编号，这样练习中的甲、乙就依次对应 `R0001`、`R0002`。学生甲的报告可以记录两组测试。在 `[10, 30]` 的第 2 个位置插入 20，结果为 `[10, 20, 30]`。在同一个初始表的第 3 个位置插入 40，结果为 `[10, 30, 40]`。学生乙的报告可用「实验步骤」作为标题。实际批改时，把原始附件留在本机。

## 2. 创建一个批改批次

安装插件后，在插件根目录的 `skills/chaoxing-lab-grading/scripts/` 下可以找到 `lab_workflow.py` 和依赖清单。下面以 Windows PowerShell 为例，将「插件安装目录」替换为本机位置。每个班级、每次实验使用一个新的批次目录。

```powershell
$runner = 'C:\插件安装目录\skills\chaoxing-lab-grading\scripts\lab_workflow.py'
$run = Join-Path (Get-Location) 'demo-run'
python -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r (Join-Path (Split-Path $runner) 'requirements.txt')
& $python $runner init --run $run --requirements .\requirements.md
```

初始化会创建 `demo-run/agent/` 和 `demo-run/private/`。前者保存批改说明、实验要求和评分标准样例。后者用于保留身份对应表、待处理的截图和最终成绩表。

<figure class="project-diagram" data-layout="fork">
<figcaption>同一份附件分成两套材料，匿名编号把它们连起来</figcaption>
<ol>
<li><strong>原始附件</strong>本机脚本读入 ZIP，同一位学生的两份报告归到同一个匿名编号。</li>
<li><strong>评阅侧 · agent</strong>助教按 R0001 阅读已遮盖的报告，并依据本批次确认的标准写下扣分项。</li>
<li><strong>教师侧 · private</strong>教师保留身份映射，检查待处理的截图。出表时，本机脚本按编号找回对应学号。</li>
</ol>
</figure>

## 3. 确认并锁定评分标准

按 `agent/rubric.example.json` 的结构起草评分标准，保存为 `agent/rubric.draft.json`。本例把插入实现计为 60 分，测试记录计为 40 分。正式批改时，评分项和扣分尺度由教师按当次要求确定。

```json
{
  "title": "顺序表插入（演练）",
  "full_score": 100,
  "items": [
    {
      "id": "A",
      "title": "插入实现",
      "max_score": 60,
      "full_credit": "位置合法时正确插入，位置越界时返回错误",
      "deduction_rules": "合法插入错误扣 40 分，缺少位置检查扣 20 分"
    },
    {
      "id": "B",
      "title": "测试记录",
      "max_score": 40,
      "full_credit": "记录三种指定输入及各自运行结果",
      "deduction_rules": "每缺少一种指定用例的输入或结果，扣 5 分"
    }
  ]
}
```

教师确认后执行下面的命令，按提示输入 `LOCK`。脚本检查各项分值之和，并保存锁定的 `agent/rubric.json` 和文件的 SHA-256 摘要。标准需要改动时，另建批次并重新批改。

```powershell
& $python $runner lock-rubric --run $run
```

## 4. 提取报告并遮盖身份信息

```powershell
& $python $runner prepare --run $run --zip .\submissions.zip
```

脚本按学号归档，为每个学生分配 `R0001` 这样的匿名编号。同一学生有多份附件时，它们共用一个编号。脚本主要处理 DOCX，默认从「五、实验过程」提取到文末。若当次实验统一采用其他标题，可在预处理前用 `--heading '其他标题'` 指定起点。

准备好材料后，按下面的顺序检查一遍。

1. 打开 `agent/batch.json` 查看每个编号对应的报告文件和提取问题，再到 `agent/reports/` 检查正文是否完整。本例中，`R0001` 有 `reports/R0001-01.txt`，`R0002` 需要对照原件。
2. 文本中的姓名和学号遮盖后再交给助教。截图先放在 `private/image-review/`，人工检查姓名、学号和其他能辨认身份的信息，遮盖后将需要评阅的截图复制到 `agent/images/`。
3. `private/student-map.json` 用于将匿名编号对应回学号，留在本机。助教使用 `agent/TASK.md`、锁定的标准、批次记录和审核过的报告与截图。

## 5. 按匿名编号填写评分结果

评阅 `R0001` 的报告时，可以看到正常插入和表尾插入的记录，测试小节缺少非法位置用例。按 B 项扣 5 分，最终得 95 分。`R0002` 的报告没有按默认标题提取出正文，交由教师复核，分数留空。

助教把结果写到 `agent/grades.json`。每位学生只占一条记录，扣分时注明评分项、分值、原因和报告位置。将下面的 `batch_id` 和 `rubric_sha256` 占位符换成当次 `agent/batch.json` 中的值。实际编号和摘要只在本地使用。

```json
{
  "batch_id": "【填写本地批次编号】",
  "rubric_sha256": "【填写本地评分标准摘要】",
  "results": [
    {
      "report_id": "R0001",
      "status": "graded",
      "score": 95,
      "deductions": [
        {
          "item": "B",
          "points": 5,
          "reason": "缺少非法位置用例",
          "evidence": "R0001-01.txt 的测试小节记录了正常插入和表尾插入"
        }
      ],
      "comment": "补充位置越界时的输入和运行结果。"
    },
    {
      "report_id": "R0002",
      "status": "review",
      "score": null,
      "deductions": [],
      "comment": "未提取到指定章节，请核对原件。"
    }
  ]
}
```

## 6. 生成并复核 Excel

```powershell
& $python $runner report --run $run
```

脚本会核对批次编号和评分标准摘要，检查扣分项、单项分值以及「满分减去扣分」是否等于最终分数，再用本地对应表将匿名编号换回学号。结果写入 `demo-run/private/评分结果.xlsx`。教师检查行数、扣分说明和待复核项，再决定如何录入成绩。

下表是演练结果的摘录。学号已遮盖，扣分点做了简写。

| 学号 | 分数 | 扣分点 | 评语 |
| --- | ---: | --- | --- |
| `******01` | 95 | B 项扣 5 分，缺少非法位置用例 | 补充位置越界时的输入和运行结果。 |
| `******02` |  |  | 待复核：未提取到指定章节，请核对原件。 |

## 已有压缩包的处理结果

开发时使用已有的压缩包试跑，其中同一人的两份 Word 报告归到了同一个匿名编号下。Excel 导出和扣分合计使用模拟成绩检查。

已有 ZIP 可以直接用于本地整理、批改和出表。联网导出和下载通过了模拟测试，自动下载还需要用一条实际成功的任务记录来核对下载中心的字段。
