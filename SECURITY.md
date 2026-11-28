# Security policy

AutoFERD runs locally and processes files that may come from third parties (ZUGFeRD PDFs,
invoice JSON files, templates, logos). We take vulnerabilities in this processing seriously.

## Supported versions

Only the latest release receives security fixes.

## Reporting a vulnerability

Please **do not open a public issue**. Use GitHub's private vulnerability reporting
(*Security → Report a vulnerability* in this repository). Include a description, the
affected version and, if possible, a sample file. We aim to answer within 14 days.

## Hardening in place

- XML from PDFs is parsed without DTDs, entity expansion or network access (XXE and
  "billion laughs" protection); documents with a `DOCTYPE` are rejected
- logo images are size-limited and decoded with a pixel limit (decompression bombs)
- user-provided text (template names, descriptions) is escaped before it is shown as rich
  text in the GUI
- no network access, no telemetry, no code execution from invoice or template files
