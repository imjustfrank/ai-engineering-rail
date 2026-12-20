"""Self-contained C++ language pack runner for `ai-engineering-rail` (`rail`).

Uses Python 3.9+ standard library only (zero third-party dependencies).
Provides centralized formatting and a 6-step 0-Token deterministic check pipeline:
  1. clang-format (project non-symlink override > plugin default; [skip] if missing)
  2. build (cmake preferred; automatic clang++/g++ C++20 fallback)
  3. incremental clang-tidy (expands header edits to dependent .cpp; [skip] if unavailable)
  4. unit tests (ctest preferred; fallback to executing build/*_test)
  5. C++ git-diff test anti-tamper guard (ALLOW_TEST_MODIFY=1 escape hatch)
  6. optional .harness/arch-check.py hook
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

LANG = "cpp"
IDE_RULE_FILES: tuple[str, ...] = (".clang-format", ".clang-tidy")

HEADER_EXTS: frozenset[str] = frozenset({".h", ".hh", ".hpp", ".hxx"})
SOURCE_EXTS: frozenset[str] = frozenset({".c", ".cc", ".cpp", ".cxx"})
ALL_CPP_EXTS: frozenset[str] = HEADER_EXTS | SOURCE_EXTS

MARKER_FILES: tuple[str, ...] = ("CMakeLists.txt", "meson.build", "compile_commands.json")
IGNORED_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".harness",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".venv",
        "__pycache__",
        "build",
        "cmake-build-debug",
        "cmake-build-release",
        "dist",
        "node_modules",
        "out",
        "venv",
    }
)

MAIN_FUNC_RE = re.compile(r"\bint\s+main\s*\(")
INCLUDE_RE = re.compile(r'^\s*#\s*include\s*[<"]([^">]+)[">]', re.MULTILINE)
DELETED_CPP_ASSERT_RE = re.compile(r"^-\s*(?:(?:std::)?assert\b|(?:EXPECT|ASSERT)_[A-Z0-9_]+\b)")
ADDED_CPP_SKIP_RE = re.compile(r"^\+.*(?:DISABLED_|GTEST_SKIP\b)")


def _iter_files(root: Path, exts: frozenset[str]) -> list[Path]:
    """Recursively collect files under root matching exts, skipping build/vendor dirs."""
    if not root.exists():
        return []
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_DIRS)
        base = Path(dirpath)
        for name in sorted(filenames):
            path = base / name
            if path.suffix.lower() in exts:
                found.append(path)
    return found


def _resolve_rule_file(project_dir: Path, resources_dir: Path, filename: str) -> Path | None:
    """Prefer a real (non-symlink) project override; otherwise fall back to plugin resources."""
    local = project_dir / filename
    if local.exists() and not local.is_symlink():
        return local
    bundled = resources_dir / filename
    if bundled.exists():
        return bundled
    return None


def _run_cmd(cmd: list[str], cwd: Path) -> int:
    proc = subprocess.run(cmd, cwd=cwd, check=False)
    return proc.returncode


def detect(project_dir: Path) -> bool:
    """Return True if project_dir appears to be a C/C++ project."""
    for marker in MARKER_FILES:
        if (project_dir / marker).exists():
            return True
    return bool(_iter_files(project_dir, ALL_CPP_EXTS))


def run_format(project_dir: Path, resources_dir: Path, *, write: bool) -> int:
    """Run clang-format in check or in-place write mode."""
    files = _iter_files(project_dir, ALL_CPP_EXTS)
    if not files:
        print("[cpp][format][skip] 未发现 C/C++ 源文件，跳过格式检查。")
        return 0

    formatter = shutil.which("clang-format")
    if not formatter:
        print("[cpp][format][skip] 未安装 clang-format，跳过格式检查。")
        return 0

    cfg = _resolve_rule_file(project_dir, resources_dir, ".clang-format")
    style_arg = f"--style=file:{cfg}" if cfg is not None else "--style=file"
    rel_files = [str(p.relative_to(project_dir)) for p in files]

    if write:
        cmd = [formatter, "-i", style_arg, *rel_files]
    else:
        cmd = [formatter, "--dry-run", "-Werror", style_arg, *rel_files]

    rc = _run_cmd(cmd, cwd=project_dir)
    if rc == 0:
        action = "格式化完成" if write else "格式检查通过"
        print(f"[cpp][format] OK: {action} ({len(rel_files)} 个文件)。")
    return rc


def _has_main(path: Path) -> bool:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False
    return bool(MAIN_FUNC_RE.search(text))


def _is_test_source(path: Path) -> bool:
    stem = path.stem.lower()
    return stem.endswith("_test") or stem.startswith("test_")


def _build_with_fallback(project_dir: Path) -> int:
    """Fallback C++20 build using clang++/g++ when cmake or CMakeLists.txt is unavailable."""
    src_dir = project_dir / "src"
    tests_dir = project_dir / "tests"
    include_dir = project_dir / "include"

    src_files = _iter_files(src_dir, SOURCE_EXTS) if src_dir.exists() else []
    test_files = (
        [p for p in _iter_files(tests_dir, SOURCE_EXTS) if _is_test_source(p)]
        if tests_dir.exists()
        else []
    )

    if not src_files and not test_files:
        root_srcs = [
            p for p in sorted(project_dir.iterdir()) if p.is_file() and p.suffix in SOURCE_EXTS
        ]
        src_files = [p for p in root_srcs if not _is_test_source(p)]
        test_files = [p for p in root_srcs if _is_test_source(p)]

    if not src_files and not test_files:
        print("[cpp][build][skip] 未发现可编译的 C/C++ 源文件，跳过构建。")
        return 0

    compiler = shutil.which("clang++") or shutil.which("g++")
    if not compiler:
        print("[cpp][build] 未安装 cmake、clang++ 或 g++，无法构建。", file=sys.stderr)
        return 1

    build_dir = project_dir / "build"
    build_dir.mkdir(parents=True, exist_ok=True)

    base_flags = [
        compiler,
        "-std=c++20",
        "-Wall",
        "-Wextra",
        "-Wpedantic",
        "-Werror",
    ]
    if src_dir.exists():
        base_flags.append("-Isrc")
    if include_dir.exists():
        base_flags.append("-Iinclude")

    entry_srcs = [p for p in src_files if _has_main(p)]
    lib_srcs = [p for p in src_files if p not in entry_srcs]
    lib_rel = [str(p.relative_to(project_dir)) for p in lib_srcs]

    if entry_srcs:
        for idx, entry in enumerate(entry_srcs):
            out_name = "app" if len(entry_srcs) == 1 and idx == 0 else entry.stem
            out_bin = build_dir / out_name
            cmd = [*base_flags, *lib_rel, str(entry.relative_to(project_dir)), "-o", str(out_bin)]
            rc = _run_cmd(cmd, cwd=project_dir)
            if rc != 0:
                return rc
    elif lib_srcs and not test_files:
        obj_dir = build_dir / "obj"
        obj_dir.mkdir(parents=True, exist_ok=True)
        for src in lib_srcs:
            rel_src = str(src.relative_to(project_dir))
            obj_name = "_".join(src.relative_to(project_dir).parts) + ".o"
            cmd = [*base_flags, "-c", rel_src, "-o", str(obj_dir / obj_name)]
            rc = _run_cmd(cmd, cwd=project_dir)
            if rc != 0:
                return rc

    for test_src in test_files:
        bin_stem = test_src.stem if test_src.stem.endswith("_test") else f"{test_src.stem}_test"
        out_bin = build_dir / bin_stem
        cmd = [*base_flags, *lib_rel, str(test_src.relative_to(project_dir)), "-o", str(out_bin)]
        rc = _run_cmd(cmd, cwd=project_dir)
        if rc != 0:
            return rc

    print(
        f"[cpp][build] OK: 回退编译成功 "
        f"(compiler={Path(compiler).name}, entries={len(entry_srcs)}, tests={len(test_files)})。"
    )
    return 0


def _run_build(project_dir: Path) -> int:
    cmake = shutil.which("cmake")
    if (project_dir / "CMakeLists.txt").exists() and cmake:
        rc = _run_cmd(
            [cmake, "-S", ".", "-B", "build", "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON"],
            cwd=project_dir,
        )
        if rc != 0:
            return rc
        rc = _run_cmd([cmake, "--build", "build"], cwd=project_dir)
        if rc == 0:
            print("[cpp][build] OK: CMake 构建成功。")
        return rc
    return _build_with_fallback(project_dir)


def _find_compile_commands(project_dir: Path) -> Path | None:
    for candidate in (
        project_dir / "build" / "compile_commands.json",
        project_dir / "compile_commands.json",
    ):
        if candidate.exists():
            return candidate
    return None


def _collect_changed_cpp_files(project_dir: Path) -> list[Path]:
    """Return changed/untracked C/C++ files via git, or empty list if not a git repo."""
    if not (project_dir / ".git").exists():
        return []
    rel_paths: set[str] = set()
    git_cmds = (
        ["git", "diff", "--name-only", "--diff-filter=ACMR"],
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
        ["git", "ls-files", "--others", "--exclude-standard"],
    )
    for cmd in git_cmds:
        proc = subprocess.run(
            cmd,
            cwd=project_dir,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0:
            for line in proc.stdout.splitlines():
                cleaned = line.strip()
                if cleaned:
                    rel_paths.add(cleaned)

    changed: list[Path] = []
    for rel in sorted(rel_paths):
        full = project_dir / rel
        if full.is_file() and full.suffix.lower() in ALL_CPP_EXTS:
            changed.append(full)
    return changed


def _expand_headers_to_sources(project_dir: Path, changed_files: list[Path]) -> list[Path]:
    """Expand modified .h/.hpp headers to dependent .cpp translation units."""
    targets: set[Path] = {p for p in changed_files if p.suffix.lower() in SOURCE_EXTS}
    changed_headers = [p for p in changed_files if p.suffix.lower() in HEADER_EXTS]
    if not changed_headers:
        return sorted(targets)

    header_tokens: set[str] = set()
    header_stems: set[str] = set()
    for hdr in changed_headers:
        header_tokens.add(hdr.name)
        header_stems.add(hdr.stem)
        rel_str = hdr.relative_to(project_dir).as_posix()
        header_tokens.add(rel_str)
        for prefix in ("src/", "include/"):
            if rel_str.startswith(prefix):
                header_tokens.add(rel_str[len(prefix) :])

    for src in _iter_files(project_dir, SOURCE_EXTS):
        if src in targets:
            continue
        if src.stem in header_stems:
            targets.add(src)
            continue
        try:
            text = src.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for match in INCLUDE_RE.finditer(text):
            inc = match.group(1)
            if inc in header_tokens or Path(inc).name in header_tokens:
                targets.add(src)
                break

    return sorted(targets)


def _run_clang_tidy(project_dir: Path, resources_dir: Path) -> int:
    tidy = shutil.which("clang-tidy")
    if not tidy:
        print("[cpp][clang-tidy][skip] 未安装 clang-tidy，跳过静态分析。")
        return 0

    compile_db = _find_compile_commands(project_dir)
    if compile_db is None:
        print("[cpp][clang-tidy][skip] 未找到 compile_commands.json，跳过静态分析。")
        return 0

    if (project_dir / ".git").exists():
        changed = _collect_changed_cpp_files(project_dir)
        targets = _expand_headers_to_sources(project_dir, changed)
    else:
        targets = _iter_files(project_dir, SOURCE_EXTS)

    if not targets:
        print("[cpp][clang-tidy][skip] 无变更的 C/C++ 翻译单元，跳过增量静态分析。")
        return 0

    cfg = _resolve_rule_file(project_dir, resources_dir, ".clang-tidy")
    cmd = [tidy, "-p", str(compile_db.parent)]
    if cfg is not None:
        cmd.append(f"--config-file={cfg}")
    cmd.extend(str(p.relative_to(project_dir)) for p in targets)

    rc = _run_cmd(cmd, cwd=project_dir)
    if rc == 0:
        print(f"[cpp][clang-tidy] OK: 增量静态分析通过 ({len(targets)} 个文件)。")
    return rc


def _run_tests(project_dir: Path) -> int:
    build_dir = project_dir / "build"
    ctest = shutil.which("ctest")
    if (build_dir / "CTestTestfile.cmake").exists() and ctest:
        rc = _run_cmd([ctest, "--test-dir", "build", "--output-on-failure"], cwd=project_dir)
        if rc == 0:
            print("[cpp][test] OK: CTest 全部通过。")
        return rc

    if build_dir.exists():
        test_bins = sorted(
            p for p in build_dir.glob("*_test") if p.is_file() and os.access(p, os.X_OK)
        )
        if test_bins:
            for binary in test_bins:
                rc = _run_cmd([str(binary)], cwd=project_dir)
                if rc != 0:
                    return rc
            print(f"[cpp][test] OK: 执行 {len(test_bins)} 个测试二进制全部通过。")
            return 0

    print("[cpp][test][skip] 未发现 CTest 配置或可执行的 build/*_test，跳过单测。")
    return 0


def check_cpp_test_diff(diff_text: str) -> list[str]:
    """Inspect a unified git diff for unauthorized C++ test assertion removal or skips."""
    violations: list[str] = []
    current_file = "<unknown>"
    in_test_file = False
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:]
            path = Path(current_file)
            in_test_file = (
                "tests" in path.parts or _is_test_source(path)
            ) and path.suffix.lower() in ALL_CPP_EXTS
            continue
        if not in_test_file or line.startswith(("---", "+++")):
            continue
        if DELETED_CPP_ASSERT_RE.match(line):
            violations.append(f"[{current_file}] 检测到删除既有断言: {line}")
        elif ADDED_CPP_SKIP_RE.match(line):
            violations.append(f"[{current_file}] 检测到新增禁用/跳过标记: {line}")
    return violations


def _run_guard_tests(project_dir: Path) -> int:
    if (project_dir / ".rail-unlock").exists():
        print(
            "[cpp][guard_tests] 检测到人工解锁标记 .rail-unlock，"
            "跳过测试防篡改检查（完成后请及时 rm .rail-unlock）。"
        )
        return 0

    if os.environ.get("ALLOW_TEST_MODIFY") == "1":
        print("[cpp][guard_tests] ALLOW_TEST_MODIFY=1 已由人工授权，跳过篡改拦截。")
        return 0

    if not (project_dir / ".git").exists():
        print("[cpp][guard_tests][skip] 非 git 仓库，跳过测试防篡改检查。")
        return 0

    diffs: list[str] = []
    for extra_args in ([], ["--cached"]):
        proc = subprocess.run(
            ["git", "diff", "--unified=0", *extra_args],
            cwd=project_dir,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout:
            diffs.append(proc.stdout)

    violations = check_cpp_test_diff("\n".join(diffs))
    if violations:
        print("[GUARD-BLOCKED] 禁止未授权删改既有 C++ 测试断言或跳过测试：", file=sys.stderr)
        for item in violations:
            print(f"  - {item}", file=sys.stderr)
        print("如确需调整旧测试预期，请先征得人工同意并设置 ALLOW_TEST_MODIFY=1。", file=sys.stderr)
        return 1

    print("[cpp][guard_tests] OK: 未发现未授权的 C++ 测试篡改。")
    return 0


def _run_arch_check(project_dir: Path) -> int:
    arch_script = project_dir / ".harness" / "arch-check.py"
    if not arch_script.exists():
        return 0
    rc = _run_cmd([sys.executable, str(arch_script)], cwd=project_dir)
    if rc == 0:
        print("[cpp][arch-check] OK: .harness/arch-check.py 校验通过。")
    return rc


def run_check(project_dir: Path, resources_dir: Path) -> int:
    """Execute the 6-step deterministic C++ quality gate."""
    steps: tuple[Callable[[], int], ...] = (
        lambda: run_format(project_dir, resources_dir, write=False),
        lambda: _run_build(project_dir),
        lambda: _run_clang_tidy(project_dir, resources_dir),
        lambda: _run_tests(project_dir),
        lambda: _run_guard_tests(project_dir),
        lambda: _run_arch_check(project_dir),
    )
    for step in steps:
        rc = step()
        if rc != 0:
            return rc
    return 0
