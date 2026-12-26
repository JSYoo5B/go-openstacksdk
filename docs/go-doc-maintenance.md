# Maintaining Go API documentation

Start with the exported declaration and its direct callers. Check what the caller can supply, what the SDK sends, and what the caller receives on success or failure. Keep the [support ledger](sdk-support-ledger.md), [operation reviews](../api/sdk_reviews.json) and usage guide consistent with that evidence.

## Find the owning source

| Surface | Where to edit |
| --- | --- |
| Handwritten methods, types and options | Edit the declaration comment. Put operation details beside the API and shared policies in `docs/`. |
| Generated wrappers | [`main.go`](../internal/cmd/sdkgen/main.go) emits native wrappers. Check the [generator guide](../internal/cmd/sdkgen/README.md) for specialized emitters. |
| Generated package comments | [`package_docs.go`](../internal/cmd/sdkgen/package_docs.go) writes `doc_generated.go`. A package comment in a handwritten non-test Go file suppresses generation, even outside `doc.go`. |
| Service READMEs and examples | [`service_docs.go`](../internal/cmd/sdkgen/service_docs.go) writes service overviews and `example_generated_test.go`. Generated Markdown may lack a generation notice. |
| Inventories | [`inventory.py`](../internal/cmd/parity/inventory.py) records the Python inventory. The Go generator writes `api/gophercloud_inventory.json`. |

For generated documentation, change the English emitter, update affected documentation assertions and regenerate. When behavior changes, update the implementation, behavior tests, `api/sdk_reviews.json` and usage documentation together. Preserve unresolved and partial contracts.

## Inspect the public Go view

Run these commands from the repository root. Check that Go, its compiler and `gofmt` use the same Go 1.27.2 reference installation. An inherited `GOROOT` can select a different standard library. Keep examples compatible with the Go 1.25 minimum in [`go.mod`](../go.mod).

```sh
go version
go env GOROOT GOTOOLDIR
command -v gofmt
go doc . Connect
go doc ./resource Ref
go doc ./resource WithTimeout
go doc ./resource WithUnlimitedWait
go doc ./request IgnoreMissing
go doc ./resource IgnoreMissing
go doc ./network/v2/extensions/localipassociations API.Find
```

Use a concrete package path for each `go doc` invocation. Read the rendered text for defaults and failure behavior that a signature alone cannot convey. Start an exported comment with the declaration name. A short comment for [`resource.WithTimeout`](../resource/options.go) could read as follows.

```go
// WithTimeout sets the SDK wait timeout. The duration must be positive.
// Use WithUnlimitedWait to remove the SDK timeout. Parent context deadlines still apply.
```

Check option order and validation timing in the operation that applies the option. A later `WithTimeout` can reinstate a bounded wait after `WithUnlimitedWait`. State when the budget begins and whether invalid options fail before discovery, lookup or mutation.

## Compare the contract with the evidence

The [local IP association lookup](../network/v2/extensions/localipassociations/api.go) illustrates why a Python method name alone is insufficient.

```go
func (a *API) Find(ctx context.Context, localIPID, nameOrID string, options ...FindOption) (*LocalIPAssociation, error)
```

Go takes the parent immediately after `ctx`. The [pinned Python method](https://github.com/openstack/openstacksdk/blob/ef55d7d1666099f50bf1e1c40b59d7e7b72a51fe/openstack/network/v2/_proxy.py#L2020-L2026) takes `name_or_id` before `local_ip`. Go tries a direct GET and falls back to a list after a clean 400, 403 or 404. A missing association returns `nil, nil` by default. Passing `request.IgnoreMissing(false)` requests an error. The separate `resource.IgnoreMissing(err)` adapter handles clean 404 errors.

Check the [result model](../network/v2/extensions/localipassociations/model.go) against the HTTP fixture. `LocalIPAssociation.LocalIPID` identifies the bound parent. `Wire` can retain a different `local_ip_id` from the server. A declared `Resource` field can project to null even when the response omitted it.

Review these points wherever the operation distinguishes them.

- Identify required [IDs and names](finding-identities.md), duplicate handling, [parent scope](scoped-resources.md), [paging](listing.md), permissions and [microversions](microversions.md).
- Describe accepted options, protected fields, defaults and encoding. Preserve distinctions among omission, null, false, zero and empty values. [Metadata operations](../blockstorage/metadata/README.md) illustrate how nil and empty collections differ.
- State when the SDK snapshots options, which caller-owned values it copies and who closes readers or writers. Specify retained headers, status codes and partial results.
- Distinguish acknowledgement from [observed completion](service-waits.md). Explain cancellation boundaries. Local cancellation cannot roll back remote work. Avoid replaying uncertain mutations.

## Verify sources and regeneration

Use the Python revision in [`manifest.json`](../api/openstacksdk/manifest.json), Python 3.14 as `python3` for AST fingerprints, and Gophercloud v2.15.0 with its [checksums](../go.sum). Preserve fingerprints, [licenses and attribution](licensing.md). A matching source fingerprint identifies the comparison input. It cannot establish complete SDK equivalence.

For prose edits, check rendered comments and links. For implementation or template changes, run focused regressions and [full validation](testing.md). In a clean candidate checkout, set `OPENSTACKSDK_SOURCE` to the pinned checkout and `GOPHERCLOUD_METADATA` to the compiled `go list -deps -export -json` stream prepared as in [`generate.sh`](../internal/cmd/sdkgen/generate.sh). Keep the referenced export files available. The checked-in inventory cannot replace that stream.

```sh
(
    set -eu
    : "${OPENSTACKSDK_SOURCE:?Set the pinned Python source checkout}"
    : "${GOPHERCLOUD_METADATA:?Set compiled Gophercloud v2.15.0 metadata}"
    test -s "$GOPHERCLOUD_METADATA"
    export OPENSTACKSDK_SOURCE GOPHERCLOUD_METADATA
    export SDKGEN_OPENSTACKSDK_SOURCE="$OPENSTACKSDK_SOURCE"
    export GOFLAGS=-p=2 GOMAXPROCS=2 GOWORK=off GOTOOLCHAIN=local
    unset SDK_VERSION
    make check
    make smoke
    make consumer
    go test -tags=acceptance -run '^$' ./connectiontest
    sh internal/cmd/sdkgen/generate.sh --verify
    git diff --stat HEAD
    git diff --quiet HEAD
    test -z "$(git ls-files --others --exclude-standard)"
)
```

Missing source inputs can cause tests to skip. The verification script prepares fresh metadata, runs uncached generator tests and rewrites inventories and bindings. Inspect the diff summary before reviewing affected files. During editing, compare regenerated outputs with the intended patch.

Record tool versions, commands, cache use and results. Smoke covers nine local HTTP fixture groups. The consumer above uses a local replacement. The tagged command compiles acceptance code without contacting a cloud. [Authenticated reads](testing.md#authenticated-compute-read) and [published module retrieval](release-milestones.md) require separate evidence.

Before publication, check the patch, hidden CI files and shared reports for private paths, hostnames, endpoints and logs. Keep credentials out of examples. Preserve synthetic fixtures, intentional non-ASCII inputs and public attribution.
