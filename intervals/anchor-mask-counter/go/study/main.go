package main

import (
	"crypto/sha256"
	"encoding/binary"
	"encoding/csv"
	"fmt"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"time"
)

func must(e error) {
	if e != nil {
		panic(e)
	}
}
func number(s string) int { n, e := strconv.Atoi(s); must(e); return n }
func main() {
	if len(os.Args) != 2 {
		panic("usage: interval-study SCHEDULE.csv")
	}
	schedule := os.Args[1]
	f, e := os.Open(schedule)
	must(e)
	defer f.Close()
	rows, e := csv.NewReader(f).ReadAll()
	must(e)
	out := csv.NewWriter(os.Stdout)
	defer out.Flush()
	must(out.Write([]string{"family", "n", "w", "c", "rep", "sha256", "method", "order", "elapsed_ns", "calls", "result", "verified"}))
	batch := make(map[string]int64)
	for _, r := range rows[1:] {
		n, c, rep := number(r[1]), number(r[3]), number(r[4])
		w, e := strconv.ParseUint(r[2], 10, 64)
		must(e)
		want, e := strconv.ParseUint(r[7], 10, 64)
		must(e)
		raw, e := os.ReadFile(filepath.Join(filepath.Dir(schedule), r[5]))
		must(e)
		if len(raw) != 8*n || fmt.Sprintf("%x", sha256.Sum256(raw)) != r[6] {
			panic(r[5])
		}
		keys := make([]uint64, n)
		for i := range keys {
			keys[i] = binary.LittleEndian.Uint64(raw[8*i:])
		}
		for order, name := range strings.Split(r[8], "|") {
			key := r[0] + "/" + r[1] + "/" + name
			chunk := int64(1)
			if rep > 0 {
				chunk = batch[key]
			}
			var elapsed, calls int64
			fn := methods[name]
			var actual uint64
			for {
				start := time.Now()
				for k := int64(0); k < chunk; k++ {
					actual = fn(keys, w, c)
					if actual != want {
						panic(fmt.Sprintf("%s %s: %d != %d", r[5], name, actual, want))
					}
				}
				elapsed += max(int64(1), time.Since(start).Nanoseconds())
				calls += chunk
				if rep == 0 || elapsed >= 250000 || calls == 4096 {
					break
				}
				chunk = min(4096-calls, ((500000-elapsed)*calls+elapsed-1)/elapsed)
			}
			if rep == 0 {
				batch[key] = min(int64(4096), (500000+elapsed-1)/elapsed)
			}
			must(out.Write([]string{r[0], r[1], r[2], r[3], r[4], r[6], name, strconv.Itoa(order), strconv.FormatInt(elapsed, 10), strconv.FormatInt(calls, 10), strconv.FormatUint(actual, 10), "yes"}))
		}
	}
}
