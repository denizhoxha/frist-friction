# Revise stage

## Inputs
Current Markdown draft and a valid Editor rejection with concrete fixes.

## Process
Ask the tier-appropriate Writer persona for a targeted revision. Bound revision
rounds in Python and retry transient call failures.

## Outputs
Revised Markdown, which must be sent back through the Editor.

## Check
Never treat an empty or malformed response as a completed revision. If retries
are exhausted, preserve the last valid draft in `content/pending-review/`.
