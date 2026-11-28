package main

import (
	"encoding/binary"
	"encoding/csv"
	"fmt"
	pp "github.com/xdlbx/algorithms/intervals/peak-pair-profile/go"
	"os"
	"path/filepath"
	"slices"
	"strconv"
	"strings"
	"time"
)

func need(err error) {
	if err != nil {
		panic(err)
	}
}
func number(s string) uint64 { n, err := strconv.ParseUint(s, 10, 64); need(err); return n }
func main() {
	file, err := os.Open(os.Args[2])
	need(err)
	defer file.Close()
	rows, err := csv.NewReader(file).ReadAll()
	need(err)
	fmt.Println("language,stage,source,id,w,worker,method,elapsed_ns,calls,verified,n,sha256,profile")
	for _, r := range rows[1:] {
		w := number(r[3])
		input, err := os.ReadFile(filepath.Join(os.Args[1], r[4]))
		need(err)
		x := make([]uint64, len(input)/8)
		for i := range x {
			x[i] = binary.LittleEndian.Uint64(input[i*8:])
		}
		if !slices.IsSorted(x) {
			panic("unsorted")
		}
		answer := []pp.Bucket{}
		for _, v := range strings.Split(r[5], "|") {
			l, h, ok := strings.Cut(v, ":")
			if !ok {
				panic("profile")
			}
			answer = append(answer, pp.Bucket{Peak: int(number(l)), Phases: number(h)})
		}
		for _, name := range strings.Split(r[6], "|") {
			f := pp.ControlMethods()[name]
			if f == nil || !slices.Equal(f(x, w), answer) {
				panic(name + " " + r[2] + " warm")
			}
			calls := 0
			var elapsed time.Duration
			for calls < 5 || elapsed < 5*time.Millisecond {
				start := time.Now()
				out := f(x, w)
				elapsed += time.Since(start)
				if !slices.Equal(out, answer) {
					panic(name + " " + r[2])
				}
				calls++
			}
			fmt.Printf("go,%s,%s,%s,%d,%s,%s,%d,%d,yes,%d,%s,%s\n", r[0], r[1], r[2], w, os.Args[3], name, elapsed.Nanoseconds(), calls, len(x), r[7], r[5])
		}
	}
}
