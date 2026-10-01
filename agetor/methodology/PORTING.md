# Porting checklist

1. Adapt shared instructions, domain role/skill and manifest together; replace video when another domain requires it.
2. Use unique profile and versioned pipeline names; update role choices and tests. Preserve source model contracts unless availability is explicitly checked.
3. Replace executor commands and task acceptance with destination checks.
4. Record source revisions/hashes and new destination evidence; never copy PASS as local validation.
5. Configure existing Agetor source/Bun/binary and intended data directory, without credentials or daemon startup.
6. Run adapter, exporter and upstream graph tests; plan/apply/verify profiles then pipelines.
7. Commit setup; create clean-HEAD tasks only when requested. Inspect and explicitly authorize start separately.
