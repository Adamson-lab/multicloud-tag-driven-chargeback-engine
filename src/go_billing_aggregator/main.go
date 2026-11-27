package main

import (
	"crypto/sha256"
	"encoding/hex"
	"fmt"
)

type FocusLineItem struct {
	Provider           string
	CostCenter         string
	EffectiveCostCents int64
}

func ComputeBatchHash(items []FocusLineItem) string {
	h := sha256.New()
	for _, it := range items {
		h.Write([]byte(fmt.Sprintf("%s|%s|%d;", it.Provider, it.CostCenter, it.EffectiveCostCents)))
	}
	return hex.EncodeToString(h.Sum(nil))
}

func main() {
	items := []FocusLineItem{
		{Provider: "AWS", CostCenter: "CC-1042", EffectiveCostCents: 41250000},
		{Provider: "AZURE", CostCenter: "CC-2088", EffectiveCostCents: 38945075},
		{Provider: "GCP", CostCenter: "CC-3015", EffectiveCostCents: 24830025},
	}
	var total int64
	for _, it := range items {
		total += it.EffectiveCostCents
	}
	fmt.Printf("MTCP Go FOCUS Aggregator | Records: %d | Total: $%.2f | Hash: %s\n",
		len(items), float64(total)/100.0, ComputeBatchHash(items))
}
