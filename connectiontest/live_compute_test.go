//go:build acceptance

package connectiontest_test

import (
	"context"
	"os"
	"testing"
	"time"

	sdk "github.com/JSYoo5B/go-openstacksdk"
	"github.com/JSYoo5B/go-openstacksdk/resource"
)

// TestLiveComputeRead authenticates and reads one explicitly selected server.
// Keep deployment-specific values and response bodies out of the test log.
func TestLiveComputeRead(t *testing.T) {
	id := os.Getenv("SDK_ACCEPTANCE_SERVER_ID")
	if id == "" || (os.Getenv("OS_CLOUD") == "" && os.Getenv("OS_AUTH_URL") == "") {
		t.Fatal("set SDK_ACCEPTANCE_SERVER_ID and configure OS_CLOUD or OS_AUTH_URL")
	}
	ref := resource.ID(id)
	if err := ref.Validate(); err != nil {
		t.Fatal("invalid SDK_ACCEPTANCE_SERVER_ID")
	}
	ctx, cancel := context.WithTimeout(t.Context(), time.Minute)
	defer cancel()
	conn, err := sdk.Connect(ctx)
	if err != nil {
		t.Fatalf("authentication failed (%T)", err)
	}
	service, err := conn.Compute(ctx)
	if err != nil {
		t.Fatalf("compute discovery failed (%T)", err)
	}
	server, err := service.Servers.Find(ctx, ref)
	if err != nil {
		t.Fatalf("server lookup failed (%T)", err)
	}
	if server == nil || server.ID != id {
		t.Fatal("server lookup did not return the requested identity")
	}
}
