"""Every script and module must be listed in docs/CODE-LOG.md, so that nothing we ran gets lost."""

from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_every_code_file_is_in_the_log():
    log = (ROOT / "docs/CODE-LOG.md").read_text()
    files = [p for d in ("scripts", "src", "tests") for p in (ROOT / d).rglob("*") if p.suffix in {".py", ".sh", ".txt", ".sql"}]
    missing = [str(p.relative_to(ROOT)) for p in files if p.name != "__init__.py" and p.name not in log]
    assert not missing, f"add to docs/CODE-LOG.md: {missing}"
