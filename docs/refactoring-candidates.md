# Refactoring candidates

These proposals follow the review of snapshot and backup waits at `90f3d72c`.
Both preserve the exported API. Neither is a release blocker.

| ID | Status | Priority | Scope |
| --- | --- | --- | --- |
| WAIT-1 | Proposed | P2 | Resolve mutation wait options once across five production files |
| WAIT-2 | Proposed | P3 | Share pacing checks across two test files and an optional test helper |

## WAIT-1. Pass resolved settings to the polling loop

Each entry point below validates `policy.WaitOptions` before HTTP. When polling
starts, its wait method calls `newMutationWait` in
`internal/cloudsnapshot/mutation_wait.go`, which resolves the same options
again and ignores the error.

| File under `internal/cloudsnapshot` | Entry point | Polling method on `*reader` |
| --- | --- | --- |
| `create.go` | `Create` | `waitCreate` |
| `delete.go` | `Delete` | `waitDelete` |
| `backup_create.go` | `CreateBackup` | `waitBackupCreate` |
| `backup_delete.go` | `DeleteBackup` | `waitBackupDelete` |

Pass the validated `resource.WaitSettings` through these methods to
`newMutationWait`. This removes the second resolution and ignored error.
Keep `resolveMutationWait` in `internal/cloudsnapshot/mutation_options.go`
and `resource.ResolveWait` in `resource/wait_settings.go` unchanged.

- Validate even when waiting is disabled. Start the timer after acknowledgement
  and any initial readiness check. An initially `available` create needs no poll.
- Preserve fresh 404 evidence for deletion, parent cancellation and the
  loop-boundary budget. Do not abort a slow HTTP call on budget expiry or
  replay a mutation whose outcome is uncertain.
- Preserve independent ownership and publication of `Created`, `Deleted`,
  `LastAccepted`, readiness values and actual resource evidence.

Run the full `blockstorage` race suite. Key regression tests include
`TestSnapshotAndBackupWaitOptionsRejectedBeforeHTTP`,
`TestCreateVolumeSnapshotPositiveWaitBudgetBeginsAfterCreationAndDoesNotAbortSlowTargetGET`
and `TestVolumeBackupMutationPositiveBudgetStartsAfterMutationAndAllowsSlowTerminalHTTP`.
Check the pacing tests below, then run [source-backed validation](testing.md)
and confirm regeneration leaves the API and wire contracts unchanged.

## WAIT-2. Share pacing observations and minimum-gap assertions

Both tests record four polls under a mutex and check that a growing
`WithWaitStrategy` overrides an earlier minute-long `WithPollInterval`.

| File under `blockstorage` | Test | Minimum gaps |
| --- | --- | --- |
| `snapshot_wait_strategy_test.go` | `TestSnapshotWaitStrategyPacesPolls` | 5, 10, 20 ms |
| `backup_delete_wait_strategy_test.go` | `TestDeleteVolumeBackupWaitStrategy` | 2, 4, 8 ms |

Share the recorder and lower-bound assertions in an unexported
`blockstorage_test` helper. Keep each schedule and HTTP handler in its test.
Retain the snapshot's `available` result and the backup's pre-delete lookup,
acknowledgement and fresh 404. Keep both names. Four contracts in
`api/sdk_reviews.json` cite the snapshot test. Run both named tests and
the full `blockstorage` suite under the race detector. Preserve all
result and poll-count assertions
without adding wall-clock upper bounds.

## Pinned Python behavior

The links use the revision in `api/openstacksdk/manifest.json`.

- [Snapshot creation](https://github.com/openstack/openstacksdk/blob/ef55d7d1666099f50bf1e1c40b59d7e7b72a51fe/openstack/cloud/_block_storage.py#L508-L544)
  and [backup creation](https://github.com/openstack/openstacksdk/blob/ef55d7d1666099f50bf1e1c40b59d7e7b72a51fe/openstack/cloud/_block_storage.py#L600-L646)
  wait by default with no timeout.
- [Backup deletion](https://github.com/openstack/openstacksdk/blob/ef55d7d1666099f50bf1e1c40b59d7e7b72a51fe/openstack/cloud/_block_storage.py#L758-L797)
  and [snapshot deletion](https://github.com/openstack/openstacksdk/blob/ef55d7d1666099f50bf1e1c40b59d7e7b72a51fe/openstack/cloud/_block_storage.py#L799-L836)
  default to acknowledgement and pass the timeout to the proxy when waiting.
- [`iterate_timeout`](https://github.com/openstack/openstacksdk/blob/ef55d7d1666099f50bf1e1c40b59d7e7b72a51fe/openstack/utils.py#L53-L101)
  defaults to two-second polling and checks expiry at loop boundaries.
  Go rejects nonpositive timeout and interval options before HTTP and
  supports growing wait strategies as an extension.
