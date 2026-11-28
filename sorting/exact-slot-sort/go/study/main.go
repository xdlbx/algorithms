package main

import (
	"bufio"
	"crypto/sha256"
	"encoding/binary"
	"encoding/csv"
	"fmt"
	"io"
	"math/rand"
	"os"
	"path/filepath"
	"slices"
	"strconv"
	"time"
)

func readWords(buf []byte) []uint64 {
	if len(buf)%8 != 0 {
		panic("word length")
	}
	xs := make([]uint64, len(buf)/8)
	for i := range xs {
		xs[i] = binary.LittleEndian.Uint64(buf[i*8:])
	}
	return xs
}
func mustInt(s string) int {
	n, e := strconv.Atoi(s)
	if e != nil {
		panic(e)
	}
	return n
}
func must(err error) {
	if err != nil {
		panic(err)
	}
}
func panel(manifest string, stream io.Writer) {
	f, e := os.Open(manifest)
	must(e)
	defer f.Close()
	rows, e := csv.NewReader(f).ReadAll()
	must(e)
	rng := rand.New(rand.NewSource(37163817))
	rows = rows[1:]
	rng.Shuffle(len(rows), func(i, j int) { rows[i], rows[j] = rows[j], rows[i] })
	slices.SortStableFunc(rows, func(a, b []string) int { return mustInt(a[2]) - mustInt(b[2]) })
	out := csv.NewWriter(stream)
	defer out.Flush()
	must(out.Write([]string{"family", "n", "rep", "sha256", "method", "order", "elapsed_ns", "route", "verified"}))
	for _, r := range rows {
		buf, e := os.ReadFile(filepath.Join(filepath.Dir(manifest), r[3]))
		must(e)
		if fmt.Sprintf("%x", sha256.Sum256(buf)) != r[4] || len(buf) != mustInt(r[1])*8 {
			panic(r[3])
		}
		original := readWords(buf)
		want := slices.Clone(original)
		slices.Sort(want)
		for pos, index := range rng.Perm(len(methods)) {
			job := methods[index]
			work := slices.Clone(original)
			begin := time.Now()
			route := job.sort(work)
			ns := time.Since(begin).Nanoseconds()
			if !slices.Equal(work, want) {
				panic(fmt.Sprintf("%s on %s", job.name, r[3]))
			}
			if r[2] != "0" {
				must(out.Write([]string{r[0], r[1], r[2], r[4], job.name, strconv.Itoa(pos), strconv.FormatInt(ns, 10), route, "yes"}))
			}
		}
	}
}

// Verify all five public routes and complete outputs using the portable SRTQA001
// input/reference stream. The reference data originate from a separate LSD oracle.
func corpus(path string) {
	f, e := os.Open(path)
	must(e)
	defer f.Close()
	in := bufio.NewReader(f)
	magic := make([]byte, 8)
	_, e = io.ReadFull(in, magic)
	must(e)
	if string(magic) != "SRTQA001" {
		panic("unknown corpus format")
	}
	names := []string{"trivial", "placed", "range_fallback", "collision_fallback", "repaired", "pairs"}
	cases, keys, large := 0, 0, 0
	for {
		var header [9]byte
		_, e = io.ReadFull(in, header[:])
		if e == io.EOF {
			break
		}
		must(e)
		n := int(binary.LittleEndian.Uint32(header[:]))
		buf := make([]byte, 8*n)
		_, e = io.ReadFull(in, buf)
		must(e)
		original := readWords(buf)
		_, e = io.ReadFull(in, buf)
		must(e)
		want := readWords(buf)
		for i, job := range methods[:5] {
			work := slices.Clone(original)
			got := job.sort(work)
			if got != names[header[4+i]] || !slices.Equal(work, want) {
				panic(fmt.Sprintf("%s failed at %d", job.name, cases))
			}
		}
		cases++
		keys += n
		if n >= 1<<20 {
			large++
		}
	}
	fmt.Println("algorithm,cases,keys,million_cases,full_sequence_and_route")
	for _, m := range methods[:5] {
		fmt.Printf("%s,%d,%d,%d,pass\n", m.name, cases, keys, large)
	}
}
func main() {
	if len(os.Args) != 3 {
		panic("usage: study panel MANIFEST | study corpus BINARY")
	}
	switch os.Args[1] {
	case "panel":
		panel(os.Args[2], os.Stdout)
	case "corpus":
		corpus(os.Args[2])
	default:
		panic("unknown mode")
	}
}
