# Reference validation status

The reference node completed a 30-minute 12-worker CPU test, a 16 GiB memory integrity test, brief bounded file-based SSD tests, and a 24-hour sampled observation. The 24-hour observation did not apply continuous maximum load, and sampled service state does not establish remote SSH or Drive outage independence.

A rootless container processed a harmless local target with scoped resource and network settings. A no-network KVM-accelerated Ubuntu guest completed a benign task and selected host-path checks. Neither proves comprehensive isolation against hostile code. Herdr agent interaction was exercised locally; real multi-node behavior remains unverified.

Long-duration maximum GPU and combined CPU, memory, SSD and GPU load, performance under contention, management responsiveness and network throughput require additional evidence. See [the current status](../STATUS.md) and [the reference-node review](reference-node-observation-review.md). Do not publish the reference machine's raw logs or private identifiers.
