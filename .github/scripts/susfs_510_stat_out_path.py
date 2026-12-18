#!/usr/bin/env python3
"""Adapt 50_add_susfs_in_gki-android12-5.10.patch for 5.10.276+ fs/stat.c.

5.10.276 added `if (error) goto out_path;` after `vfs_getattr()` in
`vfs_statx()`, which causes Hunk #6 of `fs/stat.c` to reject. When the
target tree has those lines, insert them as context in the patch hunk and
bump the hunk line counts.
"""

import re
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 3:
        print(
            "usage: susfs_510_stat_out_path.py <kernel/common> <patch-file>",
            file=sys.stderr,
        )
        return 1

    kernel_dir = Path(sys.argv[1])
    patch_path = Path(sys.argv[2])

    stat_c = kernel_dir / "fs" / "stat.c"
    if not stat_c.is_file():
        return 0

    stat_text = stat_c.read_text(encoding="utf-8", errors="replace")
    needle = (
        "\terror = vfs_getattr(&path, stat, request_mask, flags);\n"
        "\tif (error)\n"
        "\t\tgoto out_path;\n"
        "\tstat->mnt_id = real_mount(path.mnt)->mnt_id;"
    )
    if needle not in stat_text:
        return 0

    patch_text = patch_path.read_text(encoding="utf-8", errors="replace")
    old_ctx = (
        " \terror = vfs_getattr(&path, stat, request_mask, flags);\n"
        "+#ifdef CONFIG_KSU_SUSFS_SUS_KSTAT"
    )
    new_ctx = (
        " \terror = vfs_getattr(&path, stat, request_mask, flags);\n"
        " \tif (error)\n"
        " \t\tgoto out_path;\n"
        "+#ifdef CONFIG_KSU_SUSFS_SUS_KSTAT"
    )
    if old_ctx not in patch_text:
        return 0

    # Update the hunk header immediately preceding this context.
    hunk_re = re.compile(
        r"(@@ -(\d+),(\d+) \+(\d+),(\d+) @@ static int vfs_statx\([^\n]*\n"
        r"(?:(?!@@ )[\s\S])*?)"
        + re.escape(old_ctx)
    )

    def _repl(m: re.Match) -> str:
        prefix = m.group(1)
        old_start, old_cnt, new_start, new_cnt = (
            int(m.group(2)),
            int(m.group(3)),
            int(m.group(4)),
            int(m.group(5)),
        )
        new_hdr = f"@@ -{old_start},{old_cnt + 2} +{new_start},{new_cnt + 2} @@"
        old_hdr = f"@@ -{old_start},{old_cnt} +{new_start},{new_cnt} @@"
        return prefix.replace(old_hdr, new_hdr, 1) + new_ctx

    updated, count = hunk_re.subn(_repl, patch_text, count=1)
    if count == 0:
        return 0

    patch_path.write_text(updated, encoding="utf-8")
    print("[*] adapted fs/stat.c hunk for 5.10.276+ out_path check")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
