"""Create a sanitized, publishable copy of a project; never clean in place.

No .gitignore is created. Dangerous files are simply not copied to OUTPUT.
The original source tree is left untouched.

Usage:
    python tools/prepare_github.py [--output PATH] [--force]
"""
from __future__ import annotations

import argparse
import fnmatch
import os
import re
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path


# Directories which contain dependencies, generated output, local runtime data,
# VCS internals, caches, IDE metadata or machine-specific settings.
SKIP_DIRS = {
    ".git", ".hg", ".svn",
    ".idea", ".vscode", ".vs",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", ".hypothesis",
    ".tox", ".nox", ".coverage", "htmlcov",
    ".venv", "venv", "env", "virtualenv", "__pycache__",
    "build", "build_shared", "dist", "dist_shared", "export", "out", "target", "bin", "obj",
    "logs", "log", "backups", "backup",
    "data", "settings",  # Koala Time runtime data; app recreates defaults
    ".aws", ".ssh", ".gnupg", ".docker", ".kube",
    "secrets", "secret", "credentials", "credential", "tokens",
    "node_modules", "site-packages",
    "__MACOSX",
}

# Names which must never enter a public repository. Patterns are matched
# against both file names and relative POSIX paths, case-insensitively.
DANGEROUS_FILE_PATTERNS = {
    # Secrets / keys / credentials
    ".env", ".env.*", "*.env",
    ".npmrc", ".pypirc", ".netrc", "_netrc",
    ".git-credentials", ".git-credentials.*",
    ".gitconfig", ".gitconfig.*",  # may contain tokens / credential helpers
    ".dockercfg", ".dockerconfigjson",
    "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", "id_xmss",
    "id_rsa.*", "id_dsa.*", "id_ecdsa.*", "id_ed25519.*",
    "*.pem", "*.key", "*.p12", "*.pfx", "*.pkcs12",
    "*.ppk", "*.keystore", "*.jks", "*.kdbx", "*.kdb",
    "*.ovpn", "*.rdp", "*.mobileconfig",
    "*.secret", "*.secrets", "*secret*", "*secrets*",
    "*password*", "*passwd*", "*credential*", "*credentials*",
    "*token*", "*tokens*", "*apikey*", "*api_key*", "*api-key*",
    "*privatekey*", "*private_key*", "*private-key*",
    "secrets.json", "secrets.yaml", "secrets.yml",
    "credentials.json", "credentials.yaml", "credentials.yml",
    "service-account*.json", "*service_account*.json",

    ".gitignore", ".gitignore.*",

    # Runtime state / private user data
    ".log-cleanup", "*.log", "*.log.*",
    "*.corrupt", "*.corrupt-*", "*.quarantine", "*.quarantine-*",
    "*.tmp", "*.temp", "*.bak", "*.bak.*", "*.bak.tmp",
    "*.old", "*.orig", "*.rej", "*.swp", "*.swo",
    "*.sqlite", "*.sqlite3", "*.db", "*.mdb", "*.accdb",
    "*.json.tmp", "*.json.bak", "*.json.corrupt-*",
    "*.lnk", "*.url", "*.webloc",
    ".DS_Store", "Thumbs.db", "desktop.ini",
    "instance.lock", "*.lock", "*.pid",
    "autostart.lnk.meta", "*.meta.tmp",
    "*.pyc", "*.pyo", "*.pyd", "*.pyc.tmp",
    "*.exe", "*.dll", "*.dylib", "*.so", "*.a", "*.lib",
    "*.msi", "*.msix", "*.appx", "*.zip", "*.tar", "*.tar.gz", "*.tgz",
    "*.7z", "*.rar",

    # Common generated/test output
    ".coverage.*", "*.prof", "*.trace", "*.crash", "*.dmp",
    "koala_settings.json",  # accidentally exported local settings
}

# Files which are usually safe and should remain in a source distribution.
# Unknown extensions are scanned when they look like text.
BINARY_EXTENSIONS = {
    ".wav", ".mp3", ".ogg", ".flac", ".aac", ".m4a",
    ".ico", ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff",
    ".webp", ".svgz", ".pdf", ".ttf", ".otf", ".woff", ".woff2",
    ".xls", ".xlsx", ".doc", ".docx", ".ppt", ".pptx",
}

MAX_SCAN_BYTES = 32 * 1024 * 1024

# Resources shipped with Koala Time. Anything else in sounds/ is treated as
# user-added audio/data and is not copied to a publishable project copy.
PROJECT_SOUND_FILES = {
    "koala_default.wav",
    *(f"Sound_{i:02d}.wav" for i in range(1, 14)),
}

# High-confidence secret patterns. Reports contain only pattern name + location,
# never the matching secret itself.
SECRET_PATTERNS = [
    (
        "private-key",
        re.compile(
            rb"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY(?: BLOCK)?-----",
            re.I,
        ),
    ),
    (
        "github-token",
        re.compile(
            rb"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b|"
            rb"\bgithub_pat_[A-Za-z0-9_]{20,}\b",
        ),
    ),
    ("aws-access-key", re.compile(rb"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("openai-key", re.compile(rb"\bsk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}\b")),
    ("slack-token", re.compile(rb"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("google-api-key", re.compile(rb"\bAIza[0-9A-Za-z_-]{30,}\b")),
    ("stripe-secret-key", re.compile(rb"\b[rs]k_live_[0-9A-Za-z]{16,}\b")),
    (
        "jwt",
        re.compile(
            rb"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b",
        ),
    ),
    (
        "secret-assignment",
        re.compile(
            rb"(?i)\b(?:password|passwd|pwd|secret|token|api[_-]?key|"
            rb"access[_-]?key|private[_-]?key|client[_-]?secret)\b"
            rb"\s*[:=]\s*(?P<quote>['\"])(?P<value>[^\s'\"]{8,})(?P=quote)",
        ),
    ),
    (
        "secret-assignment-unquoted",
        re.compile(
            rb"(?i)\b(?:password|passwd|pwd|secret|token|api[_-]?key|"
            rb"access[_-]?key|private[_-]?key|client[_-]?secret)\b"
            rb"\s*[:=]\s*(?!['\"])(?P<value>[A-Za-z0-9_+./=-]{12,})(?=\s|$)",
        ),
    ),
]


@dataclass
class Report:
    copied: list[str] = field(default_factory=list)
    skipped_dangerous: list[str] = field(default_factory=list)
    skipped_dirs: list[str] = field(default_factory=list)
    skipped_symlinks: list[str] = field(default_factory=list)
    secret_hits: list[tuple[str, str, int]] = field(default_factory=list)
    too_large: list[str] = field(default_factory=list)


def _norm(rel: Path) -> str:
    return rel.as_posix()


def _is_link_or_junction(path: Path) -> bool:
    """Symlinks and Windows directory junctions; do not traverse/copy reparse links."""
    if path.is_symlink():
        return True
    is_junction = getattr(os.path, "isjunction", None)
    return bool(is_junction and is_junction(path))


def _match_name(name: str, rel_posix: str, patterns: set[str]) -> bool:
    name_l = name.lower()
    rel_l = rel_posix.lower()
    return any(
        fnmatch.fnmatchcase(name_l, p.lower())
        or fnmatch.fnmatchcase(rel_l, p.lower())
        for p in patterns
    )


def is_dangerous_file(name: str, rel_posix: str) -> bool:
    return _match_name(name, rel_posix, DANGEROUS_FILE_PATTERNS)


def find_secrets(data: bytes) -> list[tuple[str, int]]:
    """Return (pattern_name, line_number), never matching secret content."""
    hits: list[tuple[str, int]] = []
    for name, pattern in SECRET_PATTERNS:
        for match in pattern.finditer(data):
            line = data.count(b"\n", 0, match.start()) + 1
            hits.append((name, line))
    return hits


def _looks_like_text(data: bytes) -> bool:
    if not data:
        return True
    if b"\x00" in data[:8192]:
        return False
    sample = data[:8192]
    printable = sum(byte in (9, 10, 13, 32) or 32 <= byte < 127 or byte >= 128 for byte in sample)
    return printable / len(sample) > 0.85


def copy_file_if_safe(src: Path, dst: Path, rel: Path, report: Report) -> None:
    rel_posix = _norm(rel)
    name = src.name

    # Do not publish user-added sounds, scratch files or other local content in
    # Koala Time's sounds/ directory. Keep only resources shipped with project.
    rel_parts = rel_posix.split("/", 1)
    if rel_parts[0].lower() == "sounds":
        in_sounds_root = len(rel_parts) == 2 and "/" not in rel_parts[1]
        if not in_sounds_root or name not in PROJECT_SOUND_FILES:
            report.skipped_dangerous.append(rel_posix)
            return

    if is_dangerous_file(name, rel_posix):
        report.skipped_dangerous.append(rel_posix)
        return

    try:
        size = src.stat().st_size
    except OSError:
        report.skipped_dangerous.append(rel_posix)
        return

    if size > MAX_SCAN_BYTES:
        # We cannot prove a file is safe if it cannot be scanned.
        report.too_large.append(rel_posix)
        return

    try:
        data = src.read_bytes()
    except OSError:
        report.skipped_dangerous.append(rel_posix)
        return

    suffix = src.suffix.lower()
    secret_hits = find_secrets(data)
    if secret_hits:
        for pattern_name, line in secret_hits:
            report.secret_hits.append((rel_posix, pattern_name, line))
        return
    if suffix not in BINARY_EXTENSIONS and not _looks_like_text(data):
        # Unknown/binary content cannot be scanned safely; don't risk publishing it.
        report.skipped_dangerous.append(rel_posix)
        return

    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    report.copied.append(rel_posix)


def prepare_github(
    source: Path,
    output: Path,
    *,
    force: bool = False,
) -> Report:
    """Copy *source* to *output* without secrets/runtime junk; preserve source."""
    source = source.expanduser().resolve()
    output = output.expanduser().resolve()

    if not source.is_dir():
        raise ValueError(f"Source directory does not exist: {source}")
    if output == source:
        raise ValueError("Output must be a separate directory, not the source project")
    try:
        output.relative_to(source)
    except ValueError:
        output_inside_source = False
    else:
        output_inside_source = True
    if output_inside_source:
        allowed_output_root = source / "export"
        try:
            output.relative_to(allowed_output_root)
        except ValueError:
            output_in_export = False
        else:
            output_in_export = True
        if output == allowed_output_root or not output_in_export:
            raise ValueError(
                "Output inside source is allowed only under source/export/<output-name>"
            )
    try:
        source.relative_to(output)
    except ValueError:
        pass
    else:
        raise ValueError("Source project must not be inside the output directory")

    if output.exists():
        if not force:
            raise FileExistsError(
                f"Output already exists: {output}; use --force or choose another --output"
            )
        if output.is_symlink() or output.is_file():
            output.unlink()
        else:
            shutil.rmtree(output)

    output.mkdir(parents=True, exist_ok=True)
    report = Report()

    for dirpath, dirnames, filenames in os.walk(source, followlinks=False):
        current = Path(dirpath)
        rel_dir = current.relative_to(source)

        # Prune dangerous/runtime/cache dirs. Do not descend into links/junctions.
        kept_dirs = []
        for dirname in sorted(dirnames):
            dir_path = current / dirname
            rel_posix = _norm(rel_dir / dirname)
            if _is_link_or_junction(dir_path):
                report.skipped_symlinks.append(rel_posix + "/")
                continue
            if dirname.lower() in SKIP_DIRS or dirname.startswith(".cache"):
                report.skipped_dirs.append(rel_posix + "/")
                continue
            # Never recurse into the output directory if it was accidentally inside source.
            try:
                dir_path.resolve().relative_to(output)
            except ValueError:
                pass
            else:
                continue
            kept_dirs.append(dirname)
        dirnames[:] = kept_dirs

        for filename in sorted(filenames):
            src = current / filename
            rel = rel_dir / filename
            rel_posix = _norm(rel)
            if _is_link_or_junction(src):
                report.skipped_symlinks.append(rel_posix)
                continue
            if not src.is_file():
                report.skipped_dangerous.append(rel_posix)
                continue
            # Never include generated temporary files from an output inside source (not supported anyway).
            copy_file_if_safe(src, output / rel, rel, report)

    return report


def print_report(report: Report, source: Path, output: Path) -> None:
    print(f"Source: {source}")
    print(f"Sanitized copy: {output}")
    print(f"Copied files: {len(report.copied)}")
    print(f"Removed/skipped dangerous or generated files: {len(report.skipped_dangerous)}")
    print(f"Removed/skipped runtime/cache directories: {len(report.skipped_dirs)}")
    print(f"Removed/skipped symlinks/junctions: {len(report.skipped_symlinks)}")
    print(f"Files containing potential secrets (not copied): {len(set(p for p, _, _ in report.secret_hits))}")
    print(f"Files too large to scan safely (not copied): {len(report.too_large)}")
    print("No .gitignore was created; dangerous content is physically absent from the output copy.")

    if report.skipped_dangerous:
        print("\nSkipped dangerous/generated files:")
        for path in sorted(report.skipped_dangerous):
            print(f"  {path}")
    if report.skipped_dirs:
        print("\nSkipped directories:")
        for path in sorted(report.skipped_dirs):
            print(f"  {path}")
    if report.skipped_symlinks:
        print("\nSkipped symlinks/junctions:")
        for path in sorted(report.skipped_symlinks):
            print(f"  {path}")
    if report.secret_hits:
        print("\nPotential secrets found (contents are not printed):")
        for path, pattern_name, line in sorted(report.secret_hits):
            print(f"  {path}:{line}: {pattern_name}")
    if report.too_large:
        print("\nFiles too large to scan safely:")
        for path in sorted(report.too_large):
            print(f"  {path}")
    if report.secret_hits or report.too_large:
        print("\nReview the report above; secrets in source were NOT printed.")


def main(argv: list[str] | None = None) -> int:
    project_root = Path(__file__).resolve().parents[1]
    default_output = project_root / "export" / project_root.name

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=default_output,
                        help=f"output directory (default: {default_output})")
    parser.add_argument("--force", action="store_true",
                        help="remove an existing OUTPUT directory, never source")
    args = parser.parse_args(argv)

    source = project_root
    output = args.output.expanduser()
    if not output.is_absolute():
        output = Path.cwd() / output
    output = output.resolve()

    try:
        report = prepare_github(source, output, force=args.force)
    except (OSError, ValueError, FileExistsError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    print_report(report, source, output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
