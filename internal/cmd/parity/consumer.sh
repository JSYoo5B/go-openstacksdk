#!/bin/sh
# Compile the checked-in client in an isolated module without running it.
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT HUP INT TERM
export GOWORK=off
cp "$root/examples/create-server/main.go" "$work/"
cd "$work"
go mod init example.com/sdk-consumer
sdk=github.com/JSYoo5B/go-openstacksdk
if [ -n "${SDK_VERSION:-}" ]; then
    go get "$sdk@$SDK_VERSION"
else
    go mod edit -require="$sdk@v0.0.0" -replace="$sdk=$root"
fi
go mod tidy
go list -m -f '{{.Path}} {{.Version}}' "$sdk"
go build -mod=readonly ./...
