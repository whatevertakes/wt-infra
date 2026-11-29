# Research environment: boundaries and next validation

Status: **PARTIAL**, 2026-11-28. No newly started containers, VMs, fuzzing workloads or external targets were used during this follow-up. Existing runtime evidence is described in [research-smoke.md](research-smoke.md). The smoke test and its offline evidence checker are not a general research execution service and do not authorize hostile code.

## Isolation choices

| Layer | Intended use | Evidence and limits |
|---|---|---|
| Rootless Docker | Harmless, locally owned smoke tests and reproducibility checks | The daemon and containers use a user namespace, but share the host kernel. A rootless daemon reduces privilege; it is not a hostile-code security guarantee. CPU, memory and PID enforcement and network-none configuration were checked on the reference node, not on every team node. [Docker rootless](https://docs.docker.com/engine/security/rootless/) documents the model and [controller requirements](https://docs.docker.com/engine/security/rootless/tips/). |
| Dedicated KVM guest | Candidate boundary for separately authorized, higher-risk research, after isolation is assessed | A separate guest kernel reduces shared-kernel exposure but the guest can attack the hypervisor, emulated devices and host interfaces. KVM has not been tested here; existing clean guest tests used TCG and no network. Follow [QEMU security guidance](https://www.qemu.org/docs/master/system/security.html), minimize devices and do not infer safety from the presence of a VM. |

Until a dedicated boundary and its recovery have been verified, keep workload scope to approved local benign targets. Do not mount personal home directories, host or rootless Docker sockets, SSH agents, credentials, Tailscale sockets or other jobs' directories. Treat artifacts as untrusted, keep them private per job, and review before copying out. VMs should have dedicated per-run overlay disks on a bounded filesystem, no host shares or clipboard, `-nic none` unless a separately reviewed isolated network is needed, and no pass-through devices. These are requirements, not a currently tested configuration.

## Resource and evidence requirements

- Record source and build hashes, immutable image/tool identities, input hashes, run ID, scope and expiry, limits, timestamps, exit status, logs and crash artifacts; redact sensitive identifiers before publishing.
- Set CPU, memory, swap, PID and wall-time limits; verify effective enforcement rather than relying on command flags. Limit scratch and output space using a dedicated quota or bounded filesystem; Docker's read-only root does not bound a writable host bind mount. The current smoke script has no disk quota and must only process its fixed small input.
- Default to no network. A `network none` setting and visible loopback alone do not prove host or peer isolation or egress resistance. Do not perform external traffic testing without separately authorized targets.
- Retain originals, make separate copies for replay, and run analysis with an explicit bounded budget and expiry. A timeout of a client process alone does not ensure its container or VM stopped. Inspect and stop only the specifically created test instance if necessary.
- Different research jobs must not share a writable work directory or credential-bearing account context. Guest containment, artifact transfer, crash reproducibility and cleanup still need a tested implementation.

## Candidate tools, not yet installed or qualified

| Use | Candidate and rationale | Qualification remaining |
|---|---|---|
| Source-available C/C++ fuzzing | [LLVM libFuzzer](https://llvm.org/docs/LibFuzzer.html) integrates with Clang coverage and sanitizers; start with a small owned target. | Pin toolchain and package provenance, review license, validate deterministic reproduction and resource budgets. |
| Additional fuzzing modes | [AFL++](https://github.com/AFLplusplus/AFLplusplus) supports several instrumentation modes. | Compare with libFuzzer on the same approved target; assess the release's AGPL and component licenses before distribution or deployment. |
| Static analysis | [Clang Static Analyzer](https://clang.llvm.org/docs/ClangStaticAnalyzer.html) offers path-sensitive C/C++ analysis. | Pin release and compile database; assess false positives and completeness. |
| Dynamic error detection | [AddressSanitizer](https://clang.llvm.org/docs/AddressSanitizer.html) works with instrumented code and can be combined with libFuzzer. | Validate toolchain, resource overhead and symbolization inside the intended boundary. |
| Debugging and replay | [GDB](https://sourceware.org/gdb/documentation/) can inspect a running or crashed program. | Test offline symbol and crash retention, limit debugger privileges and isolate core files. |

Selection here is a candidate baseline, not a claim that these tools or workloads have been installed, approved for external targets, or tested. Exact versions and licenses must be checked at deployment.

## Offline evidence consistency check

`python3 examples/local-harness/verify.py /path/to/retained-run` checks the recorded input hash, image and BusyBox identifiers, saved configuration and loopback-only log. It does not execute Docker, contact a network, verify authenticity, test the live kernel or prove isolation. These artifacts can be altered together; use trusted external signatures or storage if tamper resistance is required. The checker handles only the small retained smoke format and is not a parser for arbitrary untrusted directories or concurrently modified files.

Four synthetic fixture tests passed locally with `python3 -m unittest discover -s examples/local-harness -p 'test_*.py' -v`: consistent evidence, modified input, unexpected network and symlink evidence. These tests did not rerun or independently authenticate a retained container run.

## Reference host tool availability

On 2026-11-28, the current user's PATH included `cc`, `make`, `cmake` and `gdb`; `clang` and `afl-fuzz` were not found. A trivial local C program compiled with the existing `cc` using AddressSanitizer and UndefinedBehaviorSanitizer, printed the expected output, and GDB read its symbols in batch mode. This is a toolchain availability check on benign local code, not a fuzzing, containment, crash-reproduction, package-provenance or performance validation. No packages were installed. Retest in the intended isolated environment before selecting a production toolchain.

## Prepared build-and-run smoke

A fixed, harmless C target and post-observation rootless container command are provided in [the local smoke README](../examples/local-harness/README.md). The command requires a pre-existing, reviewed toolchain image by exact local image ID and a reviewed observation marker. It rejects image-declared volumes, verifies Docker reports only the intended source bind, bounds `/work`, `/tmp` and `/dev/shm`, sets resource and network restrictions and retains local logs. Docker-provided `/proc`, `/sys` and `/dev` are subject to engine defaults, and the image and daemon must be trusted. A reference-node rootless build and run succeeded after correcting an initially noexec work directory. Configuration and a separate benign network and host-path probe were checked; hostile-code isolation and fresh-node behavior remain unverified.

The successful reference-node run used Docker 29.10.1 and Docker Official GCC 13.5.0 Bookworm image manifest `sha256:a527b9ff8f9731a7a16a3c54c2566847afbf7dd456b1683b26f697b741050446`; the digest identifies the selected content, not an independent signature. The fixed build used UndefinedBehaviorSanitizer and exited 0. A separate benign network-none container confirmed loopback only, no route, and no administrator home or Docker socket; container configuration showed CPU 0.25, 128 MiB memory and 32 PIDs. Rootless cgroup CPU/memory/PID enforcement had been separately exercised earlier; these settings and checks do not prove a complete isolation boundary.

## Offline guest fuzzer smoke

On 2026-11-29 a new network-disabled TCG overlay based on a previously provisioned disposable Ubuntu guest built the fixed [fuzzer target](../examples/local-harness/fuzzer-target.c) with Ubuntu Clang 18.1.3 and `-fsanitize=fuzzer,address,undefined`. libFuzzer completed 128 runs with build and run exit 0. The host watchdog observed max 55.25°C and no swap use. The original guest disk was retained; the new overlay and private serial output remain on the reference node. This demonstrates the selected tools running on one benign local target, not crash reproduction, production fuzzing, KVM acceleration or a hostile-code boundary.
