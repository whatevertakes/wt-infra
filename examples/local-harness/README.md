# Local harness smoke test

This small offline test runs an educational input in an already-installed rootless Docker image, collects input/output digests and configuration, and retains the stopped container and evidence. It is not a security boundary for hostile targets and is not a general fuzzing or distributed execution framework.

Prerequisites: a running rootless Docker daemon, a locally available `hello-world:latest` image, static BusyBox, and an existing writable project directory. Run as the intended unprivileged research account:

```sh
./examples/local-harness/run.sh /path/to/writable/project
```

The script resolves the current user's rootless socket dynamically, fixes network mode to `none`, disallows pulling, uses a read-only container root and drops capabilities. It records the image ID and host BusyBox hash so a later reviewer can identify the inputs; it does not make those inputs portable or immutable across hosts. The writable work directory is a host bind mount. Treat all artifacts as untrusted. See `docs/research-smoke.md` for demonstrated checks and remaining isolation limits. Do not run against external targets.
