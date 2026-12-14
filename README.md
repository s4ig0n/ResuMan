# ResuMan

An [MCP](https://modelcontextprotocol.io) server that lets an AI assistant work with a folder of tailored resumes and keep a log of job applications.

If you keep one `.docx` resume per application, the folder fills up quickly. ResuMan lets you ask questions like "which of my resumes mention CAN bus?" or "did I already apply to Citi?" in plain language, instead of opening files one by one.

## Tools

| Tool | What it does |
| --- | --- |
| `list_resumes(company?)` | Lists the resumes in the folder, with the company/role tag parsed from each filename. |
| `search_resumes(query, company?, max_lines?)` | Searches the text of every resume, tables included, and returns the matching lines. |
| `mark_applied(company, role, applied_on?, resume_file?, notes?)` | Adds an application to a local JSON log and flags it if the same company and role were already logged. |
| `get_applications(company?)` | Lists logged applications, newest first, optionally filtered by company. |

Resume filenames are expected to look like `First_Last_Resume_<Company>_<Role>.docx`. For example, `Jane_Doe_Resume_Stripe_Backend.docx` gets the tag `Stripe_Backend`. Company filters ignore case, spaces and underscores, so `assa abloy` matches `ASSA_ABLOY`.

Extracted text is cached by file modification time, so only the first search reads every file.

## Setup

Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/s4ig0n/ResuMan.git
cd ResuMan
uv sync
```

### Configuration

| Variable | Default |
| --- | --- |
| `RESUME_DIR` | `~/Documents/Resume` (or `~/OneDrive/Documents/Resume` if that exists) |
| `RESUMAN_DATA` | `data/applications.json` in the project folder |

The `data/` folder is ignored by git, so the application log stays on your machine.

### Connect to Claude Code

```sh
claude mcp add --scope user resuman -- uv --directory /path/to/ResuMan run server.py
```

To set a resume folder explicitly, add `-e RESUME_DIR=/path/to/resumes` before the `--`.

### Connect to Claude Desktop

Add this to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "resuman": {
      "command": "uv",
      "args": ["--directory", "/path/to/ResuMan", "run", "server.py"],
      "env": { "RESUME_DIR": "/path/to/resumes" }
    }
  }
}
```

## Skills

The repository is also a plugin named `resuman`, a set of skills for working with resumes and applications.

| Command | What it does |
| --- | --- |
| `/resuman:workday` | Splits a resume into Workday application fields: the top 5 experience entries (projects included) and a skills list, as plain text to paste in. It works on an attached resume, one from the resume folder (`/resuman:workday Citi`), or the one you were just discussing. |

To install it, copy the `.claude-plugin` and `skills` folders into `~/.claude/skills/resuman/`, then start a new session. Looking up resumes by company also needs the MCP server above.

## Roadmap

- `add_to_notion`: add an application as a row in a Notion job tracker through the Notion API.
