package resource

import (
	"encoding/json"
	"fmt"
	"strconv"
	"testing"
)

// Measure the extra work to preserve wire fields after native page extraction.
// Keep fixture construction and transport outside the measured loop.
func BenchmarkBodyRecordPage(b *testing.B) {
	type row struct{ ID, Name string }
	for _, size := range []int{1, 100, 1000} {
		b.Run(fmt.Sprintf("rows=%d", size), func(b *testing.B) {
			values := make([]row, size)
			rows := make([]any, size)
			for i := range values {
				id := strconv.Itoa(i)
				values[i] = row{ID: id, Name: "worker-" + id}
				rows[i] = map[string]any{
					"id": id, "name": values[i].Name, "enabled": false,
					"extension": map[string]any{"count": json.Number("9007199254740993"), "value": nil},
				}
			}
			body := map[string]any{"items": rows}
			b.ReportAllocs()
			for b.Loop() {
				records, err := pairBodyRecords(values, body, "items")
				if err != nil || len(records) != size {
					b.Fatalf("got %d records, want %d, error %v", len(records), size, err)
				}
			}
		})
	}
}
