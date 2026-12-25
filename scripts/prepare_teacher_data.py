# -*- coding: utf-8 -*-
"""把老师下发的 person.csv / movie.csv / produce.csv 规范化为 UTF-8 导入副本。

原文件 facts（只读检查）：
- person.csv: 第一行 LABEL=person，第二行字段类型说明，其后 665 条人物；其中 4 行含非 UTF-8 字节，
  另有若干人名在源文件中已经出现 “??” / “?3” 等转码损坏。
- movie.csv: 第一行 LABEL=movie，第二行字段类型说明，其后 54 条电影。
- produce.csv: 无表头，60 行两列，(人物 id, 电影 id)，没有缺失端点。

这里只修复人名中的重音字符（按演员/电影人的通行英文拼写），不修改 id、born、URL、
电影字段、关系端点或任何统计口径。其余一行不改。
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path

# 源文件使用 GBK/Windows 转码错误后留下的破损重音字符；只修复显示名。
NAME_FIX = {
    "521": "Aldo Giuffrè",
    "761": "Miloš Forman",
    "1125": "Michael Peña",
    "1127": "Elisabeth Röhm",
    "1132": "Saïd Taghmaoui",
    "1246": "Ciarán Hinds",
    "1297": "Alfonso Cuarón",
    "1299": "Jonás Cuarón",
    "1421": "José Padilha",
    "1604": "Jean-Marc Vallée",
    "1862": "Beyoncé Knowles",
    "2062": "Stellan Skarsgård",
    "2238": "Ingrid Bolsø Berdal",
    "2239": "Zoë Bell",
    "2507": "Sebastian Roché",
    "2887": "Chloë Grace Moretz",
    "3682": "Andy García",
}


def load_rows(src: Path):
    raw = src.read_bytes()
    text_lines = []
    for line in raw.splitlines():
        try:
            text_lines.append(line.decode("utf-8"))
        except UnicodeDecodeError:
            # 仅让人名中的重音字节不阻断 csv 读取；后面会按 id 用 NAME_FIX 规范显示名。
            text_lines.append(line.decode("latin-1"))
    return raw, list(csv.reader(io.StringIO("\n".join(text_lines))))


def write_csv(path: Path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default=r"D:\cxdownload")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "data"))
    args = ap.parse_args()
    src = Path(args.source)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    _, person_all = load_rows(src / "person.csv")
    _, movie_all = load_rows(src / "movie.csv")
    _, produce = load_rows(src / "produce.csv")

    assert person_all[0] == ["LABEL=person"]
    assert movie_all[0] == ["LABEL=movie"]
    person = []
    fixed = 0
    for row in person_all[2:]:
        if row[0] in NAME_FIX:
            if row[1] != NAME_FIX[row[0]]:
                fixed += 1
            row[1] = NAME_FIX[row[0]]
        person.append(row)
    movie = movie_all[2:]

    assert len(person) == 665 and all(len(r) == 4 for r in person)
    assert len(movie) == 54 and all(len(r) == 7 for r in movie)
    assert len(produce) == 60 and all(len(r) == 2 for r in produce)
    pid = {r[0] for r in person}
    mid = {r[0] for r in movie}
    assert len(pid) == len(person) and len(mid) == len(movie)
    assert all(a in pid and b in mid for a, b in produce)
    assert len({tuple(r) for r in produce}) == len(produce)

    # 写出：保留老师文件前两行 LABEL/类型说明作为元数据，属性值用 UTF-8、标准 CSV 引号。
    write_csv(out / "person.csv", [["LABEL=person"], person_all[1]] + person)
    write_csv(out / "movie.csv", [["LABEL=movie"], movie_all[1]] + movie)
    write_csv(out / "produce.csv", produce)

    # 用标准 csv 再读一遍，确认规范副本可以被无错误解析。
    for fn, n, cols in [("person.csv", 665, 4), ("movie.csv", 54, 7), ("produce.csv", 60, 2)]:
        rows = list(csv.reader(io.StringIO((out / fn).read_text(encoding="utf-8"))))
        data = rows[2:] if fn != "produce.csv" else rows
        assert len(data) == n and all(len(r) == cols for r in data)
        assert "\ufffd" not in (out / fn).read_text(encoding="utf-8")

    cnt_person = Counter(r[0] for r in produce)
    cnt_movie = Counter(r[1] for r in produce)
    producers = [(r[1], cnt_person[r[0]]) for r in person if r[0] in cnt_person]
    top_producers = sorted(producers, key=lambda x: (-x[1], x[0]))[:10]
    rating = {}
    for rate in sorted({r[6] for r in movie}):
        ds = [int(r[5]) for r in movie if r[6] == rate]
        rating[rate] = {"movies": len(ds), "avg_duration": round(sum(ds) / len(ds), 2)}
    manifest = {
        "source": "teacher-provided files (person.csv, movie.csv, produce.csv)",
        "counts": {"person": len(person), "movie": len(movie), "produce": len(produce)},
        "unique_ids": {"person": len(pid), "movie": len(mid)},
        "unique_produce_pairs": len({tuple(r) for r in produce}),
        "persons_with_produce": len(cnt_person),
        "movies_with_produce": len(cnt_movie),
        "isolated_person": len(person) - len(cnt_person),
        "isolated_movie": len(movie) - len(cnt_movie),
        "name_accent_fixes": fixed,
        "top_producers": top_producers,
        "rating_stats": rating,
        "sha256": {fn: hashlib.sha256((out / fn).read_bytes()).hexdigest()
                   for fn in ["person.csv", "movie.csv", "produce.csv"]},
    }
    (Path(__file__).resolve().parents[1] / "artifacts" / "dataset_validation.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
