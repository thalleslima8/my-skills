---
name: measure-usage
description: Capture supported provider token metrics without retaining raw transcripts.
---

# Measure usage

Record the provider, role, run and stage with counts for uncached input, cache reads, cache writes and output. Record an unsupported or absent count as null, never zero. Deduplicate by provider request ID. Keep any raw transcripts outside the repository and omit prompts, secrets and transcript text from reports.
