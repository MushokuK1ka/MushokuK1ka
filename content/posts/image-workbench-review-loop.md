---
title: "从零做一个图像审稿工作台：候选图、返工与归档"
date: "2026-11-19"
description: "用一个本地 Python 脚本做出图像审稿工作台。亲手审两稿招牌，试一次选错文件，最后从记录中导出成品。"
---

第一稿的「雨夜花店」只能看见前半截，第二稿把字移到了正中。交付时，怎样保证发出去的是第二次看到的原图？这次练习从一个空目录开始，画两份能用浏览器打开的 SVG，把退稿原因、修改后的图和最终结论串起来。整个过程在本机运行，只需 Python 3.9 或更新版本。

<figure class="workflow-map">
<a href="/images/project-guides/image-workbench-review-loop.svg" aria-label="打开图像审稿工作流原图"><img src="/images/project-guides/image-workbench-review-loop.svg" width="408" height="738" alt="同一任务的两稿招牌：第一稿文字越界，退回并记录原因；第二稿重新审阅后导出。下方列出三种结论各自保存的文件。"></a>
<figcaption>虚线处再运行一次 <code>make 1</code>。任务号仍是 0001，文件名末尾的稿号从 1 变为 2。</figcaption>
</figure>

## 准备工作目录，保存脚本

在 PowerShell 里选一个存放练习的目录，执行下面的命令。看到 Python 的版本号后，在打开的空文件里粘贴下方完整源码，保存为 UTF-8 编码的 `gallery.py`。如果电脑只有 `python` 命令，把文中的 `py -3` 换成 `python`。

```powershell
mkdir image-review-lab
cd image-review-lab
py -3 --version
notepad gallery.py
```

<details>
<summary>展开完整源码 · gallery.py</summary>

```python
import argparse
import hashlib
import sqlite3
from pathlib import Path

def drawing(task, attempt):
    # 第一稿的招牌被画布右边缘裁切，第二稿居中。
    x = 316 if attempt == 1 else 160
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="320" height="160">
<rect width="320" height="160" fill="#182b43"/>
<rect x="42" y="82" width="236" height="62" fill="#7f5a66"/>
<rect x="64" y="90" width="62" height="50" fill="#ffd37e"/>
<text x="{x}" y="64" font-size="24" text-anchor="middle" fill="white">雨夜花店</text>
<text x="6" y="154" font-size="11" fill="white">{task:04}-{attempt}</text></svg>'''.encode()

p = argparse.ArgumentParser()
sub = p.add_subparsers(dest="command", required=True)
sub.add_parser("make").add_argument("task", type=int)
judge = sub.add_parser("judge")
judge.add_argument("task", type=int)
judge.add_argument("file", type=Path)
judge.add_argument("verdict", choices=["pass", "retry", "uncertain"])
judge.add_argument("note")
sub.add_parser("export")
a = p.parse_args()
root = Path("gallery")
root.mkdir(exist_ok=True)
db = sqlite3.connect(root / "journal.db")
db.row_factory = sqlite3.Row
db.execute("""CREATE TABLE IF NOT EXISTS shots(
    task INTEGER, attempt INTEGER, image BLOB, verdict TEXT, note TEXT,
    PRIMARY KEY(task, attempt))""")
with db:
    # 先取得写锁，两个终端同时返工时才不会分到相同的稿号。
    db.execute("BEGIN IMMEDIATE")
    if a.command == "export":
        folders = {"pass": "accepted", "uncertain": "review", "retry": "rejected"}
        for row in db.execute("SELECT * FROM shots WHERE verdict IS NOT NULL ORDER BY task, attempt"):
            folder = root / folders[row["verdict"]]
            folder.mkdir(exist_ok=True)
            name = f'{row["task"]:04}-{row["attempt"]}'
            (folder / (name + ".txt")).write_text(row["note"], encoding="utf-8")
            if row["verdict"] != "retry":
                (folder / (name + ".svg")).write_bytes(row["image"])
            print(folder / name)
    else:
        if a.task < 1:
            raise SystemExit("任务号从 1 开始")
        row = db.execute("SELECT * FROM shots WHERE task=? ORDER BY attempt DESC LIMIT 1",
                         (a.task,)).fetchone()
        if a.command == "make":
            if row and row["verdict"] is None:
                # 出图后中途关闭，再来时仍交还那一稿。
                attempt, image = row["attempt"], row["image"]
            else:
                if row and (row["verdict"] != "retry" or row["attempt"] >= 2):
                    raise SystemExit("这个任务已结束，请换任务号")
                attempt = row["attempt"] + 1 if row else 1
                if row:
                    print("沿用上一稿的意见：", row["note"])
                image = drawing(a.task, attempt)
                db.execute("INSERT INTO shots(task,attempt,image) VALUES(?,?,?)",
                           (a.task, attempt, image))
            original = root / f"{a.task:04}-{attempt}.svg"
            original.write_bytes(image)
            (root / "preview.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" width="160" height="80">'
                '<circle cx="80" cy="40" r="28" fill="orange"/></svg>', encoding="utf-8")
            print(original)
        else:
            if not row or row["verdict"] is not None:
                raise SystemExit("没有等待审阅的候选图")
            # 文件名可以改；对照原图的字节，才能发现误选的预览图。
            if hashlib.sha256(a.file.read_bytes()).digest() != hashlib.sha256(row["image"]).digest():
                raise SystemExit("选中的文件与这次候选原图不同")
            db.execute("UPDATE shots SET verdict=?,note=? WHERE task=? AND attempt=?",
                       (a.verdict, a.note, a.task, row["attempt"]))
            print(f'{a.task:04}-{row["attempt"]} {a.verdict}')
```

</details>

程序分成三件事。`make` 制作候选图，`judge` 记录对指定文件的意见，`export` 把已经审过的图整理进目录。SQLite 随 Python 提供，第一次运行时会创建 `gallery/journal.db`。数据库里每一行对应一稿，主键是 `(task, attempt)`。第一个数字代表要画的那张图，第二个数字才是改了几稿。

## 画第一稿，故意选错一次文件

```powershell
py -3 gallery.py make 1
Start-Process .\gallery\0001-1.svg
Start-Process .\gallery\preview.svg
```

浏览器打开的两幅图应该明显不同：`0001-1.svg` 画着花店，右边的招牌文字超出了画布；`preview.svg` 只有一个橙色圆点。这个夸张的差别是特意留给测试的。实际网页的预览和原图往往长得很像，单凭看一眼很难发现拿错文件。

先把预览送去审稿。

```powershell
py -3 gallery.py judge 1 .\gallery\preview.svg pass "同意交付"
```

终端会显示「选中的文件与这次候选原图不同」，任务仍等着审阅。这一步先读所选文件的字节，算出 SHA-256，再和数据库中这一稿原图的摘要比较。之后即使有人把 `preview.svg` 改名为 `0001-1.svg`，内容不符仍会被发现。摘要只能回答文件内容是否相同，招牌有没有画全还得看图。

## 第一次返工沿用任务号

```powershell
py -3 gallery.py judge 1 .\gallery\0001-1.svg retry "招牌文字被右边缘截断，请将文字居中"
py -3 gallery.py make 1
Start-Process .\gallery\0001-2.svg
```

终端会先打印上一稿的意见，再给出 `0001-2.svg`。打开第二稿，招牌已经居中。练习用固定坐标模拟这次修改：画布宽 320 像素，第一稿把文字中心放在横坐标 316，第二稿移到 160。接入自己的绘图程序时，可以从同一条任务记录里取回主题和修改意见，交给程序画下一稿。

这时可以关掉终端，重新进入刚才的 `image-review-lab`，再执行一次 `py -3 gallery.py make 1`。还在等审稿的是第 2 稿，程序从数据库取回相同的原图，文件名仍然是 `0001-2.svg`。要新画另一张构图，用 `make 2`。如果凡是重新启动都把尝试号加一，停电再回来也会被记成一次返工。

## 导出成品，留下不同的处理结果

```powershell
py -3 gallery.py judge 1 .\gallery\0001-2.svg pass "招牌完整可读"
py -3 gallery.py make 2
py -3 gallery.py judge 2 .\gallery\0002-1.svg uncertain "等待确认版式"
py -3 gallery.py export
Get-ChildItem .\gallery\accepted, .\gallery\review, .\gallery\rejected
```

| 打开哪个目录 | 本次练习应有的内容 |
| --- | --- |
| `accepted/` | `0001-2.svg` 和通过意见，交付用这张图 |
| `review/` | `0002-1.svg` 和待确认的问题，交给下一位审阅者 |
| `rejected/` | `0001-1.txt`，保留返工原因 |

练习把原图字节留在 SQLite 里，重新运行 `export` 会按同一批记录写出文件。几幅小图这样处理很方便。实际工作台处理大图时，把文件放在暂存目录，另记任务号、尝试号和文件位置。通过或待复核时移动原图，退稿时留下原因并清掉那次的暂存图。

## 从这个小样接到三个窗口

原项目用 Node.js 和 Playwright 把提示词、生图、审图分成三个本地模拟页。提示词页会把近期构图说明的大小写、空格和标点统一，再找重复。把同一机位换个说法仍可能通过，所以审图时还要对照画面。测试里，审图意见「右手与杯柄粘连」随原提示词回到返工队列；关键部位被遮住、难以判断时，候选图留给人工复核。

和这次练习一样，测试页故意使预览与下载结果不同：页面显示 SVG，下载给出 PNG，审图页逐字节检查收到的附件。固定主题演练经历过一次返工、一张待复核图和一次模拟限额暂停，最终记录五次生成提交、两张合格图。这些是模拟页的结果。

三个窗口之间多了一种本地画图不会遇到的情况：请求可能已经发出，应用却在收到回复前关了。工作台会先保存请求编号，恢复后按原编号找回回复。如果找不到，它会停下来让操作者检查那次提交。入手做自己的图像工具时，先试这两个动作：把一张预览当作原图送进去，然后在候选图生成与审图之间退出。前者能查出文件交接错误，后者能看出应用究竟按哪一稿继续工作。
