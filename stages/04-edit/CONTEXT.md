# Edit stage

## Inputs
Complete Writer markdown, research context, and story ledger.

## Process
Judge the written Dispatch against the seven-axis rubric. Validate JSON schema,
axis ranges, score sum, and 12/14 threshold in code.

## Outputs
Valid `publish` or `reject` judgment with reason, axis scores, title, fixes,
and notes.

## Check
A valid rejection is editorial. API errors, malformed JSON, or schema
violations are operational errors and must be retried, never counted as rejects.
