import Std

/-! Counts occurrences, including duplicate timestamps. Positive widths and integer
phases are used throughout. Bin 0 is the fictitious predecessor of the first aligned bin. -/
namespace PeakPairProfile

def aligned (w x : Nat) : Nat := x/w+1
def bucket (w p x : Nat) : Nat := x/w + (if p ≤ x%w then 1 else 0)
def occ (label : Nat → Nat) (xs : List Nat) (b : Nat) := (xs.map label).count b
def prefixN (w p b : Nat) (xs : List Nat) :=
  xs.countP (fun x => decide (aligned w x=b ∧ x%w<p))
def suffixN (w p b : Nat) (xs : List Nat) :=
  xs.countP (fun x => decide (aligned w x=b ∧ p≤x%w))

theorem aligned_split (w p b : Nat) (xs : List Nat) :
    occ (aligned w) xs b = prefixN w p b xs + suffixN w p b xs := by
  induction xs with
  | nil => simp [occ,prefixN,suffixN]
  | cons x xs ih =>
    by_cases hb : aligned w x=b <;> by_cases hp : p≤x%w <;>
      simp [occ,prefixN,suffixN,
        hb,hp,Nat.lt_of_not_ge,decide_eq_true_eq] at ih ⊢ <;> omega

theorem shifted_split (w p j : Nat) (xs : List Nat) :
    occ (bucket w p) xs j = suffixN w p j xs + prefixN w p (j+1) xs := by
  induction xs with
  | nil => simp [occ,prefixN,suffixN]
  | cons x xs ih =>
    by_cases hp : p≤x%w
    · by_cases hj : x/w+1=j <;>
        simp [occ,bucket,aligned,prefixN,suffixN,hj,hp,
          Nat.not_lt.mpr hp] at ih ⊢ <;> omega
    · have hp' := Nat.lt_of_not_ge hp
      by_cases hj : x/w=j <;>
        simp [occ,bucket,aligned,prefixN,suffixN,hj,hp,hp']
          at ih ⊢ <;> omega

theorem bucket_floor {w p : Nat} (hw : 0<w) (hp : p<w) (x : Nat) :
    (bucket w p x : Int) = ((x:Int)-p)/(w:Int)+1 := by
  have pos : (0:Int)<w := by omega
  have rem := Nat.mod_lt x hw
  have h := Nat.mod_add_div' x w
  have hI : ((x%w:Nat):Int)+((x/w:Nat):Int)*w=x := congrArg Int.ofNat h
  let q : Int := (x/w:Nat)
  have low : (0:Int)≤(x%w:Nat) := by omega
  change ((x%w:Nat):Int)+q*w=x at hI
  have repr : (x:Int)-p = (((x%w:Nat):Int)-p)+q*w := by omega
  rw [repr,Int.add_mul_ediv_right _ _ (by omega)]
  by_cases hh : p≤x%w
  · have val : (((x%w:Nat):Int)-p)/(w:Int)=0 :=
      Int.ediv_eq_zero_of_lt (by omega) (by omega)
    simp only [bucket,ite_eq_left hh,Int.natCast_add,Int.natCast_one,val,Int.zero_add]; rfl
  · have nneg := (Int.le_ediv_iff_mul_le pos).mpr
        (show (-1:Int)*(w:Int) ≤ ((x%w:Nat):Int)-p by simp; omega)
    have nzero := (Int.ediv_lt_iff_lt_mul pos).mpr
      (show ((x%w:Nat):Int)-p < 0*(w:Int) by simp; omega)
    have one : (((x%w:Nat):Int)-p)/(w:Int)= -1 := by omega
    simp only [bucket,ite_eq_right hh,Nat.add_zero,one]
    change q= -1+q+1; omega

def keys (w : Nat) (xs : List Nat) : List Nat :=
  xs.flatMap (fun x => [aligned w x-1, aligned w x])
def supremum (f : Nat → Nat) (is : List Nat) : Nat := (is.map f).foldr max 0

theorem sup_le (f : Nat → Nat) (is : List Nat) (v : Nat) :
    supremum f is ≤ v ↔ ∀ i ∈ is, f i ≤ v := by
  induction is with
  | nil => simp [supremum]
  | cons x xs ih =>
    change max (f x) (supremum f xs) ≤ v ↔ _
    simp [Nat.max_le,ih]

def peak (w p : Nat) (xs : List Nat) := supremum (occ (bucket w p) xs) (keys w xs)

theorem peak_le_iff (w p : Nat) (xs : List Nat) (v : Nat) :
    peak w p xs ≤ v ↔ ∀ j, occ (bucket w p) xs j ≤ v := by
  rw [peak,sup_le]
  constructor
  · intro h j
    by_cases yes : j ∈ keys w xs
    · exact h j yes
    · have absent : j ∉ xs.map (bucket w p) := by
        rintro mem
        obtain ⟨x,hx,rfl⟩ := List.mem_map.mp mem
        apply yes
        apply List.mem_flatMap.mpr
        refine ⟨x,hx,?_⟩
        by_cases hp : p≤x%w <;> simp [aligned,bucket,hp]
      simp [occ,List.count_eq_zero_of_not_mem absent]
  · exact fun h j _ => h j

theorem aligned_le_pair (w p b : Nat) (xs : List Nat) :
    occ (aligned w) xs b ≤ occ (bucket w p) xs b + occ (bucket w p) xs (b-1) := by
  cases b with
  | zero =>
    have h : 0 ∉ xs.map (aligned w) := by simp [aligned]
    simp [occ,List.count_eq_zero_of_not_mem h]
  | succ b =>
    have e := aligned_split w p (b+1) xs
    have l := shifted_split w p b xs
    have r := shifted_split w p (b+1) xs
    simp; omega

def lower (w : Nat) (xs : List Nat) := (peak w 0 xs+1)/2

theorem lower_le_peak (w p : Nat) (xs : List Nat) : lower w xs ≤ peak w p xs := by
  have each := (peak_le_iff w p xs _).mp (Nat.le_refl _)
  have bound : peak w 0 xs ≤ 2 * peak w p xs := by
    apply (peak_le_iff _ _ _ _).mpr
    intro b
    have eb := each b
    have pre := each (b-1)
    have ab := aligned_le_pair w p b xs
    have same : bucket w 0 = aligned w := by funext x; simp [bucket,aligned]
    rw [same]; omega
  unfold lower; omega

theorem shift_le_total (w p j : Nat) (xs : List Nat) :
   occ (bucket w p) xs j ≤ occ (aligned w) xs j + occ (aligned w) xs (j+1) := by
  have e := shifted_split w p j xs
  have l := aligned_split w p j xs
  have r := aligned_split w p (j+1) xs
  omega

def survivors (w floor : Nat) (xs : List Nat) (indices : List Nat) :=
  indices.filter (fun j => floor < occ (aligned w) xs j + occ (aligned w) xs (j+1))

private theorem max_on (w p floor : Nat) (xs : List Nat) (indices : List Nat)
    (low : floor≤peak w p xs)
    (cover : ∀ j, floor < occ (bucket w p) xs j → j ∈ indices) :
    max floor (supremum (occ (bucket w p) xs) (survivors w floor xs indices)) = peak w p xs := by
  apply Nat.le_antisymm
  · apply Nat.max_le.mpr
    exact ⟨low,(sup_le _ _ _).mpr (fun j _ => (peak_le_iff w p xs _).mp (Nat.le_refl _) j)⟩
  · apply (peak_le_iff _ _ _ _).mpr
    intro j
    by_cases hit : floor < occ (bucket w p) xs j
    · have bound := shift_le_total w p j xs
      have keep : j ∈ survivors w floor xs indices :=
        List.mem_filter.mpr ⟨cover j hit,by simpa using (show floor < occ (aligned w) xs j + occ (aligned w) xs (j+1) by omega)⟩
      have term := (sup_le (occ (bucket w p) xs) (survivors w floor xs indices) _).mp (Nat.le_refl _) j keep
      omega
    · omega

theorem pair_prune_exact (w p : Nat) (xs : List Nat) :
    max (lower w xs) (supremum (occ (bucket w p) xs) (survivors w (lower w xs) xs (keys w xs))) = peak w p xs := by
  apply max_on _ _ _ _ _ (lower_le_peak ..)
  intro j h
  have positive : 0 < (xs.map (bucket w p)).count j := by change 0 < occ (bucket w p) xs j; omega
  obtain ⟨x,hx,rfl⟩ := List.mem_map.mp (List.count_pos_iff.mp positive)
  apply List.mem_flatMap.mpr
  refine ⟨x,hx,?_⟩
  by_cases b : p≤x%w <;> simp [aligned,bucket,b]

end PeakPairProfile

namespace PeakPairProfile

private theorem least_block (xs : List Nat) (j i : Nat) (sorted : xs.Pairwise (· ≤ ·))
    (least : ∀ b ∈ xs, j≤b) : xs[i]? = some j ↔ i<xs.count j := by
  induction xs generalizing i with
  | nil => simp
  | cons x xs ih =>
    have pair := List.pairwise_cons.mp sorted
    by_cases eq : x=j
    · subst x; cases i with
      | zero => simp
      | succ k => simpa using ih k pair.2 (fun b hb => least b (by simp [hb]))
    · have jx := least x (by simp)
      have absent : j ∉ x::xs := by
        simp only [List.mem_cons,not_or]
        exact ⟨Ne.symm eq,fun hj => by have := pair.1 j hj; omega⟩
      rw [List.count_eq_zero_of_not_mem absent]
      exact ⟨fun h => False.elim (absent (List.mem_of_getElem? h)),by omega⟩

/-- All occurrences of one value in a sorted list form a contiguous block. -/
theorem contiguous (xs : List Nat) (j : Nat) (hs : xs.Pairwise (· ≤ ·)) :
    ∃ offset, ∀ k, k<xs.count j → xs[offset+k]?=some j := by
  induction xs with
  | nil => exact ⟨0,by simp⟩
  | cons x xs ih =>
    have st := List.pairwise_cons.mp hs
    by_cases eq : x=j
    · subst x
      have h : ∀ b ∈ j::xs, j≤b := by simpa using st.1
      exact ⟨0,fun k hk => by simpa using (least_block _ _ _ hs h).mpr hk⟩
    · obtain ⟨off,ho⟩ := ih st.2
      refine ⟨off+1, fun k hk => ?_⟩
      have count : (x::xs).count j=xs.count j := by simp [eq]
      rw [count] at hk
      simpa [Nat.succ_add] using ho k hk

def marks (n floor : Nat) : List Nat :=
  (List.range (n/(floor+1))).map (fun k => floor+k*(floor+1))

/-- A block containing more than floor events contains a marked event. -/
theorem marked_occurrence (xs : List Nat) (j floor : Nat) (hs : xs.Pairwise (· ≤ ·))
    (heavy : floor < xs.count j) : ∃ i ∈ marks xs.length floor, xs[i]?=some j := by
  obtain ⟨off,run⟩ := contiguous xs j hs
  let k := off/(floor+1)
  let i := floor+k*(floor+1)
  have split : off%(floor+1)+k*(floor+1)=off := Nat.mod_add_div' off _
  have rem := Nat.mod_lt off (show 0<floor+1 by omega)
  have idx : off + (floor-off%(floor+1)) = i := by dsimp [i]; omega
  have hit := run (floor-off%(floor+1)) (by omega)
  rw [idx] at hit
  have limit := (List.getElem?_eq_some_iff.mp hit).1
  have bound : k < xs.length/(floor+1) := by
    apply Nat.lt_of_succ_le
    apply (Nat.le_div_iff_mul_le (by omega)).mpr
    rw [Nat.succ_mul]; dsimp [i] at limit; omega
  exact ⟨i,List.mem_map.mpr ⟨k,List.mem_range.mpr bound,rfl⟩,hit⟩

def markedPairs (w floor : Nat) (xs : List Nat) : List Nat :=
  (marks xs.length floor).flatMap (fun i =>
    let b:=aligned w (xs[i]?.getD 0)
    [b-1,b])

theorem marked_size (w floor : Nat) (xs : List Nat) :
    (markedPairs w floor xs).length = 2*(xs.length/(floor+1)) := by
  have twice (indices : List Nat) : (indices.flatMap (fun i =>
      let b:=aligned w (xs[i]?.getD 0)
      [b-1,b])).length = 2*indices.length := by
    induction indices with
    | nil => rfl
    | cons i is ih => simp only [List.flatMap_cons,List.length_append,List.length_cons,List.length_nil,ih]; omega
  simpa [markedPairs,marks] using twice (marks xs.length floor)

theorem marked_pair_covers {w p : Nat} (hw : 0<w) (hp : p<w)
    (xs : List Nat) (hs : xs.Pairwise (· ≤ ·)) (floor j : Nat)
    (heavy : floor < occ (bucket w p) xs j) : j ∈ markedPairs w floor xs := by
  have mono (a b : Nat) (hab : a≤b) : bucket w p a≤bucket w p b := by
    have e := Int.ediv_le_ediv (c:=(w:Int)) (by omega) (show (a:Int)-p≤(b:Int)-p by omega)
    have f := bucket_floor hw hp a
    have g := bucket_floor hw hp b
    omega
  have sort := List.pairwise_map.mpr (hs.imp (fun {a b} h => mono a b h))
  obtain ⟨i,mi,hi⟩ := marked_occurrence (xs.map (bucket w p)) j floor sort heavy
  rw [List.length_map] at mi
  simp only [List.getElem?_map,Option.map_eq_some_iff] at hi
  obtain ⟨x,hx,rfl⟩ := hi
  apply List.mem_flatMap.mpr
  refine ⟨i,mi,?_⟩
  by_cases b : p≤x%w <;> simp [hx,aligned,bucket,b]

/-- Any phase-independent lower bound can seed the rank marks and the pair-total pruning. -/
def markedPeak (w floor p : Nat) (xs : List Nat) :=
  max floor (supremum (fun j => suffixN w p j xs + prefixN w p (j+1) xs) (survivors w floor xs (markedPairs w floor xs)))

theorem marked_peak_exact {w p : Nat} (hw : 0<w) (hp : p<w)
    (xs : List Nat) (hs : xs.Pairwise (· ≤ ·)) (floor : Nat) (hl : floor ≤ peak w p xs) :
    markedPeak w floor p xs = peak w p xs := by
  have same : (fun j => suffixN w p j xs + prefixN w p (j+1) xs) = occ (bucket w p) xs :=
    funext (fun j => (shifted_split w p j xs).symm)
  rw [markedPeak,same]
  exact max_on _ _ _ _ _ hl (marked_pair_covers hw hp xs hs floor)

def profile (w floor : Nat) (xs : List Nat) :=
  (List.range w).map (fun p => markedPeak w floor p xs)

theorem profile_exact {w : Nat} (hw : 0<w) (xs : List Nat) (hs : xs.Pairwise (· ≤ ·))
    (floor : Nat) (hl : ∀ p < w, floor ≤ peak w p xs) :
    profile w floor xs = (List.range w).map (fun p => peak w p xs) := by
  apply List.map_congr_left
  intro p hp
  exact marked_peak_exact hw (List.mem_range.mp hp) xs hs floor (hl p (List.mem_range.mp hp))

def fits (w c : Nat) (xs : List Nat) (p : Nat) : Bool :=
  let ranks:=xs.map (bucket w p)
  ranks.all (fun b => decide (ranks.count b≤c))

theorem fits_iff (w c : Nat) (xs : List Nat) (p : Nat) :
    fits w c xs p = true ↔ peak w p xs ≤ c := by
  rw [peak_le_iff]
  simp only [fits,List.all_eq_true,decide_eq_true_eq,occ]
  constructor
  · intro h j
    by_cases yes : j ∈ xs.map (bucket w p)
    · exact h j yes
    · simp [List.count_eq_zero_of_not_mem yes]
  · exact fun h j _ => h j

theorem all_capacities {w : Nat} (hw : 0<w) (xs : List Nat) (hs : xs.Pairwise (· ≤ ·))
    (floor : Nat) (hl : ∀ p < w, floor ≤ peak w p xs) (c : Nat) :
    (profile w floor xs).countP (fun m => decide (m≤c)) = (List.range w).countP (fits w c xs) := by
  rw [profile_exact hw xs hs floor hl,List.countP_map]
  apply List.countP_congr
  intro p _
  simpa using (fits_iff w c xs p).symm

end PeakPairProfile

namespace PeakPairProfile

def ceilDiv (n w : Nat) : Nat := (n+w-1)/w

theorem ceilDiv_le_iff {n w k : Nat} (hw : 0<w) : ceilDiv n w ≤ k ↔ n ≤ k*w := by
  change (n+w-1)/w ≤ k ↔ _
  rw [← Nat.lt_succ_iff,Nat.div_lt_iff_lt_mul hw,Nat.succ_mul]
  omega

theorem bucket_mono {w p : Nat} (hw : 0<w) (hp : p<w) {a b : Nat} (hab : a≤b) :
    bucket w p a ≤ bucket w p b := by
  have e := Int.ediv_le_ediv (c:=(w:Int)) (by omega) (show (a:Int)-p≤(b:Int)-p by omega)
  have f := bucket_floor hw hp a
  have g := bucket_floor hw hp b
  omega

theorem occupied_range {w p lo hi : Nat} (hw : 0<w) (hp : p<w) (sorted : lo≤hi) :
    bucket w p hi ≤ bucket w p lo + ceilDiv (hi-lo) w := by
  let k:=ceilDiv (hi-lo) w
  have d : hi-lo ≤ k*w := (ceilDiv_le_iff hw).mp (Nat.le_refl _)
  have bound := bucket_mono hw hp (show hi≤lo+k*w by omega)
  have shift : bucket w p (lo+k*w)=bucket w p lo+k := by
    unfold bucket
    rw [Nat.add_mul_div_right _ _ hw,Nat.add_mul_mod_self_right]; omega
  rw [shift] at bound
  exact bound

private theorem filter_count_split (xs : List Nat) (a : Nat) :
    (xs.filter (fun x => decide (x≠a))).length + xs.count a = xs.length := by
  induction xs with
  | nil => simp
  | cons x xs ih => by_cases e : x=a <;> simp [e] at ih ⊢ <;> omega

private theorem pigeonhole (bins : List Nat) (lo width limit : Nat)
    (range_ : ∀ b ∈ bins, lo≤b ∧ b<lo+width)
    (cap : ∀ b, bins.count b≤limit) : bins.length ≤ width * limit := by
  induction width generalizing lo bins with
  | zero =>
    have nil : bins=[] := by
      cases bins with
      | nil => rfl
      | cons a xs => have := range_ a (by simp); omega
    simp [nil]
  | succ width ih =>
    let remaining := bins.filter (fun b => decide (b≠lo))
    have rb : ∀ b ∈ remaining,lo+1≤b ∧ b<lo+1+width := by
      intro b hb
      obtain ⟨mem,ne⟩ := List.mem_filter.mp hb
      have h := range_ b mem
      have bne : b≠lo := of_decide_eq_true ne
      omega
    have rc : ∀ b, remaining.count b≤limit := fun b =>
      Nat.le_trans (List.Sublist.count_le b List.filter_sublist) (cap b)
    have small := ih remaining (lo+1) rb rc
    have eq : remaining.length+bins.count lo=bins.length := filter_count_split bins lo
    have first := cap lo
    rw [Nat.succ_mul]; omega

/-- A sample may be any sublist, including a contiguous rank range or individual
occurrences selected from a larger window. Width and endpoint distance are in
the original units. Equal endpoints give the exact sample size as a lower bound. -/
theorem local_density {w p lo hi : Nat} (hw : 0<w) (hp : p<w) (ordered : lo≤hi)
    (xs sample : List Nat) (sub : sample.Sublist xs)
    (inside : ∀ x ∈ sample, lo≤x ∧ x≤hi) :
    ceilDiv sample.length (1+ceilDiv (hi-lo) w) ≤ peak w p xs := by
  let first:=bucket w p lo
  let width:=1+ceilDiv (hi-lo) w
  have cap := (peak_le_iff w p xs _).mp (Nat.le_refl _)
  have b := occupied_range hw hp ordered
  have m := pigeonhole (sample.map (bucket w p)) first width (peak w p xs) (by
    intro j hj
    obtain ⟨x,hx,rfl⟩ := List.mem_map.mp hj
    have r := inside x hx
    have left := bucket_mono hw hp r.1
    have right := bucket_mono hw hp r.2
    dsimp [first,width]; omega) (fun j =>
      Nat.le_trans (List.Sublist.count_le j (sub.map (bucket w p))) (cap j))
  rw [List.length_map,Nat.mul_comm] at m
  exact (ceilDiv_le_iff (by omega)).mpr m

/-- The bound can be obtained by reading just the first and last timestamp
of a selected contiguous rank interval in a sorted sequence. -/
theorem rank_range_bound {w p : Nat} (hw : 0<w) (hp : p<w) (xs : List Nat)
    (hs : xs.Pairwise (· ≤ ·)) (i j : Nat) (hij : i≤j) (hj : j<xs.length) :
    ceilDiv (j-i+1) (1+ceilDiv (xs[j]-xs[i]) w) ≤ peak w p xs := by
  let sample := (xs.drop i).take (j-i+1)
  have sub : sample.Sublist xs := (List.take_sublist ..).trans (List.drop_sublist ..)
  have monotone (a b : Nat) (ab : a≤b) (hb : b<xs.length) :
      xs[a] ≤ xs[b] := by
    by_cases same : a=b
    · subst b; exact Nat.le_refl _
    · exact hs.rel_getElem_of_lt (by omega) hb (by omega)
  have size : sample.length=j-i+1 := by simp [sample];omega
  have inside : ∀ x ∈ sample, xs[i]≤x ∧ x≤xs[j] := by
    intro x h
    obtain ⟨k,hk,eq⟩ := List.mem_iff_getElem.mp h
    have bk : i+k≤j := by omega
    have val : xs[i+k] = x := by simpa [sample,List.getElem_take,List.getElem_drop] using eq
    rw [← val]
    exact ⟨monotone _ _ (by omega) (by omega),monotone _ _ bk hj⟩
  simpa [size] using local_density hw hp (monotone _ _ hij hj) xs sample sub inside

/-- The histogram counts all phase thresholds in one output distribution. -/
def histogram (w floor : Nat) (xs : List Nat) (m : Nat) := (profile w floor xs).count m

theorem histogram_exact {w : Nat} (hw : 0<w) (xs : List Nat) (hs : xs.Pairwise (· ≤ ·))
    (floor : Nat) (hl : ∀ p<w, floor≤peak w p xs) (m : Nat) :
    histogram w floor xs m = (List.range w).countP (fun p => decide (peak w p xs=m)) := by
  rw [histogram,profile_exact hw xs hs floor hl]
  induction List.range w with
  | nil => simp
  | cons p ps ih => by_cases hit : peak w p xs=m <;> simp [hit,ih]

#guard profile 5 1 [0,1,5,5] == [2,3,2,2,2]
#guard histogram 5 1 [0,1,5,5] 2 == 4
#guard lower 4 [0,0,0,0,0] == 3
#guard profile 3 0 [] == [0,0,0]
#guard ceilDiv 11 (1+ceilDiv 0 100) == 11

end PeakPairProfile

#print axioms PeakPairProfile.aligned_split
#print axioms PeakPairProfile.shifted_split
#print axioms PeakPairProfile.bucket_floor
#print axioms PeakPairProfile.peak_le_iff
#print axioms PeakPairProfile.lower_le_peak
#print axioms PeakPairProfile.shift_le_total
#print axioms PeakPairProfile.pair_prune_exact
#print axioms PeakPairProfile.contiguous
#print axioms PeakPairProfile.marked_occurrence
#print axioms PeakPairProfile.marked_size
#print axioms PeakPairProfile.marked_pair_covers
#print axioms PeakPairProfile.marked_peak_exact
#print axioms PeakPairProfile.profile_exact
#print axioms PeakPairProfile.all_capacities
#print axioms PeakPairProfile.ceilDiv_le_iff
#print axioms PeakPairProfile.occupied_range
#print axioms PeakPairProfile.local_density
#print axioms PeakPairProfile.rank_range_bound
#print axioms PeakPairProfile.histogram_exact

namespace PeakPairProfile

theorem prefix_mono (w j : Nat) (xs : List Nat) {p q : Nat} (h : p≤q) :
    prefixN w p j xs ≤ prefixN w q j xs := by
  apply List.countP_mono_left; intro x _ yes
  simp only [decide_eq_true_eq] at yes ⊢
  exact ⟨yes.1,by omega⟩

theorem suffix_anti (w j : Nat) (xs : List Nat) {p q : Nat} (h : p≤q) :
    suffixN w q j xs ≤ suffixN w p j xs := by
  apply List.countP_mono_left; intro x _ yes
  simp only [decide_eq_true_eq] at yes ⊢
  exact ⟨yes.1,by omega⟩

/-- The smallest and largest possible loads on a whole phase sector are
bounded using only the prefix and suffix ranks at its endpoints. -/
theorem sector_bounds (w j : Nat) (xs : List Nat) {a p b : Nat} (ap : a≤p) (pb : p≤b) :
    suffixN w b j xs + prefixN w a (j+1) xs ≤ occ (bucket w p) xs j ∧
    occ (bucket w p) xs j ≤ suffixN w a j xs + prefixN w b (j+1) xs := by
  rw [shifted_split]
  have l := suffix_anti w j xs pb
  have r := prefix_mono w (j+1) xs ap
  have ll := suffix_anti w j xs ap
  have rr := prefix_mono w (j+1) xs pb
  omega

/-- An exact deterministic adaptive random-access decision tree. Results may
be any type, such as a sparse peak histogram. -/
inductive Observer (α : Type) where
  | halt : α → Observer α
  | query : Nat → (Nat → Observer α) → Observer α

def Observer.evaluate (xs : Nat → Nat) : Observer α → α
  | .halt value => value
  | .query i next => (next (xs i)).evaluate xs

def Observer.reads (xs : Nat → Nat) : Observer α → List Nat
  | .halt _ => []
  | .query i next => i :: (next (xs i)).reads xs

theorem same_observations (tree : Observer α) (base alt : Nat → Nat)
    (agree : ∀ i ∈ tree.reads base, base i=alt i) : tree.evaluate base=tree.evaluate alt := by
  induction tree with
  | halt => rfl
  | query i next ih =>
    have same : base i=alt i := agree i (by simp [Observer.reads])
    simp only [Observer.evaluate,← same]
    exact ih _ (fun j h => agree j (by simp [Observer.reads,h]))

/-- If each modified input differs only in its own block and changes the
correct answer, the base execution must read at least one coordinate in each
block. The lower bound counts individual coordinates even for adaptive probes. -/
theorem adaptive_block_budget (tree : Observer α) (base : Nat → Nat) (alts : Nat → Nat → Nat)
    (blockOf : Nat → Nat) (m : Nat)
    (localChange : ∀ b<m, ∀ i, blockOf i ≠ b → base i=alts b i)
    (distinguished : ∀ b<m, tree.evaluate base ≠ tree.evaluate (alts b)) :
    m ≤ (tree.reads base).length := by
  have hits : List.range m ⊆ (tree.reads base).map blockOf := by
    intro b mem
    have bm := List.mem_range.mp mem
    apply Classical.byContradiction
    intro missed
    apply distinguished b bm
    apply same_observations
    intro i hi
    exact localChange b bm i (fun eq => missed (List.mem_map.mpr ⟨i,hi,eq⟩))
  simpa using List.Nodup.length_le_of_subset (List.nodup_range (n:=m)) hits

end PeakPairProfile

#print axioms PeakPairProfile.sector_bounds
#print axioms PeakPairProfile.same_observations
#print axioms PeakPairProfile.adaptive_block_budget
