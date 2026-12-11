#!/usr/bin/env python3
"""將試算表匯出的 CSV 轉換並同步為 AI Agent 專用的 108 課綱知識庫。"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover
    yaml = None

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = REPO_ROOT / "data" / "default_curriculum.csv"
INDEX_DIR = REPO_ROOT / "_index"
SKELETON_MARKER = "<!-- AUTO-GENERATED-SKELETON: 若已人工補充內容，請移除此行以防止被腳本覆蓋 -->"

# 常見章節與主題的語意化英文路徑對照
CHAPTER_SLUG_MAP = {
    "緒論": ("00", "scientific-method"),
    "跨科主題": ("99", "cross-disciplinary"),
    "1": ("01", "biology-basics"),
    "2": ("02", "nutrition-and-genetics"),
    "3": ("03", "transport-and-evolution"),
    "4": ("04", "coordination-and-ecology"),
    "5": ("05", "homeostasis-and-conservation"),
}

CONCEPT_SLUG_MAP = {
    "探究自然的科學方法": "scientific-method",
    "生物與生命現象": "life-phenomena",
    "動植物細胞構造": "cell-structure",
    "物質進出細胞的方式": "membrane-transport",
    "光合作用": "photosynthesis",
    "細胞分裂與減數分裂": "cell-and-meiotic-division",
    "基因與遺傳": "genes-and-inheritance",
    "能量的流動與物質的循環": "energy-flow-and-carbon-cycle",
}

CURRICULUM_CODE_MAP = {
    "探究自然的科學方法": ["po-IV-1", "po-IV-2", "pe-IV-1"],
    "生物與生命現象": ["Da-IV-2", "Fc-IV-1"],
    "動植物細胞構造": ["Da-IV-1", "Da-IV-2"],
    "物質進出細胞的方式": ["Da-IV-1", "Fc-IV-2"],
    "光合作用": ["Bc-IV-3", "Bc-IV-4"],
    "細胞分裂與減數分裂": ["Da-IV-4", "Ga-IV-1"],
    "基因與遺傳": ["Ga-IV-1", "Ga-IV-6"],
    "能量的流動與物質的循環": ["Bd-IV-1", "Bd-IV-2", "Bd-IV-3"],
}


def slugify_topic(topic: str, fallback_idx: int) -> str:
    if topic in CONCEPT_SLUG_MAP:
        return CONCEPT_SLUG_MAP[topic]
    ascii_part = re.sub(r"[^a-zA-Z0-9]+", "-", topic).strip("-").lower()
    return ascii_part or f"topic-{fallback_idx:02d}"


def dump_frontmatter(data: dict[str, object]) -> str:
    if yaml is not None:
        dumped = yaml.safe_dump(data, allow_unicode=True, sort_keys=False).strip()
        return f"---\n{dumped}\n---"

    lines = ["---"]
    for key, val in data.items():
        if isinstance(val, list):
            lines.append(f"{key}:")
            for item in val:
                lines.append(f"  - \"{item}\"")
        else:
            lines.append(f"{key}: \"{val}\"")
    lines.append("---")
    return "\n".join(lines)


def write_if_not_customized(path: Path, content: str) -> bool:
    """若檔案不存在，或仍保留預設骨架標記，才寫入；否則保留人為補充內容。"""
    if path.exists():
        existing = path.read_text(encoding="utf-8")
        if SKELETON_MARKER not in existing:
            return False
    path.write_text(content, encoding="utf-8")
    return True


def build_labs_skeleton(unit_id: str, topic: str) -> str:
    return (
        f"{SKELETON_MARKER}\n\n"
        f"# {topic} — 探索活動與實驗規格\n\n"
        f"- **對應單元**：`{unit_id}`\n\n"
        "## 實驗設計與變因\n"
        "- **操縱變因**：\n"
        "- **應變變因**：\n"
        "- **控制變因**：\n\n"
        "## 常見實驗誤差與注意事項\n"
        "- （待補充）\n"
    )


def build_misconceptions_skeleton(unit_id: str, topic: str) -> str:
    return (
        f"{SKELETON_MARKER}\n\n"
        f"# {topic} — 迷思概念與誘答選項庫\n\n"
        f"- **對應單元**：`{unit_id}`\n\n"
        "## 常見迷思概念\n"
        "1. **迷思**：（待補充）\n"
        "   - **正確觀念**：請依據 `textbook.md` 課本敘述澄清。\n"
        "   - **命題誘答建議**：\n"
    )


def sync(input_path: Path) -> None:
    if not input_path.exists():
        raise FileNotFoundError(f"找不到輸入檔案：{input_path}")

    with input_path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        raise ValueError("輸入 CSV 沒有任何資料列。")

    curriculum_rows: list[dict[str, str]] = []
    graph_nodes: list[dict[str, object]] = []
    graph_edges: list[dict[str, str]] = []
    prev_unit_id: str | None = None

    for idx, row in enumerate(rows, start=1):
        semester = (row.get("冊") or "上").strip()
        chapter = (row.get("章") or "1").strip()
        section = (row.get("節") or "1").strip()
        topic = (row.get("概念") or f"單元{idx}").strip()
        content = (row.get("課文重點整理") or "").strip()

        grade = (row.get("年級") or "07").strip().zfill(2)
        subject = (row.get("科目") or "生物").strip()
        sem_code = "a" if semester == "上" else "b"

        ch_num, _ = CHAPTER_SLUG_MAP.get(chapter, (chapter.zfill(2), f"ch{chapter}"))
        topic_slug = slugify_topic(topic, idx)
        unit_id = f"bio-{int(grade)}{sem_code}-ch{ch_num}-{section.zfill(2)}-{topic_slug}"
        unit_dir = REPO_ROOT / f"grade-{grade}" / f"unit-{ch_num}-{topic_slug}"
        unit_dir.mkdir(parents=True, exist_ok=True)

        codes = CURRICULUM_CODE_MAP.get(topic, ["Da-IV-1"])
        prereqs = [prev_unit_id] if prev_unit_id else []

        frontmatter = dump_frontmatter(
            {
                "unit_id": unit_id,
                "grade": int(grade),
                "semester": semester,
                "subject": subject,
                "chapter": chapter,
                "section": section,
                "topic": topic,
                "curriculum_codes": codes,
                "prerequisites": prereqs,
            }
        )

        textbook_md = (
            f"{frontmatter}\n\n"
            f"# {topic}\n\n"
            f"> 冊別：{semester}冊｜章節：{chapter}-{section}｜科目：{subject}\n\n"
            f"## 課文重點整理\n\n"
            f"{content}\n"
        )
        textbook_path = unit_dir / "textbook.md"
        textbook_path.write_text(textbook_md, encoding="utf-8")

        write_if_not_customized(unit_dir / "labs.md", build_labs_skeleton(unit_id, topic))
        write_if_not_customized(
            unit_dir / "misconceptions.md", build_misconceptions_skeleton(unit_id, topic)
        )

        rel_path = textbook_path.relative_to(REPO_ROOT).as_posix()
        curriculum_rows.append(
            {
                "unit_id": unit_id,
                "grade": str(int(grade)),
                "semester": semester,
                "subject": subject,
                "chapter": f"{chapter}-{section}",
                "topic": topic,
                "curriculum_codes": ";".join(codes),
                "file_path": rel_path,
            }
        )

        graph_nodes.append(
            {
                "unit_id": unit_id,
                "grade": int(grade),
                "semester": semester,
                "topic": topic,
                "curriculum_codes": codes,
            }
        )
        if prev_unit_id:
            graph_edges.append(
                {
                    "from": prev_unit_id,
                    "to": unit_id,
                    "relation": "prerequisite",
                }
            )
        prev_unit_id = unit_id

    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    map_path = INDEX_DIR / "curriculum_map.csv"
    fieldnames = [
        "unit_id",
        "grade",
        "semester",
        "subject",
        "chapter",
        "topic",
        "curriculum_codes",
        "file_path",
    ]
    with map_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(curriculum_rows)

    graph_path = INDEX_DIR / "concept_graph.json"
    graph_data = {
        "version": "1.0",
        "nodes": graph_nodes,
        "edges": graph_edges,
    }
    graph_path.write_text(
        json.dumps(graph_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(f"同步完成：共處理 {len(curriculum_rows)} 個單元。")
    print(f"- 總索引：{map_path.relative_to(REPO_ROOT)}")
    print(f"- 概念圖：{graph_path.relative_to(REPO_ROOT)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="從試算表 CSV 同步 108 課綱知識庫")
    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT,
        help=f"輸入 CSV 檔案路徑（預設：{DEFAULT_INPUT}）",
    )
    args = parser.parse_args()
    sync(args.input)


if __name__ == "__main__":
    main()
