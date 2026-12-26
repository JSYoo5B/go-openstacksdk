# Service Waits

Python openstacksdk mappings, contracts and differences for these operations are recorded in the review ledger, `api/sdk_reviews.json`.

## Shared rules

**Common waits.** `Collection.Wait` polls until the status equals the target, compared case-insensitively, and `Collection.WaitDeleted` polls until a 404 or a `deleted` status. Both default to a five-minute timeout and a two-second interval. A resource that disappears during `Wait` ends it with `resource.FailedStateError` for status `missing`.

**Options.** Every wait takes `resource.WaitOption` values:

- `WithTimeout` and `WithUnlimitedWait` set the time budget;
- `WithPollInterval` sets a fixed interval, and `WithWaitStrategy` picks a fixed, linear or exponential schedule with optional jitter (a Go-only extension; Python waits use a fixed interval);
- `WithFailureStates` replaces the failure statuses, and `WithStatusAttribute` selects another string field as the status;
- `WithProgressCallback` runs a `func(int) error` after each nonterminal poll, and a returned error stops the wait; `WithProgress` sends the same value on a caller-owned channel, blocking until it is received or the context ends, never closing it and sending nothing after the wait returns. With both set, the callback runs first and an error suppresses that step's send.

Use `resource.WithUnlimitedWait()` to remove the SDK deadline. The caller context still applies. Both `resource.WithTimeout` and `resource.WithPollInterval` require a positive duration. Invalid options fail validation even if a later option would override them. Among valid options for the same control, the last wins, including when combining a poll interval and a wait strategy.

Volume creation, attachment, detachment, deletion and snapshot and backup mutations default to unlimited waiting when enabled. They validate wait controls even with waiting disabled. Image creation with `WithCreateImportWait()` defaults to five minutes. Swift object status waits default to unlimited and object deletion waits to 120 seconds. These waits use two-second polls by default.

**Service waits.** Service packages add Python-style helpers with their own defaults: state waits such as `WaitForState` fail on the exact `ERROR` or `error` status and have no SDK timeout, deletion waits such as `WaitForDelete` stop after 120 seconds, and both poll every two seconds. Compute `WaitForServer` waits for `ACTIVE` for up to 120 seconds; Cinder `WaitForAvailable` waits for `available`. Caller options apply after these defaults.

**Operation waits.** Operations that wait as one of their steps, such as creating a volume or an image, take their wait settings as `With<Op>Wait(...resource.WaitOption)` or a `Wait`/`WaitOptions` field. `resource.ResolveWait` applies the operation's own defaults, and a control the operation does not honor (failure states, status attribute or progress) fails with `resource.ErrInvalidOption` before any request.

**Cancellation.** A done context ends the current pause and the wait immediately. Cancelling a wait never rolls back the remote operation, and a wait never infers completion from an accepted request.

## Usage examples

See `example_service_waits1_test.go` in [example_docs_test.go](../example_docs_test.go), compiled by `go test`.

```python
server = conn.compute.wait_for_server(server, wait=60)
```

See `example_service_waits2_test.go` in [example_docs_test.go](../example_docs_test.go), compiled by `go test`.

```python
volume = conn.block_storage.wait_for_status(volume)  # available, wait=None
conn.block_storage.wait_for_delete(volume, wait=None)
```

## References

- [Image Record Waits](../image/image-record-waits.md)
- [Server Ready](../compute/server-ready.md)
- [Resource](../resource/README.md)
- [ Proxy](https://github.com/openstack/openstacksdk/blob/ef55d7d1666099f50bf1e1c40b59d7e7b72a51fe/openstack/compute/v2/_proxy.py#L3244-L3349)
- [ Proxy](https://github.com/openstack/openstacksdk/blob/ef55d7d1666099f50bf1e1c40b59d7e7b72a51fe/openstack/block_storage/v2/_proxy.py#L2373-L2435)
- [ Proxy](https://github.com/openstack/openstacksdk/blob/ef55d7d1666099f50bf1e1c40b59d7e7b72a51fe/openstack/block_storage/v3/_proxy.py#L3775-L3837)
- [ Proxy](https://github.com/openstack/openstacksdk/blob/ef55d7d1666099f50bf1e1c40b59d7e7b72a51fe/openstack/image/v2/_proxy.py#L2299-L2358)
- [Tasks](../image/v2/tasks/README.md)
