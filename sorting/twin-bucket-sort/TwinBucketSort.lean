import Std

/-! Standalone verification. Checked with Lean 4.36.0. -/


-- PairCore


/-! A fixed-capacity bucket scatter. Every cell independently holds zero, one or
two ordered natural keys. The input list remains available to the fallback. -/
namespace PairBuckets

def Nondecreasing (q : Nat → Nat) : Prop := ∀ {a b}, a ≤ b → q a ≤ q b

def bin (lo shift x : Nat) : Nat := (x >>> shift) - (lo >>> shift)

theorem bin_mono (lo s : Nat) : Nondecreasing (bin lo s) := by
  intro x y h
  apply Nat.sub_le_sub_right
  simp only [Nat.shiftRight_eq_div_pow]
  exact Nat.div_le_div_right h

inductive Cell where
  | empty
  | one (x : Nat)
  | two (x y : Nat)
  deriving Repr, DecidableEq

def Cell.keys : Cell → List Nat
  | .empty => []
  | .one x => [x]
  | .two x y => [x,y]

def Cell.insert (c : Cell) (x : Nat) : Option Cell :=
  match c with
  | .empty => some (.one x)
  | .one y => if x ≤ y then some (.two x y) else some (.two y x)
  | .two _ _ => none

def scan (cs : List Cell) : List Nat := cs.flatMap Cell.keys

def place (q : Nat → Nat) : List Nat → Array Cell → Option (Array Cell)
  | [], t => some t
  | x :: xs, t => do
    let c ← t[q x]?
    let d ← c.insert x
    place q xs (t.setIfInBounds (q x) d)

def attempt (q : Nat → Nat) (buckets : Nat) (xs : List Nat) : Option (List Nat) :=
  (place q xs (Array.replicate buckets .empty)).map (fun t => scan t.toList)

private def GoodCell (q : Nat → Nat) (i : Nat) (c : Cell) : Prop :=
  c.keys.Pairwise (· ≤ ·) ∧ ∀ z ∈ c.keys, q z = i

private def Good (q : Nat → Nat) : Nat → List Cell → Prop
  | _, [] => True
  | k, c :: cs => GoodCell q k c ∧ Good q (k+1) cs

private theorem good_empty (q : Nat → Nat) (k n : Nat) :
    Good q k (List.replicate n Cell.empty) := by
  induction n generalizing k with
  | zero => trivial
  | succ n ih => simpa [List.replicate_succ, Good, GoodCell, Cell.keys] using ih (k+1)

private theorem scan_lower (q : Nat → Nat) (k : Nat) (cs : List Cell)
    (good : Good q k cs) {x : Nat} (mem : x ∈ scan cs) : k ≤ q x := by
  induction cs generalizing k with
  | nil => simp [scan] at mem
  | cons c cs ih =>
    rcases List.mem_append.mp (show x ∈ c.keys ++ scan cs from mem) with hx | hx
    · exact Nat.le_of_eq (good.1.2 x hx).symm
    · have := ih (k+1) good.2 hx
      omega

private theorem scan_sorted (q : Nat → Nat) (mono : Nondecreasing q)
    (k : Nat) (cs : List Cell) (good : Good q k cs) :
    (scan cs).Pairwise (· ≤ ·) := by
  induction cs generalizing k with
  | nil => simp [scan]
  | cons c cs ih =>
    apply List.pairwise_append.mpr
    refine ⟨good.1.1, ih (k+1) good.2, ?_⟩
    intro a ha b hb
    have hqa := good.1.2 a ha
    have hqb := scan_lower q (k+1) cs good.2 hb
    by_cases hab : a ≤ b
    · exact hab
    · have := mono (show b ≤ a by omega)
      omega

private theorem insert_facts (q : Nat → Nat) (x : Nat) (c d : Cell)
    (hc : GoodCell q (q x) c) (step : c.insert x = some d) :
    GoodCell q (q x) d ∧ d.keys.Perm (x :: c.keys) := by
  cases c with
  | empty => simp [Cell.insert] at step; subst d; simp [GoodCell, Cell.keys]
  | two y z => simp [Cell.insert] at step
  | one y =>
    have hy : q y = q x := hc.2 y (by simp [Cell.keys])
    by_cases hxy : x ≤ y
    · simp [Cell.insert,hxy] at step; subst d; simp [GoodCell, Cell.keys,hxy,hy]
    · simp [Cell.insert,hxy] at step; subst d
      exact ⟨by simp [GoodCell,Cell.keys,Nat.le_of_lt (Nat.lt_of_not_ge hxy),hy],
        .swap _ _ _⟩

private theorem good_get (q : Nat → Nat) (k i : Nat) (cs : List Cell) (c : Cell)
    (hg : Good q k cs) (get : cs[i]? = some c) : GoodCell q (k+i) c := by
  induction cs generalizing k i with
  | nil => simp at get
  | cons d ds ih =>
    cases i with
    | zero =>
      have hd : d = c := by simpa using get
      subst c
      simpa using hg.1
    | succ i =>
      have := ih (k+1) i hg.2 (show ds[i]? = some c from get)
      simpa [Nat.add_assoc, Nat.add_comm, Nat.add_left_comm] using this

private theorem write_facts (q : Nat → Nat) (k i x : Nat) (cs : List Cell) (c d : Cell)
    (good : Good q k cs) (get : cs[i]? = some c) (hd : GoodCell q (k+i) d)
    (hp : d.keys.Perm (x :: c.keys)) :
    Good q k (cs.set i d) ∧ (scan (cs.set i d)).Perm (x :: scan cs) := by
  induction cs generalizing k i with
  | nil => simp at get
  | cons a as ih =>
    cases i with
    | zero =>
      have eq : a = c := by simpa using get
      subst a
      exact ⟨⟨by simpa using hd, good.2⟩, hp.append_right (scan as)⟩
    | succ i =>
      have hd' : GoodCell q ((k+1)+i) d := by
        simpa [Nat.add_assoc, Nat.add_comm, Nat.add_left_comm] using hd
      obtain ⟨hg, perm⟩ := ih (k+1) i good.2 (show as[i]? = some c from get) hd'
      exact ⟨⟨good.1, hg⟩, (perm.append_left a.keys).trans List.perm_middle⟩

private theorem place_facts (q : Nat → Nat) (xs : List Nat) (t u : Array Cell)
    (good : Good q 0 t.toList) (done_ : place q xs t = some u) :
    Good q 0 u.toList ∧ (scan u.toList).Perm (xs ++ scan t.toList) := by
  induction xs generalizing t with
  | nil =>
    have he : t = u := Option.some.inj done_
    subst u
    exact ⟨good, .refl _⟩
  | cons x xs ih =>
    cases h : t[q x]? with
    | none => simp [place,h] at done_
    | some c =>
      cases hstep : c.insert x with
      | none => simp [place,h,hstep] at done_
      | some d =>
        have dl : t.toList[q x]? = some c := by simpa using h
        have cg : GoodCell q (q x) c := by simpa using good_get q 0 (q x) _ _ good dl
        obtain ⟨gd, pd⟩ := insert_facts q x c d cg hstep
        obtain ⟨gw, pw⟩ := write_facts q 0 (q x) x _ c d good dl (by simpa using gd) pd
        have rest : place q xs (t.setIfInBounds (q x) d) = some u := by
          simpa [place, h, hstep] using done_
        obtain ⟨gu, pu⟩ := ih _ (by simpa using gw) rest
        refine ⟨gu, pu.trans ?_⟩
        have written : (scan (t.setIfInBounds (q x) d).toList).Perm (x :: scan t.toList) := by
          simpa using pw
        exact (written.append_left xs).trans List.perm_middle

theorem attempt_correct (q : Nat → Nat) (mono : Nondecreasing q)
    (buckets : Nat) (xs ys : List Nat) (done_ : attempt q buckets xs = some ys) :
    ys.Pairwise (· ≤ ·) ∧ ys.Perm xs := by
  unfold attempt at done_
  cases h : place q xs (Array.replicate buckets .empty) with
  | none => simp [h] at done_
  | some t =>
    simp [h] at done_
    subst ys
    have init : Good q 0 (Array.replicate buckets Cell.empty).toList := by
      simpa using good_empty q 0 buckets
    obtain ⟨good, hp⟩ := place_facts q xs _ _ init h
    have hempty : ∀ n, scan (List.replicate n Cell.empty) = [] := by
      intro n
      induction n with
      | zero => rfl
      | succ n ih => simp [List.replicate_succ, scan, Cell.keys]
    exact ⟨scan_sorted q mono 0 _ good, by simpa [hempty] using hp⟩


private def load (t : Array Cell) (i : Nat) : Nat := (t[i]?.getD .empty).keys.length

private theorem load_le (t : Array Cell) (i : Nat) : load t i ≤ 2 := by
  unfold load
  cases (t[i]?.getD .empty) <;> simp [Cell.keys]

private theorem insert_size (c d : Cell) (x : Nat) (h : c.insert x = some d) :
    d.keys.length = c.keys.length+1 := by
  cases c with
  | empty => simp [Cell.insert] at h; subst d; rfl
  | two _ _ => simp [Cell.insert] at h
  | one a => simp only [Cell.insert] at h; split at h <;> cases h <;> rfl

private theorem capacity_step (q : Nat → Nat) (x : Nat) (xs : List Nat) (t : Array Cell)
    (c d : Cell) (hget : t[q x]? = some c) (ins : c.insert x = some d) (i : Nat) :
    load (t.setIfInBounds (q x) d) i + (xs.map q).count i =
    load t i + ((x::xs).map q).count i := by
  by_cases he : q x = i
  · subst i
    obtain ⟨hi,he⟩ := Array.getElem?_eq_some_iff.mp hget
    simp [load, hi, he, insert_size c d x ins, Nat.add_assoc, Nat.add_comm]
  · simp [load, he]

private theorem place_iff (q : Nat → Nat) (xs : List Nat) (t : Array Cell) :
    (place q xs t).isSome = true ↔
      (∀ x ∈ xs, q x < t.size) ∧ ∀ i, load t i + (xs.map q).count i ≤ 2 := by
  induction xs generalizing t with
  | nil => simp [place,load_le]
  | cons x xs ih =>
    cases hg : t[q x]? with
    | none =>
      have out := Array.getElem?_eq_none_iff.mp hg
      simp [place,show ¬q x < t.size by omega]
    | some c =>
      obtain ⟨bound,_⟩ := Array.getElem?_eq_some_iff.mp hg
      cases hs : c.insert x with
      | none =>
        have full : c.keys.length = 2 := by
          cases c with
          | empty => simp [Cell.insert] at hs
          | one y => simp [Cell.insert] at hs; split at hs <;> contradiction
          | two _ _ => rfl
        have step : place q (x::xs) t = none := by simp [place,hg,hs]
        rw [step]; simp only [Option.isSome_none, Bool.false_eq_true, false_iff]
        rintro ⟨_, cap⟩
        have bad := cap (q x)
        simp [load,hg,full] at bad
        omega
      | some d =>
        have step : place q (x::xs) t = place q xs (t.setIfInBounds (q x) d) := by simp [place,hg,hs]
        simp only [step, ih, Array.size_setIfInBounds,
          List.mem_cons, forall_eq_or_imp, bound, true_and, capacity_step q x xs t c d hg hs]

/-- Every multiplicity, including that of repeated equal keys, is tested. -/
theorem attempt_iff (q : Nat → Nat) (buckets : Nat) (xs : List Nat) :
    (attempt q buckets xs).isSome = true ↔
      (∀ x ∈ xs, q x < buckets) ∧ ∀ i, (xs.map q).count i ≤ 2 := by
  simp only [attempt,Option.isSome_map,place_iff,Array.size_replicate]
  have hload (i : Nat) : load (Array.replicate buckets .empty) i = 0 := by
    simp only [load, Array.getElem?_replicate]; split <;> rfl
  simp [hload]

abbrev Predictor := Nat → Nat → Nat → Nat → Nat
abbrev ShiftRule := Nat → Nat → Nat → Nat

def checkedAttempt (predict : Predictor) (xs : List Nat) : Option (List Nat) :=
  let lo := xs.min?.getD 0
  let hi := xs.max?.getD 0
  let q := predict xs.length lo hi
  attempt q (q hi + 1) xs

/-- For an extrema-fitted monotone predictor, every key is automatically in
bounds. Capacity alone decides acceptance, including duplicate occurrences. -/
theorem checkedAttempt_iff (predict : Predictor) (mono : ∀ n lo hi, Nondecreasing (predict n lo hi))
    (xs : List Nat) :
    (checkedAttempt predict xs).isSome = true ↔
      ∀ i, (xs.map (predict xs.length (xs.min?.getD 0) (xs.max?.getD 0))).count i ≤ 2 := by
  rw [checkedAttempt,attempt_iff]
  refine and_iff_right ?_
  intro x hx
  cases h : xs.max? with
  | none => have := List.max?_eq_none_iff.mp h; subst xs; simp at hx
  | some hi =>
    exact Nat.lt_succ_of_le (mono _ _ _ ((List.max?_eq_some_iff.mp h).2 x hx))

def sortWith (predict : Predictor) (xs : List Nat) : List Nat :=
  if xs.length < 2 then xs else
    match checkedAttempt predict xs with
    | some ys => ys
    | none => xs.mergeSort

theorem sortWith_correct (predict : Predictor) (mono : ∀ n lo hi, Nondecreasing (predict n lo hi))
    (xs : List Nat) :
    (sortWith predict xs).Pairwise (· ≤ ·) ∧ (sortWith predict xs).Perm xs := by
  unfold sortWith
  split <;> rename_i test
  · cases xs with
    | nil => simp
    | cons a as => cases as <;> simp_all <;> omega
  · cases h : checkedAttempt predict xs with
    | some ys => exact attempt_correct _ (mono _ _ _) _ _ _ h
    | none =>
      refine ⟨?_,List.mergeSort_perm _ _⟩
      have aux := List.pairwise_mergeSort (le := fun a b : Nat => decide (a ≤ b))
        (by intro a b c; simp; omega) (by intro a b; simp; omega) xs
      simpa using aux

def atShift (rule : ShiftRule) : Predictor := fun n lo hi => bin lo (rule n lo hi)

abbrev fittedAttempt (rule : ShiftRule) := checkedAttempt (atShift rule)

abbrev sort (rule : ShiftRule) := sortWith (atShift rule)

theorem sort_correct (rule : ShiftRule) (xs : List Nat) :
    (sort rule xs).Pairwise (· ≤ ·) ∧ (sort rule xs).Perm xs :=
  sortWith_correct _ (fun _ _ _ => bin_mono _ _) xs

end PairBuckets

#print axioms PairBuckets.sort_correct
#print axioms PairBuckets.attempt_iff
#print axioms PairBuckets.checkedAttempt_iff


-- PairGeometry


/-! Deterministic cardinality and spacing lemmas for both width rules. -/
namespace PairBuckets

def key (base spacing : Nat) (offset : Nat → Nat) (i : Nat) : Nat :=
  base + i * spacing + offset i

theorem bucketSpace {lo hi s C : Nat} (h : hi-lo ≤ C*2^s) :
    bin lo s hi + 1 ≤ C+1 := by
  have hle : hi ≤ lo + C*2^s := by omega
  have hh := Nat.div_le_div_right (c := 2^s) hle
  rw [Nat.add_mul_div_right _ _ (Nat.two_pow_pos s)] at hh
  simp only [bin, Nat.shiftRight_eq_div_pow]
  omega

theorem key_lt (base D : Nat) (u : Nat → Nat) {i j : Nat}
    (hij : i < j) (hu : u i < D) : key base D u i < key base D u j := by
  have h := Nat.mul_le_mul_right D hij
  change (i+1)*D ≤ j*D at h
  simp only [Nat.succ_mul] at h
  unfold key; omega

theorem key_two_gap (base D : Nat) (u : Nat → Nat) {i j : Nat}
    (hij : i+2 ≤ j) (hu : u i < D) : key base D u i + D < key base D u j := by
  have h := Nat.mul_le_mul_right D hij
  simp only [Nat.add_mul,Nat.two_mul] at h
  unfold key; omega

/-- Ordered positions two or more cells apart cannot share a bin of width ≤ D. -/
private theorem bins_apart (base D s : Nat) (u : Nat → Nat) {i j : Nat}
    (hij : i+2 ≤ j) (hu : u i < D) (h₀ : u 0 < D) (hw : 2^s ≤ D) :
    bin (key base D u 0) s (key base D u i) ≠ bin (key base D u 0) s (key base D u j) := by
  let f := key base D u
  have hg : f i + D < f j := key_two_gap base D u hij hu
  have gap : f i + 2^s ≤ f j := by omega
  have low : f 0 ≤ f i := by
    cases i with
    | zero => exact Nat.le_refl _
    | succ i => exact Nat.le_of_lt (key_lt base D u (by omega) h₀)
  have hl := Nat.div_le_div_right (c := 2^s) low
  have h := Nat.div_le_div_right (c := 2^s) gap
  rw [Nat.add_div_right _ (Nat.two_pow_pos s)] at h
  change bin (f 0) s (f i) ≠ bin (f 0) s (f j)
  simp only [bin,Nat.shiftRight_eq_div_pow]; omega

theorem count_le_two (f : Nat → Nat) (n k : Nat)
    (apart : ∀ i j, i+2 ≤ j → j < n → f i ≠ f j) :
    ((List.range n).map f).count k ≤ 2 := by
  rw [List.count, List.countP_map, List.countP_eq_length_filter]
  let ids := (List.range n).filter ((· == k) ∘ f)
  have mem (a : Nat) (ha : a ∈ ids) : a < n ∧ f a = k := by
    simpa [ids,Function.comp_def] using ha
  have asc : ids.Pairwise (· < ·) :=
    (List.pairwise_lt_range (n := n)).sublist (List.filter_sublist ..)
  change ids.length ≤ 2
  cases h : ids with
  | nil => simp
  | cons a tail =>
    cases tail with
    | nil => simp
    | cons b tail =>
      cases tail with
      | nil => simp
      | cons c rest =>
        have ma := mem a (by simp [h])
        have mc := mem c (by simp [h])
        rw [h] at asc
        have ab := (List.pairwise_cons.mp asc).1 b (by simp)
        have bc := (List.pairwise_cons.mp (List.pairwise_cons.mp asc).2).1 c (by simp)
        exact False.elim ((apart a c (by omega) mc.1) (ma.2.trans mc.2.symm))

/-- No configuration constants are supplied to the reference sorter. Its actual
extrema equal the keys of the endpoint cells in every input permutation. -/
theorem extrema (base D m : Nat) (u : Nat → Nat) (hu : ∀ i ≤ m, u i < D)
    (xs : List Nat) (hp : xs.Perm ((List.range (m+1)).map (key base D u))) :
    xs.length = m+1 ∧ xs.min? = some (key base D u 0) ∧ xs.max? = some (key base D u m) := by
  let f := key base D u
  have index (i : Nat) (hi : i ≤ m) : f i ∈ xs :=
    hp.mem_iff.mpr (List.mem_map.mpr ⟨i,List.mem_range.mpr (by omega),rfl⟩)
  have bounds (x : Nat) (hx : x ∈ xs) : f 0 ≤ x ∧ x ≤ f m := by
    obtain ⟨i,hi,e⟩ := List.mem_map.mp (hp.mem_iff.mp hx)
    have lim := List.mem_range.mp hi
    subst x
    constructor
    · by_cases hz : i = 0
      · subst i; exact Nat.le_refl _
      · exact Nat.le_of_lt (key_lt base D u (by omega) (hu 0 (by omega)))
    · by_cases he : i = m
      · subst i; exact Nat.le_refl _
      · exact Nat.le_of_lt (key_lt base D u (by omega) (hu i (by omega)))
  exact ⟨by simpa using hp.length_eq,
    List.min?_eq_some_iff.mpr ⟨index 0 (by omega), fun x hx => (bounds x hx).1⟩,
    List.max?_eq_some_iff.mpr ⟨index m (by omega), fun x hx => (bounds x hx).2⟩⟩

theorem accepts_of_width_le_spacing (rule : ShiftRule) (base D m : Nat) (u : Nat → Nat)
    (hu : ∀ i ≤ m, u i < D) (xs : List Nat)
    (hp : xs.Perm ((List.range (m+1)).map (key base D u)))
    (width : 2^(rule (m+1) (key base D u 0) (key base D u m)) ≤ D) :
    (fittedAttempt rule xs).isSome = true := by
  let f := key base D u
  let s := rule (m+1) (f 0) (f m)
  let q := bin (f 0) s
  obtain ⟨len,lo,hi⟩ := extrema base D m u hu xs hp
  simp only [fittedAttempt,checkedAttempt,atShift,lo,hi,len,Option.getD_some,attempt_iff]
  change (∀ x ∈ xs, q x < q (f m)+1) ∧ ∀ k, (xs.map q).count k ≤ 2
  constructor
  · intro x hx
    exact Nat.lt_succ_of_le (bin_mono (f 0) s ((List.max?_eq_some_iff.mp hi).2 x hx))
  · intro k
    rw [(hp.map q).count_eq]
    simp only [List.map_map]
    exact count_le_two (q ∘ f) (m+1) k (fun i j h₁ h₂ =>
      bins_apart base D s u h₁ (hu i (by omega)) (hu 0 (by omega)) width)

theorem span_lt (base D m : Nat) (u : Nat → Nat) (hm : u m < D) :
    key base D u m - key base D u 0 < (m+1)*D := by
  simp only [key,Nat.zero_mul,Nat.add_zero,Nat.succ_mul]; omega

end PairBuckets


-- DyadicPair


namespace DyadicPair
open PairBuckets

def bitWidth (x : Nat) : Nat := if x = 0 then 0 else x.log2+1

def upperShift (n lo hi : Nat) := bitWidth ((hi-lo)/n)

abbrev sort := PairBuckets.sort upperShift

theorem correct (xs : List Nat) : (sort xs).Pairwise (· ≤ ·) ∧ (sort xs).Perm xs :=
  sort_correct upperShift xs

theorem space (n lo hi : Nat) (hn : 0 < n) :
    bin lo (upperShift n lo hi) hi + 1 ≤ n+1 := by
  have h (k : Nat) : k < 2^(bitWidth k) := by
    by_cases z : k = 0
    · simp [z,bitWidth]
    · simpa [bitWidth,z] using (Nat.lt_log2_self (n := k))
  apply bucketSpace
  have hh := (Nat.div_lt_iff_lt_mul hn).mp (h ((hi-lo)/n))
  exact Nat.le_of_lt (by simpa [upperShift, Nat.mul_comm] using hh)

theorem endpoint_recovery (m c s r₀ r₁ : Nat)
    (h₀ : r₀ < 2^s) (h₁ : r₁ < 2^s) :
    upperShift (m+4) (c * 2^s + r₀) ((c+(m+3)) * 2^s + r₁) = s := by
  unfold upperShift
  cases s with
  | zero =>
    simp only [Nat.pow_zero, Nat.mul_one] at *
    have h : c + (m+3) + r₁ - (c + r₀) < m+4 := by omega
    simp [Nat.div_eq_of_lt h, bitWidth]
  | succ k =>
    let w := 2^k
    have hw : 0 < w := Nat.two_pow_pos _
    change r₀ < w*2 at h₀
    change r₁ < w*2 at h₁
    change bitWidth (((c + (m+3)) * (w*2) + r₁ - (c * (w*2) + r₀)) / (m+4)) = k+1
    let d := (c + (m+3)) * (w*2) + r₁ - (c * (w*2) + r₀)
    have hn : 0 < m+4 := by omega
    have hlo : w * (m+4) ≤ d := by
      dsimp [d]
      simp only [Nat.add_mul, Nat.mul_add, ← Nat.mul_assoc]
      rw [Nat.mul_comm w m, Nat.mul_comm 3 w]
      omega
    have hhi : d < (w*2) * (m+4) := by
      dsimp [d]
      simp only [Nat.add_mul, Nat.mul_add, ← Nat.mul_assoc]
      rw [Nat.mul_comm (w*2) m, ← Nat.mul_assoc m w 2, Nat.mul_comm 3 w]
      omega
    have qlo : w ≤ d / (m+4) := (Nat.le_div_iff_mul_le hn).2 hlo
    have qhi : d / (m+4) < w*2 := (Nat.div_lt_iff_lt_mul hn).2 hhi
    have qpos : d / (m+4) ≠ 0 := by omega
    have hlog : (d / (m+4)).log2 = k :=
      (Nat.log2_eq_iff qpos).2 ⟨qlo, qhi⟩
    change bitWidth (d / (m+4)) = k+1
    simp [bitWidth, qpos, hlog]

/-- An arbitrary base includes every whole-cell or fractional translation.
The shift is inferred from xs's actual length and extrema in fittedAttempt. -/
theorem translated_acceptance (base m s : Nat) (u : Nat → Nat)
    (hu : ∀ i ≤ m+3, u i < 2^s) (xs : List Nat)
    (hp : xs.Perm ((List.range (m+4)).map (key base (2^s) u))) :
    (fittedAttempt upperShift xs).isSome = true := by
  apply accepts_of_width_le_spacing upperShift base (2^s) (m+3) u hu xs hp
  have e := endpoint_recovery m 0 s (u 0) (u (m+3)) (hu 0 (by omega)) (hu _ (by omega))
  simp only [Nat.zero_add,Nat.zero_mul] at e
  have eq : key base (2^s) u (m+3) - key base (2^s) u 0 =
      (m+3)*2^s + u (m+3) - u 0 := by simp [key]; omega
  change 2^(bitWidth ((key base (2^s) u (m+3)-key base (2^s) u 0)/(m+4))) ≤ 2^s
  rw [eq]
  exact Nat.le_of_eq (congrArg (2^·) e)

example : fittedAttempt upperShift [15,24,8,10] = none := by decide

end DyadicPair

#print axioms DyadicPair.correct
#print axioms DyadicPair.space
#print axioms DyadicPair.translated_acceptance
