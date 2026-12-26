.PHONY: test vet fmt check check-common generate parity progress progress-check smoke license-check consumer

generate:
	sh internal/cmd/sdkgen/generate.sh

# Pinned-source tests repeatedly parse upstream declarations under -race.
TEST_TIMEOUT ?= $(if $(strip $(OPENSTACKSDK_SOURCE) $(GOPHERCLOUD_METADATA)),5m,60s)
CHECK_PACKAGES = ./...

test:
	go test -race -timeout $(TEST_TIMEOUT) $(CHECK_PACKAGES)

smoke:
	python3 internal/cmd/parity/smoke.py

consumer:
	sh internal/cmd/parity/consumer.sh

vet:
	go vet $(CHECK_PACKAGES)

fmt:
	gofmt -w .

parity:
	go run ./internal/cmd/paritycheck

progress:
	python3 internal/cmd/parity/progress.py

progress-check:
	python3 internal/cmd/parity/progress.py --check

license-check:
	python3 internal/cmd/licensing/check.py

check: vet test check-common

check-common: license-check parity progress-check
	unformatted=$$(gofmt -l .) && test -z "$$unformatted"
