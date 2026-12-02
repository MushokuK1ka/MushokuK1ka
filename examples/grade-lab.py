"""An offline exercise using three fictional submissions. Run in an empty directory."""

import argparse
import csv
import hashlib
import io
import json
import re
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from docx import Document
from openpyxl import Workbook


SOURCE = Path("submissions.zip")
RUBRIC = Path("rubric.json")
RUN = Path("batch")
HEADER = ["编号", "状态", "实现扣分", "测试扣分", "依据或复核原因"]
HEADING = "五、实验过程"


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def initialize():
    if SOURCE.exists() or RUBRIC.exists() or RUN.exists():
        raise ValueError("请在新的练习目录运行 init。")
    samples = [
        ("01-首次/00000001-学生甲.docx", HEADING,
         ["学生甲的记录：插入前检查 1 ≤ pos ≤ n + 1。若越界就返回失败，原表不动；否则从表尾起向右移动元素。",
          "[10, 30] 在位置 2 插入 20，得到 [10, 20, 30]。"]),
        ("02-补交/00000001-学生甲.docx", HEADING,
         ["补充测试：[10, 30] 在位置 3 插入 40，得到 [10, 30, 40]。"]),
        ("01-首次/00000002-学生乙.docx", "实验步骤",
         ["在位置 0 插入元素，程序返回失败。"]),
    ]
    with ZipFile(SOURCE, "x") as archive:
        for filename, heading, paragraphs in samples:
            doc = Document()
            doc.add_heading("顺序表插入", level=1)
            doc.add_paragraph("实验封面")
            doc.add_heading(heading, level=2)
            for paragraph in paragraphs:
                doc.add_paragraph(paragraph)
            stream = io.BytesIO()
            doc.save(stream)
            archive.writestr(filename, stream.getvalue())
    write_json(RUBRIC, {"实现扣分": 60, "测试扣分": 40})
    print("已生成 submissions.zip（3 份虚构报告）和 rubric.json。")


def fingerprint():
    return hashlib.sha256(RUBRIC.read_bytes()).hexdigest()


def prepare():
    if RUN.exists():
        raise ValueError("batch 已存在。要重新编号或改标准，请另建练习目录。")
    rubric = read_json(RUBRIC)
    if set(rubric) != set(HEADER[2:4]) or any(type(v) is not int or v < 0 for v in rubric.values()) or sum(rubric.values()) != 100:
        raise ValueError("两项分值须为非负整数，合计 100。")
    with TemporaryDirectory(dir=".") as temp, ZipFile(SOURCE) as archive:
        staged = Path(temp) / "batch"
        review, private = staged / "review", staged / "private"
        review.mkdir(parents=True)
        private.mkdir()
        groups = {}
        for member in sorted(archive.namelist()):
            if member.endswith("/"):
                continue
            match = re.fullmatch(r"(\d{8})-(学生[甲乙])\.docx", PurePosixPath(member).name)
            if not match:
                raise ValueError("本教学程序只处理 init 生成的虚构报告。")
            student_id, name = match.groups()
            # 学号相同的附件归入同一组，补件保留下来，成绩只记一行。
            groups.setdefault(student_id, []).append((member, name))
        mapping, issues = {}, {}
        for index, (student_id, files) in enumerate(sorted(groups.items()), 1):
            ref = f"R{index:04d}"
            mapping[ref] = student_id
            issues[ref] = []
            for seq, (member, name) in enumerate(files, 1):
                doc = Document(io.BytesIO(archive.read(member)))
                lines = [p.text.strip() for p in doc.paragraphs]
                if HEADING not in lines or not any(lines[lines.index(HEADING) + 1:]):
                    # 把提取问题交给教师复核；仍保留这名学生的评阅号。
                    issues[ref].append(f"附件 {seq} 缺少指定章节或正文")
                    continue
                text = "\n".join(lines[lines.index(HEADING) + 1:])
                text = text.replace(student_id, "〔学号〕").replace(name, "〔姓名〕")
                (review / f"{ref}-{seq:02d}.txt").write_text(text, encoding="utf-8")
        write_json(private / "student-map.json", mapping)
        write_json(review / "batch.json", {"rubric_sha256": fingerprint(), "issues": issues})
        with (review / "grades.csv").open("x", encoding="utf-8-sig", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(HEADER)
            for ref in mapping:
                writer.writerow([ref, "待评", "", "", ""])
        staged.rename(RUN)
    print(f"已将 {sum(map(len, groups.values()))} 份附件归入 {len(mapping)} 个编号。请编辑 batch/review/grades.csv。")


def export():
    review, private = RUN / "review", RUN / "private"
    batch, rubric = read_json(review / "batch.json"), read_json(RUBRIC)
    # 评完分后改过扣分标准，旧成绩就不能按新标准导出。
    if fingerprint() != batch["rubric_sha256"]:
        raise ValueError("评分标准自 prepare 后已改变。请恢复原标准或另建批次。")
    mapping = read_json(private / "student-map.json")
    with (review / "grades.csv").open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != HEADER:
            raise ValueError("请保留 grades.csv 原表头。")
        records = list(reader)
    refs = [row["编号"] for row in records]
    if len(refs) != len(mapping) or set(refs) != set(mapping):
        raise ValueError("成绩行须覆盖本批次全部编号，每个编号只出现一次。")
    book = Workbook()
    sheet = book.active
    sheet.title = "评分结果"
    sheet.append(["学号", "分数", "扣分点", "评语"])
    for row in sorted(records, key=lambda r: r["编号"]):
        ref, status, note = row["编号"], row["状态"], row[HEADER[4]]
        amounts = [row[key] for key in HEADER[2:4]]
        if not note or not note.strip() or None in row:
            raise ValueError(f"{ref} 缺少说明或列数不符。")
        if status == "复核" and amounts == ["", ""]:
            # None 会留下空单元格；填 0 会影响平均分。
            score, deductions = None, ""
        elif status == "已评" and not batch["issues"][ref]:
            if any(not value or not value.isascii() or not value.isdecimal() or int(value) > rubric[key]
                   for key, value in zip(HEADER[2:4], amounts)):
                raise ValueError(f"{ref} 的扣分必须是分项范围内的整数。")
            score = 100 - sum(map(int, amounts))
            deductions = "；".join(f"{key} {value}" for key, value in zip(HEADER[2:4], amounts) if int(value))
        else:
            raise ValueError(f"{ref} 状态与材料不符，有提取问题时请填复核并留空扣分。")
        sheet.append([mapping[ref], score, deductions, note])
        # 文本格式保住学号前导零，也避免 Excel 把评语当成公式。
        sheet.cell(sheet.max_row, 1).data_type = "s"
        sheet.cell(sheet.max_row, 4).data_type = "s"
    dest = private / "评分结果.xlsx"
    with TemporaryDirectory(dir=private) as temp:
        ready = Path(temp) / dest.name
        book.save(ready)
        ready.replace(dest)
    print(f"已写入 {dest}，共 {len(records)} 行。")


if __name__ == "__main__":
    actions = {"init": initialize, "prepare": prepare, "export": export}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=actions)
    try:
        actions[parser.parse_args().action]()
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")
