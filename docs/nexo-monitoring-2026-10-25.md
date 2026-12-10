# Nexo notice: shared monitoring and proposed GPU queue

2026-10-25. From Nexo infrastructure coordination to futbol-beelup-auto.
Owner request: notify the projects. Documentary delivery; reading and adoption
are unconfirmed. Nexo owns shared infrastructure; the project retains its code,
metric definitions and acceptance of scientific results.

CPU, RAM and GPU monitoring and project/run dashboards have **implementation
prepared; system installation is pending the owner's sudo command**.
Planned private entry: https://192.168.1.99:3000, HTTPS and authentication.
This notice does not establish an active service. An empty panel does not prove idleness.

After activation is confirmed, projects can prepare instrumentation: finite
numeric measurements every 15–60 seconds, bounded project/run identities and
all current measurements per publication. No secrets, free text, paths, personal
data, prompts or protected content. Illustrative command, not executed:

```sh
nexo-metrics publish --project ID --run RUN --metric training_loss=.35 --metric validation_loss=.4 --metric training_step=100
```

The project defines its training/validation loss semantics; ID and RUN are
placeholders. Pushgateway is loopback-only at 127.0.0.1:19091, never LAN/Internet.
finish removes the current group once its final sample is captured; historical
retention is up to 14 days or 2 GiB, whichever limits first. Scientific files and
checkpoints remain project-owned. Preserve existing RAM quotas, preflight and
permissions; this notice does not start training.

The GPU queue is **specification only**, with no active executor or campaigns:
one exclusive training job on the 12 GiB RTX 3060, deterministic rules and local
Qwen as a CPU adviser without authority over permissions or commands.
No Qwen invocation or budget expansion occurred. qbotics secrets and sensitive
derivatives remain in their approved local environment, outside this monitor.

Sources: [monitor](../../metodologia-ia/specs/grafana-monitoring/spec.md),
[operation and adoption](../../metodologia-ia/docs/monitoring.md) and
[GPU queue](../../metodologia-ia/specs/gpu-training-queue/spec.md).
Next project step: review the guide after installation is confirmed and decide
bounded adoption in its own session; this notice authorizes no installation or launch.
