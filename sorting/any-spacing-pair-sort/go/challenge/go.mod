module github.com/xdlbx/algorithms/sorting/any-spacing-pair-sort/go/challenge

go 1.25

require (
	github.com/jfcg/sorty/v2 v2.1.3
	github.com/klauspost/radsort v1.1.0
	github.com/shawnsmithdev/zermelo/v2 v2.1.0
	github.com/xdlbx/algorithms/sorting/any-spacing-pair-sort/go v0.0.0
	github.com/xdlbx/algorithms/sorting/exact-slot-sort/go v0.0.0
	github.com/xdlbx/algorithms/sorting/mean-width-pair-sort/go v0.0.0
	github.com/xdlbx/algorithms/sorting/one-spill-sort/go v0.0.0
	github.com/xdlbx/algorithms/sorting/twin-bucket-sort/go v0.0.0
)

require github.com/jfcg/sixb/v3 v3.0.0 // indirect

replace github.com/xdlbx/algorithms/sorting/exact-slot-sort/go => ../../../exact-slot-sort/go

replace github.com/xdlbx/algorithms/sorting/one-spill-sort/go => ../../../one-spill-sort/go

replace github.com/xdlbx/algorithms/sorting/twin-bucket-sort/go => ../../../twin-bucket-sort/go

replace github.com/xdlbx/algorithms/sorting/any-spacing-pair-sort/go => ..

replace github.com/xdlbx/algorithms/sorting/mean-width-pair-sort/go => ../../../mean-width-pair-sort/go
