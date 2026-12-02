---
title: "从零搭一个实验工作台：派单、封存结果，再收件"
date: "2026-11-28"
description: "用本机两个目录模拟调度端与执行端。亲手发出一张任务单，读懂一项失败的对照实验，并在中途退出后收回原来的结果。"
---

实验已经写出了 `result.csv`，工作台却还没收到结果。现在该等一等、重新收件，还是从头再算？把这三种动作做成独立命令，比盯着一块写着“运行中”的面板更容易弄清楚谁该做什么。

## 项目里，谁把实验结果交还给研究者

Research Orchestrator 把研究、动手实验和审查分给三个参与者，由 Windows 工作台转交材料。下面画的是研究 Work 与审查 Work 都已订阅私有信箱、Linux 执行端已绑定的配置。负责人默认在工作台批准实验，随后的派单、送审和回传由在线的协调器接手。

<figure class="workflow-map">
<a href="/images/project-guides/research-orchestrator-routing.svg" aria-label="打开实验任务转发原图"><img src="/images/project-guides/research-orchestrator-routing.svg" width="408" height="780" alt="实际项目的交接顺序：研究 Work 提案，人工批准后 Windows 派给 Linux，从 Linux 收回审查包，经私有信箱送审；审查意见回到 Windows，再连同可用输入索引发给研究 Work。"></a>
<figcaption>左边整条竖线都是同一个 Windows 工作台。实线表示自动交接，虚线标出默认需要负责人批准的位置。</figcaption>
</figure>

这里的「信箱」是项目的一项消息服务。工作台投递审查任务和 ZIP 时，信箱通知已订阅的审查 Work。它按消息号读取附件，把意见写回同一条消息。Windows 取回这份回执，将它关联到具体实验和尝试号，然后向研究 Work 发一条新消息，带上审查摘要和可用输入索引。研究者在工作台的研究栏就能读到结论，以及下一轮实验要回答什么、为何暂停。

如果研究端用的是普通 Chat，后台没有这条持续订阅。操作者可以把回复中「给 Linux Codex 的提示词草案」转入 Codex 栏，检查实验卡再批准。工作台也支持手动导入审查回执。

## 先把问题写到任务单里

现在只复现中间最容易出错的一段：工作台何时可以把执行端的 CSV 当作最终结果。用本机的 `desk/` 模拟工作台、`worker/` 模拟执行端，只需 Python，下面的命令都在这台电脑上执行。

<figure class="workflow-map">
<a href="/images/project-guides/research-orchestrator-handoff.svg" aria-label="打开实验文件交接时序图"><img src="/images/project-guides/research-orchestrator-handoff.svg" width="408" height="780" alt="本机练习的交接时序：工作台交付 task.json，执行端写出 CSV。第一次收件缺少清单；原尝试封存后再次收件，工作台核对清单再保存 CSV。"></a>
<figcaption>横向箭头是两个目录之间的文件交接，折回的箭头是本端读写。两次 <code>collect 1</code> 取的是同一轮实验。</figcaption>
</figure>

约定**数值越小越先处理，同一优先级按到达先后处理**。让 B、C、A 依次到达，优先级分别是 1、0、1。C 应先出队，在 B、A 之间应保留 B 在前，所以期望输出是 `CBA`。故意让字母顺序与到达顺序有冲突，才能分辨两种实现。如果一开始就让 A 比 B 先到，一个写错的实现也能给出相同答案。

在 PowerShell 新建一个空目录。确认 Python 版本为 3.9 或更新版本，在新文件中粘贴下面完整源码并以 UTF-8 保存。电脑若用 `python` 启动 Python，把文中的 `py -3` 换成 `python`。

```powershell
mkdir queue-handoff-lab
cd queue-handoff-lab
py -3 --version
notepad handoff.py
```

<details>
<summary>展开完整源码 · handoff.py</summary>

```python
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False).encode()

def load(path):
    return json.loads(path.read_bytes())

def sha(data):
    return hashlib.sha256(data).hexdigest()

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    # 临时文件放在目标目录，写完再替换，收件端只会看见完整的正式文件。
    with NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    Path(f.name).replace(path)

p = argparse.ArgumentParser()
sub = p.add_subparsers(dest="action", required=True)
sub.add_parser("submit")
for action in ["run", "seal", "collect"]:
    sub.add_parser(action).add_argument("attempt", type=int)
a = p.parse_args()
desk, worker = Path("desk"), Path("worker")
job = "queue-01"
task_file = desk / job / "task.json"
inbox = worker / job / "task.json"

if a.action == "submit":
    spec = {"id": job, "events": [["B", 1], ["C", 0], ["A", 1]], "expected": "CBA"}
    for dest in [task_file, inbox]:
        if dest.exists() and load(dest) != spec:
            raise SystemExit("同号任务的定义已改变，请为新实验另取任务号")
        save(dest, encoded(spec))
    print("已登记并交付", job)
    raise SystemExit

if a.attempt < 1 or not task_file.is_file() or not inbox.is_file():
    raise SystemExit("先执行 submit，尝试号从 1 开始")
spec = load(inbox)
run_dir = worker / job / f"attempt-{a.attempt}"
result, done = run_dir / "result.csv", run_dir / "DONE.json"
if a.action == "run":
    if done.exists():
        raise SystemExit("这次尝试已经封存")
    events = spec["events"]
    by_name = sorted(events, key=lambda e: (e[1], e[0]))
    by_arrival = sorted(events, key=lambda e: e[1])  # 稳定排序会保留 B、A 到达的先后。
    buf = io.StringIO()
    out = csv.writer(buf)
    out.writerow(["method", "order", "passed"])
    for method, ordered in [("by_name", by_name), ("by_arrival", by_arrival)]:
        order = "".join(name for name, priority in ordered)
        out.writerow([method, order, order == spec["expected"]])
    save(result, buf.getvalue().encode())
    print("结果已写入", result)
elif a.action == "seal":
    if not result.is_file():
        raise SystemExit("这次尝试还没有 result.csv")
    marker = {"job": job, "attempt": a.attempt, "task_hash": sha(encoded(spec)),
              "result_hash": sha(result.read_bytes())}
    if done.exists() and load(done) != marker:
        raise SystemExit("封存后的内容已改变")
    # 最后才公布清单，只有 CSV 时还不能收件。
    save(done, encoded(marker))
    print("已封存", done)
else:
    if not done.exists():
        raise SystemExit("等待封存，工作台没有收件")
    marker = load(done)
    data = result.read_bytes()
    # 从派单时留下的任务原件重算摘要，避免收下其他任务的结果。
    expected = {"job": job, "attempt": a.attempt, "task_hash": sha(encoded(load(task_file))),
                "result_hash": sha(data)}
    if marker != expected:
        raise SystemExit("任务、尝试号或文件摘要不符，停止收件")
    dest = desk / job / f"attempt-{a.attempt}" / "result.csv"
    save(dest, data)
    print("已收取", dest)
```

</details>

```powershell
py -3 handoff.py submit
Get-Content .\desk\queue-01\task.json
Get-Content .\worker\queue-01\task.json
```

两份任务单中的 `id`、`events` 和 `expected` 相同。`desk` 里留着原始委托，`worker` 里是执行端收到的副本。`queue-01` 指这道实验题。重发相同定义可以沿用这个编号；如果改了预期答案，沿用旧号会让前一次运行的结果失去解释，所以脚本会拒绝这种提交。

## 执行一次，看清 CSV 里哪行失败

```powershell
py -3 handoff.py run 1
Get-Content .\worker\queue-01\attempt-1\result.csv
```

```text
method,order,passed
by_name,CAB,False
by_arrival,CBA,True
```

`by_name` 把 `(优先级, 名称)` 当排序键，C 之后就会按字母顺序取 A、B。`by_arrival` 只按优先级排序，Python 的稳定排序会保留 B、A 的到达顺序。这两行都要交给工作台。要是收件程序只肯收回 `passed=True` 的结果，负例便会从实验记录里消失。

## 在封存前停下来，再接着做

现在 `worker` 端已经有了 CSV，但只完成了计算。此时先发一条收件命令。

```powershell
py -3 handoff.py collect 1
```

它会退出并显示「等待封存，工作台没有收件」。`desk/queue-01/attempt-1/result.csv` 此时还没有生成。可以关掉终端，再打开 PowerShell，回到原先的 `queue-handoff-lab` 目录。接着执行以下命令。

```powershell
py -3 handoff.py seal 1
Get-Content .\worker\queue-01\attempt-1\DONE.json
py -3 handoff.py collect 1
Get-Content .\desk\queue-01\attempt-1\result.csv
```

`DONE.json` 记录任务号、尝试号、任务定义的摘要和结果文件的摘要。执行端先写完整的 CSV，再将清单写入临时文件，关闭文件，最后替换到正式路径。收件端看到清单才读结果，把读到的字节逐项核对后写入自己的目录。

练习把暂停点放在计算完成、清单尚未写出的那一刻。`run 1` 已经退出，继续 `seal 1` 和 `collect 1`，读到的仍是原文件。想重算一次，就依次执行 `run 2`、`seal 2`、`collect 2`。第二次计算另存到 `attempt-2/`，第一份仍在。翻看这两个目录，就能分清哪一次只是重新收件，哪一次真的重新计算过。

## 改动一个字节，看看收件端怎样发现

留在刚才的练习目录里，先保留原件，只改动执行端的副本。

```powershell
$r = '.\worker\queue-01\attempt-1\result.csv'
Copy-Item -LiteralPath $r -Destination '.\result-backup.csv'
Add-Content -LiteralPath $r -Value 'extra'
py -3 handoff.py collect 1
Get-Content .\desk\queue-01\attempt-1\result.csv
Copy-Item -LiteralPath '.\result-backup.csv' -Destination $r -Force
py -3 handoff.py collect 1
```

第一次 `collect` 提示摘要不符，工作台保存的 CSV 仍然只有原来的两条实验结果。把原件放回去，第二次收件便能完成。把文件名、行数或“上传成功”当作收件条件，都不能发现所有内容变动。摘要能发现这里的意外修改；两端还要约定谁有权发布完成清单，才能把这套办法用于真实的机器之间。

## 换成两台机器后还要多记什么

实际项目在 Linux 的独立 Git 工作目录里运行每一次尝试。Windows 工作台用 SQLite 记任务、尝试号和远端进程标识。桌面端退出后，Linux 进程可能仍在运行。重新打开面板时，先按原任务和尝试号查询进程，再决定等待、收件还是重算。

练习只封存一个 CSV。工程项目还要求运行清单列出环境、版本、随机种子和命令，耗时放在 `metrics.csv`，正确性结果放在 `correctness.csv`。程序逐项检查所需文件后才写 `DONE.json`。这样，即使一份耗时表显示某种方法更快，读者也能同时看到哪组输入改变了事件顺序。大份原始记录可以先留在执行端，工作台先取回这一轮判断所需的配置、指标和完成清单，之后再按任务号取具体样本。

连续派单还得知道何时停。工程里的工作台在轮数用尽、下轮会超过时间预算，或上轮需要人工复核时，会记下原因。开发中有过这样一轮：现有数据足够比较两种计时方法，却看不出边界处两个事件谁先执行。再跑一次相同的计时实验仍得不到答案。下一份任务单应该明确要求交付逐条事件记录。
