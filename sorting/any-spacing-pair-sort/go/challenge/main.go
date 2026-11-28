package main

import (
	"crypto/sha256"
	"encoding/binary"
	"encoding/csv"
	"fmt"
	"math/rand"
	"os"
	"path/filepath"
	"runtime"
	"slices"
	"strconv"
	"time"
)

func checked(input []uint64) {
	want := slices.Clone(input)
	slices.Sort(want)
	for _, m := range methods {
		v := slices.Clone(input)
		m.sort(v)
		if !slices.Equal(v, want) {
			panic(m.name + " incorrect")
		}
	}
}

func testControls() {
	// Exhaust small bounded keys plus top-bit and unsigned extrema for our three new controls.
	vals := []uint64{0, 1, 2, (1 << 63) - 1, 1 << 63, ^uint64(0)}
	var visit func([]uint64)
	visit = func(v []uint64) {
		for _, f := range []func([]uint64) string{presenceBitmap, counting16, verifiedProgression} {
			x := slices.Clone(v)
			w := slices.Clone(v)
			slices.Sort(w)
			f(x)
			if !slices.Equal(x, w) {
				panic("unsigned control")
			}
		}
		if len(v) < 5 {
			for _, a := range vals {
				visit(append(v, a))
			}
		}
	}
	visit(nil)
	checked([]uint64{^uint64(0), 0, 0, 8, 1 << 63})
	checked([]uint64{21, 1, 11, 31})
	checked([]uint64{^uint64(0) - 3, ^uint64(0), ^uint64(0) - 2})
}

func main() {
	testControls()
	if len(os.Args) != 3 {
		panic("expected fixtures.csv fixture-directory")
	}
	file, e := os.Open(os.Args[1])
	if e != nil {
		panic(e)
	}
	rows, e := csv.NewReader(file).ReadAll()
	file.Close()
	if e != nil {
		panic(e)
	}
	fmt.Fprintf(os.Stderr, "%s %s/%s GOMAXPROCS=%d methods=%d\n", runtime.Version(), runtime.GOOS, runtime.GOARCH, runtime.GOMAXPROCS(0), len(methods))
	writer := csv.NewWriter(os.Stdout)
	defer writer.Flush()
	writer.Write([]string{"panel", "n", "seed", "sha256", "round", "order", "method", "ns", "route", "verified"})
	schedule := rand.New(rand.NewSource(2743451))
	cases := rows[1:]
	schedule.Shuffle(len(cases), func(i, j int) { cases[i], cases[j] = cases[j], cases[i] })
	slices.SortStableFunc(cases, func(a, b []string) int {
		if a[2] == "0" && b[2] != "0" {
			return -1
		}
		if b[2] == "0" && a[2] != "0" {
			return 1
		}
		return 0
	})
	for _, r := range cases {
		raw, e := os.ReadFile(filepath.Join(os.Args[2], r[3]))
		if e != nil {
			panic(e)
		}
		n, e := strconv.Atoi(r[1])
		if e != nil {
			panic(e)
		}
		if len(raw) != 8*n || fmt.Sprintf("%x", sha256.Sum256(raw)) != r[4] {
			panic("input checksum")
		}
		original := make([]uint64, n)
		for i := range original {
			original[i] = binary.LittleEndian.Uint64(raw[8*i:])
		}
		expected := slices.Clone(original)
		slices.Sort(expected)
		for round := 0; round < 9; round++ {
			for pos, k := range schedule.Perm(len(methods)) {
				keys := slices.Clone(original)
				m := methods[k]
				begin := time.Now()
				route := m.sort(keys)
				elapsed := time.Since(begin).Nanoseconds()
				if !slices.Equal(keys, expected) {
					panic(m.name + " on " + r[3])
				}
				if e := writer.Write([]string{r[0], r[1], r[2], r[4], strconv.Itoa(round), strconv.Itoa(pos), m.name, strconv.FormatInt(elapsed, 10), route, "true"}); e != nil {
					panic(e)
				}
			}
		}
	}
}
