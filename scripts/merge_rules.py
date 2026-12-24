#!/usr/bin/env python3
"""将仓库中拆分维护的火绒 6.0 HIPS 自定义规则与自动处理合并为单文件。

输出文件（默认写入 All-in-One/）：
  - all-in-one.json           (tag: hipsuser)
  - all-in-one_自动处理.json   (tag: hipsuser_auto)
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EXCLUDE_DIRS = {"All-in-One", "Personal", "scripts", ".git"}


def normalize_rel(path: Path) -> str:
    try:
        return path.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return str(path)


def should_skip(path: Path, exclude_dirs: set[str], exclude_paths: set[str]) -> bool:
    rel = path.relative_to(REPO_ROOT)
    if any(part in exclude_dirs for part in rel.parts[:-1]):
        return True
    rel_posix = rel.as_posix()
    return rel_posix in exclude_paths


def auto_item_key(item: dict[str, Any]) -> tuple[Any, ...]:
    return (
        item.get("montype"),
        item.get("action_type"),
        item.get("treatment"),
        str(item.get("res_path", "")).lower(),
        str(item.get("res_cmdline", "")).lower(),
        str(item.get("cmdline", "")).lower(),
        str(item.get("p_cmdline", "")).lower(),
    )


def merge_rules(include_personal: bool = False, extra_excludes: list[str] | None = None) -> tuple[dict[str, Any], dict[str, Any], dict[str, int]]:
    exclude_dirs = set(DEFAULT_EXCLUDE_DIRS)
    if include_personal:
        exclude_dirs.discard("Personal")

    exclude_paths: set[str] = set()
    for item in extra_excludes or []:
        norm = item.replace("\\", "/").strip("/")
        if norm.endswith(".json"):
            exclude_paths.add(norm)
        else:
            exclude_dirs.add(norm)

    merged_rules: list[dict[str, Any]] = []
    seen_ids: dict[int, str] = {}

    # proc_lower -> (canonical_proc, {pproc_lower -> (canonical_pproc, list[item], set[key])})
    auto_buckets: dict[str, tuple[str, dict[str, tuple[str, list[dict[str, Any]], set[tuple[Any, ...]]]]]] = {}

    main_file_count = 0
    auto_file_count = 0

    for json_path in sorted(REPO_ROOT.rglob("*.json")):
        if should_skip(json_path, exclude_dirs, exclude_paths):
            continue

        rel_str = normalize_rel(json_path)
        data = json.loads(json_path.read_text(encoding="utf-8-sig"))
        ver = data.get("ver")
        tag = data.get("tag")
        if ver != "6.0":
            raise ValueError(f"{rel_str}: 不支持的规则版本 ver={ver!r}")

        if tag == "hipsuser":
            main_file_count += 1
            for rule in data.get("data", []):
                rid = rule["id"]
                if rid in seen_ids:
                    raise ValueError(f"规则 ID 冲突 ({rid}): {rel_str} 与 {seen_ids[rid]}")
                seen_ids[rid] = rel_str
                merged_rules.append(rule)

        elif tag == "hipsuser_auto":
            auto_file_count += 1
            for proc, pmap in data.get("data", {}).items():
                proc_l = proc.lower()
                if proc_l not in auto_buckets:
                    auto_buckets[proc_l] = (proc, {})
                _, pproc_map = auto_buckets[proc_l]

                for pproc, items in pmap.items():
                    pproc_l = pproc.lower()
                    if pproc_l not in pproc_map:
                        pproc_map[pproc_l] = (pproc, [], set())
                    _, bucket_items, bucket_keys = pproc_map[pproc_l]

                    for item in items:
                        k = auto_item_key(item)
                        if k not in bucket_keys:
                            bucket_keys.add(k)
                            bucket_items.append(item)
        else:
            raise ValueError(f"{rel_str}: 未知 tag={tag!r}")

    merged_rules.sort(key=lambda r: r["id"])

    merged_auto_data: dict[str, dict[str, list[dict[str, Any]]]] = {}
    auto_item_count = 0
    for _, (proc, pproc_map) in auto_buckets.items():
        merged_auto_data[proc] = {}
        for _, (pproc, items, _) in pproc_map.items():
            merged_auto_data[proc][pproc] = items
            auto_item_count += len(items)

    hipsuser_doc = {
        "ver": "6.0",
        "tag": "hipsuser",
        "data": merged_rules,
    }
    hipsuser_auto_doc = {
        "ver": "6.0",
        "tag": "hipsuser_auto",
        "data": merged_auto_data,
    }
    stats = {
        "main_files": main_file_count,
        "auto_files": auto_file_count,
        "rules": len(merged_rules),
        "auto_procs": len(merged_auto_data),
        "auto_items": auto_item_count,
    }
    return hipsuser_doc, hipsuser_auto_doc, stats


def main() -> None:
    parser = argparse.ArgumentParser(description="合并火绒 6.0 自定义防护规则与自动处理为 All-in-One 文件")
    parser.add_argument(
        "-o",
        "--output-dir",
        default="All-in-One",
        help="输出目录（相对于仓库根目录，默认: All-in-One）",
    )
    parser.add_argument(
        "--include-personal",
        action="store_true",
        help="同时合并 Personal/ 目录下的个人环境规则（默认排除）",
    )
    parser.add_argument(
        "--exclude",
        nargs="*",
        default=[],
        help="额外排除的目录名或相对路径（例如: Network/DNS保护.json Steam）",
    )
    args = parser.parse_args()

    out_dir = Path(args.output_dir)
    if not out_dir.is_absolute():
        out_dir = REPO_ROOT / out_dir

    extra_excludes = list(args.exclude)
    try:
        rel_out = out_dir.resolve().relative_to(REPO_ROOT.resolve())
        if rel_out.parts:
            extra_excludes.append(rel_out.parts[0])
    except ValueError:
        pass

    hipsuser_doc, hipsuser_auto_doc, stats = merge_rules(
        include_personal=args.include_personal,
        extra_excludes=extra_excludes,
    )

    out_dir.mkdir(parents=True, exist_ok=True)

    main_out = out_dir / "all-in-one.json"
    auto_out = out_dir / "all-in-one_自动处理.json"

    main_out.write_text(
        json.dumps(hipsuser_doc, ensure_ascii=False, indent=4) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    auto_out.write_text(
        json.dumps(hipsuser_auto_doc, ensure_ascii=False, indent=4) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    print(
        f"合并完成: {stats['main_files']} 个主规则文件 ({stats['rules']} 条规则) -> {normalize_rel(main_out)}\n"
        f"         {stats['auto_files']} 个自动处理文件 ({stats['auto_procs']} 个进程, {stats['auto_items']} 条记录) -> {normalize_rel(auto_out)}"
    )


if __name__ == "__main__":
    main()
