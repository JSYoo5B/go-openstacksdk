# Testing

Run commands at the repository root with a supported Go toolchain. Go 1.27.2 is the formatting reference; the module's minimum language/toolchain requirement remains Go 1.25.

```sh
make check
make smoke
go build ./...
```

`make check` runs the license check, `go vet ./...`, `go test -race ./...`, support-reference validation, generated progress validation, and `gofmt` cleanliness. The package timeout defaults to 60 seconds, or five minutes when either generator test input is set to allow for repeated upstream parsing under the race detector. Override it with `TEST_TIMEOUT`. Use the reference toolchain's `gofmt` as well as its `go` command. `make smoke` selects nine test groups covering server/network, volume, image, secret, and Swift object workflows. It fails when a required group is missing or skipped, and writes `.reports/core-smoke.json` and `.reports/core-smoke.log`.

## Source-backed generator validation

`make generate` downloads pinned Gophercloud metadata and reads a pinned Python openstacksdk checkout as AST data. `SDKGEN_OPENSTACKSDK_SOURCE` can select an existing related-source checkout; the generator verifies the pinned source. The filter-manifest extractor requires Python 3.14 because its recorded AST hashes depend on the parser minor version. Python is not a product runtime dependency.

Generator tests use `OPENSTACKSDK_SOURCE` for an explicitly supplied upstream checkout and `GOPHERCLOUD_METADATA` for compiled Gophercloud metadata. Without these inputs, the corresponding source-backed portions skip; fixture-based tests still run. Set both variables for a complete source-backed generator run. No fixed checkout or metadata location is assumed.

```sh
make generate
make progress
make check
```

Generated code and documentation must remain reproducible. Test generation against the same source pins, compare outputs, and review changes rather than inferring parity from successful generation.

## Verification scope

Tests use Gophercloud test helpers and disposable HTTP servers to verify paths, encoded queries, request bodies, headers, accepted statuses, response ownership, exact numbers, nullable fields, iteration, context cancellation, and partial failures. Negative cases check protected fields, unsafe continuations, duplicate identities, malformed responses, errors after acceptance, and mutation replay boundaries.

Pinned-source AST comparisons and bounded Python references verify only their declared scope. Local HTTP tests do not exercise real credentials, deployment policy overrides, service databases, or asynchronous daemon completion. An import acknowledgement is separate from an ACTIVE image; a deletion acknowledgement is separate from observed absence. Live cloud acceptance requires a disposable authorized deployment and explicit role/version/configuration evidence.

Development checks run locally with HTTP fixtures. Live integration requires an authorized disposable deployment. Keep generated reports untracked. Examples that mutate resources require deliberately supplied cloud configuration and inputs.

## CI and independent builds

The SDK checks workflow builds all packages, compiles the external client and runs the HTTP smoke suite on Go 1.25.x and 1.27.2 with automatic toolchain upgrades disabled. A separate Go 1.27.2 reference job runs the shared license, support-reference, generated progress and formatting checks once. It also compiles the tagged acceptance test without contacting a cloud and verifies regeneration against the pinned sources. Every job rejects tracked changes and untracked non-ignored files.

Separate Go 1.27.2 runners split vet and race testing by product. CI discovers the vet packages with `go list ./...` and the race packages with `go list -race ./...`. In each list, the root package and packages under `common`, `examples`, `utils`, `request`, `resource` and `projectcleanup` run together. CI automatically groups all other packages by top-level directory. Locally, `make check` still runs the shared checks, vet and race tests across the whole module.

The plan job prepares the Go module cache and, on a build cache miss, compiles the root SDK with `go build -race .`. Product runners restore these caches without uploading their own test results. The two independent build jobs keep their per-toolchain caches. The tooling job tests the CI scripts and runs actionlint.

Each new pull request revision cancels the previous run for that pull request. Pushes, tags and manual runs remain independent. The **SDK verification** check requires all five groups of jobs to succeed. Its optional timing table lists product runners by elapsed time, including setup and cleanup. The checks still determine the result when timing data is unavailable.

To reproduce the source-backed step in a clean checkout with Python 3.14 as `python3` and Go 1.27.2 on the path, run the following commands. The script fetches or uses the pinned checkout, prepares compiled metadata, runs generator tests with both inputs, then rewrites the Python inventory and SDK bindings. The final checks detect differences from the checkout.

```sh
sh internal/cmd/sdkgen/generate.sh --verify
git diff --exit-code
test -z "$(git ls-files --others --exclude-standard)"
```

See [external builds](install.md#consumer-api-compilation) for the local and published module checks.

## Authenticated Compute read

Only use an authorized disposable deployment. Configure `OS_CLOUD` or the usual `OS_AUTH_URL` authentication variables, then set `SDK_ACCEPTANCE_SERVER_ID` to an existing server visible to that project. Run only the tagged test:

```sh
go test -tags=acceptance -count=1 -run '^TestLiveComputeRead$' ./connectiontest
```

The test requires explicit inputs, authenticates, resolves Compute and looks up that server by ID within one minute. It checks the returned ID and performs no server mutations. Record the deployment release, role and microversion separately without credentials or identifying endpoints. This check covers one authorized read. It gives no evidence for denied requests, writes or asynchronous completion.

## Resource page benchmark

```sh
go test -run '^$' -bench '^BenchmarkBodyRecordPage$' -benchmem ./resource
```

The benchmark measures pairing typed results with owned JSON fields for 1, 100 and 1,000 rows, including nullable extension fields and a large integer. Each operation handles one page. It excludes transport and native model extraction.

## Maintainer workflows

The [Go documentation maintenance manual](go-doc-maintenance.md) covers exported API comments, generated documentation, pinned references, and review commands. The [performance notes](performance-notes.md) record measured validation bottlenecks and reproduction recipes. The [refactoring candidate registry](refactoring-candidates.md) tracks proposed maintenance work and the checks required before implementation.
