---
name: triage-bug-report
description: Triage a new bug report by reproducing it, finding the likely cause, and labeling its severity and owner.
metadata:
  tags: "support, debugging"
---

# Triage a bug report

Use this skill when a new bug report comes in and nobody has looked at it yet.

## Steps

1. Restate the report as expected behavior and actual behavior.
2. Try to reproduce it with the smallest set of steps.
3. Search recent changes for a likely cause.
4. Label severity:
   - ![High][STATUS-RED] data loss, security, or many users blocked.
   - ![Medium][STATUS-YELLOW] a feature is broken, with a workaround.
   - ![Low][STATUS-GREEN] cosmetic or rare.
5. Suggest an owner based on who last changed the code involved.

<span style="color: rgb(191,38,0);">Never close a report you couldn't reproduce without asking the reporter first.</span>

See the [list of all skills](../../README.md#skills) for related skills, and jump back to the [steps](#steps) if a report needs a second pass.

