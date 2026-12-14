"""ResuMan: an MCP server for keeping track of tailored resumes and job applications."""

import json
import os
import re
from datetime import date, datetime
from pathlib import Path

from docx import Document
from mcp.server.mcpserver import MCPServer

def default_resume_dir() -> Path:
    # On Windows with OneDrive backup, Documents lives under OneDrive.
    for docs in (Path.home() / "OneDrive" / "Documents", Path.home() / "Documents"):
        if (docs / "Resume").is_dir():
            return docs / "Resume"
    return Path.home() / "Documents" / "Resume"


RESUME_DIR = Path(os.environ["RESUME_DIR"]) if os.environ.get("RESUME_DIR") else default_resume_dir()
DATA_FILE = Path(
    os.environ.get("RESUMAN_DATA", Path(__file__).parent / "data" / "applications.json")
)

mcp = MCPServer(
    "resuman",
    instructions=(
        "Tools for a job seeker's tailored resumes (.docx files named like "
        "First_Last_Resume_<Company>_<Role>.docx) and a local log of applications."
    ),
)


# ---------- resume files ----------


def resume_tag(stem: str) -> str | None:
    """Pull the company/role tag out of a resume filename.

    First_Last_Resume_Citi_ProductionSupport -> "Citi_ProductionSupport"
    First_Last_Palantir_FDE_Resume          -> "Palantir_FDE"
    First_Last_Resume                       -> None (the generic resume)
    """
    tokens = stem.split("_")
    idx = next((i for i, t in enumerate(tokens) if t.lower() == "resume"), None)
    if idx is None:
        return None
    rest = tokens[idx + 1 :] if idx < len(tokens) - 1 else tokens[2:idx]
    return "_".join(rest) or None


def normalize(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def resume_files() -> list[Path]:
    if not RESUME_DIR.is_dir():
        raise FileNotFoundError(f"Resume folder not found: {RESUME_DIR}")
    return sorted(
        p
        for p in RESUME_DIR.glob("*.docx")
        if "resume" in p.stem.lower() and not p.name.startswith("~$")
    )


def matches_company(path: Path, company: str | None) -> bool:
    if not company:
        return True
    tag = resume_tag(path.stem) or ""
    return normalize(company) in normalize(tag)


_text_cache: dict[Path, tuple[float, list[str]]] = {}


def docx_lines(path: Path) -> list[str]:
    """Return the non-empty lines of a .docx, including text inside tables."""
    mtime = path.stat().st_mtime
    cached = _text_cache.get(path)
    if cached and cached[0] == mtime:
        return cached[1]

    doc = Document(str(path))
    lines = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                lines.extend(p.text for p in cell.paragraphs)
    lines = [ln.strip() for ln in lines if ln.strip()]
    _text_cache[path] = (mtime, lines)
    return lines


@mcp.tool()
def list_resumes(company: str | None = None) -> list[dict]:
    """List tailored resumes in the resume folder.

    Each entry has the filename, the company/role tag parsed from the filename
    (null for the generic resume) and the last-modified date. Pass `company`
    to keep only resumes whose tag contains it (case and underscores ignored).
    """
    return [
        {
            "file": p.name,
            "tag": resume_tag(p.stem),
            "modified": date.fromtimestamp(p.stat().st_mtime).isoformat(),
        }
        for p in resume_files()
        if matches_company(p, company)
    ]


@mcp.tool()
def search_resumes(query: str, company: str | None = None, max_lines: int = 3) -> dict:
    """Find resumes whose text contains `query` (case-insensitive).

    Returns the matching files, each with up to `max_lines` lines that contain
    the query, plus the total number of resumes searched. Use `company` to
    limit the search to resumes tagged with that company.
    """
    q = query.lower()
    searched, results, errors = 0, [], []
    for p in resume_files():
        if not matches_company(p, company):
            continue
        searched += 1
        try:
            hits = [ln for ln in docx_lines(p) if q in ln.lower()]
        except Exception as e:  # a corrupt or locked file shouldn't sink the search
            errors.append(f"{p.name}: {e}")
            continue
        if hits:
            results.append({"file": p.name, "tag": resume_tag(p.stem), "lines": hits[:max_lines]})
    out = {"query": query, "searched": searched, "matched": len(results), "results": results}
    if errors:
        out["errors"] = errors
    return out


# ---------- application log ----------


def load_applications() -> list[dict]:
    if not DATA_FILE.exists():
        return []
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def save_applications(apps: list[dict]) -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = DATA_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(apps, indent=2), encoding="utf-8")
    tmp.replace(DATA_FILE)


@mcp.tool()
def mark_applied(
    company: str,
    role: str,
    applied_on: str | None = None,
    resume_file: str | None = None,
    notes: str | None = None,
) -> dict:
    """Record that an application was sent.

    `applied_on` is an ISO date (YYYY-MM-DD) and defaults to today.
    `resume_file` is the filename of the resume used, if known.
    If the same company and role are already logged, the entry is still added
    and the earlier ones are returned under `previous` so you can flag it.
    """
    day = date.fromisoformat(applied_on) if applied_on else date.today()
    if resume_file and not (RESUME_DIR / resume_file).exists():
        raise ValueError(f"No such resume in {RESUME_DIR}: {resume_file}")

    apps = load_applications()
    previous = [
        a for a in apps
        if normalize(a["company"]) == normalize(company) and normalize(a["role"]) == normalize(role)
    ]
    entry = {
        "company": company,
        "role": role,
        "applied_on": day.isoformat(),
        "resume_file": resume_file,
        "notes": notes,
        "recorded_at": datetime.now().isoformat(timespec="seconds"),
    }
    apps.append(entry)
    save_applications(apps)
    return {"recorded": entry, "previous": previous}


@mcp.tool()
def get_applications(company: str | None = None) -> dict:
    """List logged applications, newest first.

    Pass `company` to answer questions like "did I already apply to Citi?";
    it matches on a substring of the company name, case and punctuation ignored.
    """
    apps = [
        a for a in load_applications()
        if not company or normalize(company) in normalize(a["company"])
    ]
    apps.sort(key=lambda a: a["applied_on"], reverse=True)
    return {"count": len(apps), "applications": apps}


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
