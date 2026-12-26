# Diagnosing slow cancellation tests

The [Go 1.27.2 CI job at 90f3d72c](https://github.com/JSYoo5B/go-openstacksdk/actions/runs/51894217323/job/160442462800) timed out in `api` at 60.103 seconds. Its stack dump showed three Cyborg handlers waiting for request cancellation while `httptest.Server.Close` waited for those handlers. A local run reproduced the timeout with one unfinished profile-create test.

## Why cleanup waited

A client can observe its 50 ms deadline while the HTTP/1 server is still waiting for a request body. [Go 1.27.2 starts background reads for disconnect detection after the body reaches EOF](https://github.com/golang/go/blob/go1.27.2/src/net/http/server.go#L2140-L2146). A blocking fixture that ignores a POST or PATCH body can therefore hold up cleanup until its safety timer fires.

The 26 affected handlers now consume their finite request bodies before waiting on the request context. See the [Cyborg helper](../api/cyborg_cloud_helpers_test.go) and [Octavia pool test](../api/octavia_pools_test.go). This is specific to handlers that deliberately withhold a response. Handlers that verify a payload need to read and check it themselves.

The client deadlines, two- and five-second safety timers, cause and request-count assertions, and 60-second package limit are unchanged.

## Local HTTP fixture measurements

Each row is one uncached test run on Go 1.27.2, darwin/arm64. The command time includes any compilation and linking. Every completed run passed 1,970 top-level tests and 10,046 subtests with no skips.

| Fixture changes | Package time | Command time | Result |
| --- | ---: | ---: | --- |
| Baseline | 61.061 s | 63.82 s | Timeout after 12,015 pass events |
| Cyborg | 51.524 s | 53.53 s | Pass |
| Cyborg, Ironic and Octavia | 47.696 s | 89.68 s | Pass |
| Add Mistral and Zaqar message and claim handlers | 42.872 s | 156.73 s | Pass |
| All 26 affected handlers | 23.265 s | 63.67 s | Pass |

The final run covered the same test and subtest names as the previous run. The 20 additional cancellation cases across Blazar, Heat, Ironic, Magnum, Manila, Octavia, Trove, Zaqar and Zun fell from 2.00–2.01 seconds each to 0.05 seconds each. The Glance test for an intentional polling delay still took 2.01 seconds.

These samples measure fixture behavior. They do not measure SDK throughput or authenticated OpenStack performance.

## Reproduce the 60-second CI check

Use Go 1.27.2 on `PATH` and run the package alone from the repository root.

```sh
mkdir -p .reports
/usr/bin/time -p env \
  -u OPENSTACKSDK_SOURCE -u GOPHERCLOUD_METADATA -u SDKGEN_OPENSTACKSDK_SOURCE \
  GOTOOLCHAIN=local GOWORK=off GOMAXPROCS=2 GOFLAGS=-p=4 GOGC=50 \
  go test -race -count=1 -timeout=60s -json ./api \
  > .reports/api-race.jsonl 2> .reports/api-race.time
```

Inspect the terminal package event's `Elapsed` value and the command's `real` time separately. The package timeout covers test-binary execution. The `-count=1` flag disables test-result caching while retaining the build cache. The [full source-backed checks](testing.md#source-backed-generator-validation) require both pinned inputs.

The `-p` setting bounds concurrent build commands and package binaries. Within one binary, `-parallel` limits tests using `t.Parallel` and defaults to `GOMAXPROCS`. Parallel tests and nested subtests overlap, so summing their durations overstates elapsed time. Check timeout stacks for cleanup delays before changing any wait. Tests such as `TestGlanceTaskWaitRepeated396KeepsBudgetAndPausesAfterCreate` deliberately exercise the operation's polling interval.
