---
name: workday
description: Split a resume into copy-pasteable Workday application fields (top 5 experience entries and a skills list). Use when the user types /resuman:workday or /workday, or asks for a "workday split".
argument-hint: "[company or resume file]"
---

# Workday split

Turn one resume into text the user can paste straight into a Workday application.

## 1. Pick the resume

Use the first of these that applies:

1. A resume attached to the message, or a file path given with the command.
2. A company or role given with the command: find it with `list_resumes(company=...)`.
3. The resume you last generated or discussed in this conversation.

If nothing applies, or more than one file matches, ask which one. Do not default to the newest file.

To read a resume from the resume folder, call `search_resumes(query="", company=<tag>, max_lines=500)`. An empty query returns every line. If the ResuMan tools are not available, or the file has no company tag, open the `.docx` directly.

Say which file you used in one line before the split.

## 2. Gather facts

The resume decides what goes in. To check official job titles and exact months, also read the user's master resume if you can reach one (for example a Notion page titled "Master Resume"). Never invent a title, date, number or skill. If something is missing or unclear, list it under "Please confirm".

## 3. Choose 5 entries

- Jobs and projects compete for the same 5 places. Projects go in as experience entries, never in a separate Projects section.
- Choose the 5 most relevant to the job the resume targets. Use the job posting if it is in the conversation.
- If there are fewer than 5, use all of them and say so.
- Order them newest first, current entries at the top.

## 4. Fields for each entry

- **Job Title**: for a real job, the official employer title, even if the resume uses a tailored one. If the official title is not recorded anywhere, use the resume's title and flag it. For a project, the role the resume states (such as Team Lead or Scrum Master), otherwise "Developer".
- **Company**: the employer. For a project, the project name, with the client or event if there is one.
- **From / To**: MM/YYYY. Put "Present" for current entries. If only a season or year is known, write what is known and flag it. Do not guess a month.
- **I currently work here**: Yes or No.
- **Description**: the resume's bullets for that entry, one per line.

## 5. Format

Everything that gets pasted goes in `text` code blocks. Inside them use plain text only: no bold, no bullet symbols, no dashes or numbers at the start of a line, no links in markdown form. Replace en and em dashes with a plain hyphen.

For each entry, give a heading with its number, then two blocks: one with the short fields and one with only the description, so the description can be copied on its own.

```text
Job Title: ...
Company: ...
From: MM/YYYY
To: MM/YYYY
I currently work here: No
```

```text
First description line
Second description line
```

After the 5 entries:

1. **Skills**: one block, one skill per line, from the resume's skills section.
2. **Please confirm**: a short list outside the code blocks of dates, titles and current-or-not statuses the user should check. Include any entry whose end date is in the future. Leave the section out if there is nothing to check.

Add nothing else.
