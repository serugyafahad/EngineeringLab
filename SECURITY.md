# Security Policy

## Scope
EngineeringLab is a local desktop engineering workbench. Relevant reports include netlist and expression parsing, imported files, external process execution, OCR/document handling, result export, local data storage and optional SPICE integrations.

## Reporting
Use GitHub's **Report a vulnerability** feature for private reports when available. Do not attach private documents, credentials, local databases or unredacted diagnostic logs to public issues. If private reporting is unavailable, open a minimal issue requesting a private contact route without publishing exploit details.

Include the affected commit, operating system, Python version, impact and a minimal sanitized reproduction. Allow time for investigation before public disclosure.

## Engineering safety
EngineeringLab is experimental software. Solver and simulation outputs must be independently validated before use in safety-critical engineering. Report numerical correctness defects with known reference cases; do not treat them as a security report unless they also create a security impact.
