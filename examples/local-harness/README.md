# Local harness smoke test

This small offline test runs an educational input in an already-installed rootless Docker image, collects input/output digests and configuration, and retains the stopped container and evidence. It is not a security boundary for hostile targets and is not a general fuzzing or distributed execution framework.

Prerequisites: a running rootless Docker daemon, a locally available `hello-world:latest` image, static BusyBox, and an existing writable project directory. Run as the intended unprivileged research account:

```sh
./examples/local-harness/run.sh /path/to/writable/project
```

The script resolves the current user's rootless socket dynamically, fixes network mode to `none`, disallows pulling, uses a read-only container root and drops capabilities. It records the image ID and host BusyBox hash so a later reviewer can identify the inputs; it does not make those inputs portable or immutable across hosts. The writable work directory is a host bind mount. Treat all artifacts as untrusted. See `docs/research-smoke.md` for demonstrated checks and remaining isolation limits. Do not run against external targets.

To check retained smoke artifacts without running a container, use `python3 examples/local-harness/verify.py /path/to/retained-run`. It checks consistency of the recorded input digest, image and BusyBox identifiers, exit/network/read-only configuration and loopback log. It does not establish artifact authenticity, runtime enforcement or security isolation. See `docs/research-environment.md` for boundaries and tool candidates.

## Prepared local C build smoke

After the 24-hour observation is complete **and reviewed**, `build-smoke.sh` can build and run only the fixed benign `local-target.c` in a locally available, reviewed rootless Docker image that contains `/bin/sh`, `cc`, C headers and a compatible UndefinedBehaviorSanitizer runtime. Supply its exact `sha256:` image ID and a writable private local evidence directory. It will not pull images.

```sh
./examples/local-harness/build-smoke.sh sha256:IMAGE_ID /path/to/evidence "$HOME/wt-validation/stability/observe-20261128-010614" --observation-reviewed
```

Use the actual 64-digit image ID, not the placeholder. The script checks the recorded completion marker before creating a container; the flag asserts the operator has also inspected the observation. It mounts only the fixed C source read-only; uses no network, a read-only root, an unprivileged UID, dropped capabilities, 0.25 CPU, 256 MiB RAM/swap total and 64 PIDs; bounds `/work`, `/tmp`, `/dev/shm` and client output, rejects images declaring `VOLUME`, and checks Docker reports exactly the approved read-only bind before starting. It retains the stopped container and local evidence. Other engine-provided mounts such as `/proc`, `/sys` and `/dev` remain subject to Docker defaults and its configuration. The reviewed image and Docker daemon remain trusted, and rootless containers share the host kernel. This is not permission to run untrusted targets and does not prove isolation. On 2026-11-29 the script ran under the reference node service account with a digest-pinned Docker Official GCC 13.5 image. The initial attempt failed because /work was noexec; after explicitly allowing execution in that bounded tmpfs, compilation and the fixed program succeeded with exit 0. Inspection showed the configured limits and flags; this does not establish a hostile-code boundary or clean-node behavior.

Docker calls are timeout-bounded. A timed-out create can leave a stopped container whose ID was not returned; inspect the daemon before retrying and do not remove unrelated containers. If the daemon is unresponsive, a started container may continue running; confirm its state before retrying.

A separate benign network-none probe on the reference node found only loopback, no route, no administrator home and no Docker socket; it exited 0 with configured CPU, memory and PID limits. Raw evidence and stopped containers are retained locally under the service account. These probes do not prove network escape resistance.
