#!/usr/bin/env python3
import os
import re
import argparse

def rename_npy(dir_path: str, dry_run: bool = False):
    pat = re.compile(r"^(?P<prefix>frame_)(?P<num>\d+)(?P<suffix>\.npy)$")
    files = sorted(os.listdir(dir_path))

    # 匹配到的源文件完整路径集合（用于判断冲突是否可通过两阶段重命名解决）
    src_set = set()
    mappings = []  # (src, dst)

    for fname in files:
        m = pat.match(fname)
        if not m:
            continue
        num_str = m.group("num")
        try:
            new_idx = max(int(num_str) - 1, 0)
        except ValueError:
            continue

        new_name = f"{m.group('prefix')}{str(new_idx).zfill(6)}{m.group('suffix')}"
        if new_name == fname:
            continue

        src = os.path.join(dir_path, fname)
        dst = os.path.join(dir_path, new_name)
        src_set.add(src)
        mappings.append((src, dst))

    # 过滤掉与非参与重命名文件的目标冲突
    filtered = []
    skipped_conflicts = 0
    for src, dst in mappings:
        if os.path.exists(dst) and dst not in src_set:
            print(f"[SKIP] 目标已存在且不参与重命名，跳过: {os.path.basename(src)} -> {os.path.basename(dst)}")
            skipped_conflicts += 1
            continue
        filtered.append((src, dst))

    if not filtered:
        if skipped_conflicts:
            print("存在与现有文件冲突的目标名，已全部跳过。")
        else:
            print("没有可重命名的文件。")
        return

    print(f"将重命名 {len(filtered)} 个文件（先减一再补足6位）：")
    for src, dst in filtered:
        print(f"{os.path.basename(src)} -> {os.path.basename(dst)}")

    if dry_run:
        print("干跑模式(dry-run)，未做任何修改。")
        return

    # 两阶段重命名，避免链式覆盖冲突
    tmps = []
    for i, (src, _dst) in enumerate(filtered):
        if not os.path.exists(src):
            continue
        tmp = os.path.join(dir_path, f".tmp_ren_{i}_{os.path.basename(src)}")
        os.rename(src, tmp)
        tmps.append((tmp, _dst))

    for tmp, dst in tmps:
        # 若此刻仍存在目标冲突（极端情况），则跳过该项
        if os.path.exists(dst):
            print(f"[SKIP] 重命名阶段检测到目标存在，跳过: {os.path.basename(tmp)} -> {os.path.basename(dst)}")
            continue
        os.rename(tmp, dst)

    print("重命名完成。")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", help="包含 .npy 文件的目录")
    ap.add_argument("--dry-run", action="store_true", help="只显示将要做的修改，不实际执行")
    args = ap.parse_args()
    rename_npy(args.dir, dry_run=args.dry_run)