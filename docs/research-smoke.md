# Local research isolation smoke test

Reference node, 2026-11-28: **PARTIAL**. This is a harmless reproducibility and configuration check, not a complete security sandbox or a fuzzing framework.

A local educational text input in an agent-owned project directory was hashed in a rootless Docker container. The container used `--network none`, a read-only root filesystem, all capabilities dropped, `no-new-privileges`, and CPU, memory and PID limits. A statically linked host BusyBox binary was mounted read-only, and only the dedicated work directory was writable. The container exited 0, exposed only `lo`, did not contain the administrator's home, reported the requested 64 MiB cgroup memory maximum, and the output digest matched an independent host digest. The test used the already-present `hello-world` image and host BusyBox; neither build inputs nor runtime have been pinned for reproducible deployment. The stopped test container and artifacts were retained.

This does not prove that rootless Docker is a complete hostile-code boundary, that network escape is impossible, or that all sensitive host data is inaccessible. No external targets or network traffic were used. CPU/memory/PID behavior under contention, intentional resource-limit failure, corpus and crash handling, pinned builds, VM isolation, recovery and human review remain open. Do not use this smoke test to authorize untrusted research targets.

A reusable local-only smoke script is provided at `examples/local-harness/run.sh`. It was executed under the service account, verifies the local daemon reports rootless mode, refuses a missing daemon, runs with a 60-second client timeout and retains artifacts and stopped containers. This does not establish the isolation of arbitrary untrusted targets.
