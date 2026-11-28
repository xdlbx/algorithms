package main
import (
 "encoding/binary"
 "fmt"
 "math/rand"
 "os"
 "slices"
 "strconv"
 "time"
 exact "github.com/xdlbx/algorithms/sorting/exact-slot-sort/go"
 one "github.com/xdlbx/algorithms/sorting/one-spill-sort/go"
 twin "github.com/xdlbx/algorithms/sorting/twin-bucket-sort/go"
 anyspace "github.com/xdlbx/algorithms/sorting/any-spacing-pair-sort/go"
 mean "github.com/xdlbx/algorithms/sorting/mean-width-pair-sort/go"
)
func load(path string,n int) []uint64{
 b,err:=os.ReadFile(path);if err!=nil || len(b)!=8*n{panic("fixture")}
 a:=make([]uint64,n);for i:=range a{a[i]=binary.LittleEndian.Uint64(b[8*i:])};return a
}
func main(){
 v:=os.Args[1:];n,_:=strconv.Atoi(v[3]);reps,_:=strconv.Atoi(v[4])
 src:=load(v[0],n);oracle:=load(v[1],n)
 methods:=[]struct{name string; sort func([]uint64)string}{
  {"exact-slot-sort",exact.Sort},{"one-spill-sort",one.Sort},{"twin-bucket-sort",twin.Sort},{"any-spacing-pair-sort",anyspace.Sort},{"mean-width-pair-sort",mean.Sort},
  {"slices-sort",func(a []uint64) string {slices.Sort(a);return "builtin"}},
  {"bounded-counting",func(a []uint64)string{bins:=make([]uint32,len(a));for _,v:=range a{bins[v]++};p:=0;for i,n:=range bins{for j:=uint32(0);j<n;j++{a[p]=uint64(i);p++}};return "known-range"}},
 }
 rng:=rand.New(rand.NewSource(20261128))
 for rep:=0;rep<=reps;rep++{
  rng.Shuffle(len(methods),func(i,j int){methods[i],methods[j]=methods[j],methods[i]})
  for i,m:=range methods{a:=slices.Clone(src);t:=time.Now();route:=m.sort(a);ns:=time.Since(t).Nanoseconds();if !slices.Equal(a,oracle){panic(m.name)};fmt.Printf("go,%s,%d,%d,%d,%s,%s,%d,yes\n",v[2],n,rep,i,m.name,route,ns)}
 }
}
