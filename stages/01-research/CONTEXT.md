# Research stage

## Inputs
Collected public signals, source-fetch results, tier, and story ledger.

## Process
Scout the signal pool, research selected candidates against primary sources,
and retain source metadata and any available excerpts. Do not invent findings
when source evidence is absent.

## Outputs
Tier-specific `data/research-{tier}-latest.json` with verdict, findings,
sources, thesis, and available provenance.

## Check
A `story` or `digest` verdict has usable findings or recoverable fetched
sources. `none` is a valid no-op. Snapshot identity is tier-safe.
