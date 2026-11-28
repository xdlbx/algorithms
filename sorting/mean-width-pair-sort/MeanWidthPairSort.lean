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


-- MeanWidthPair


/-! An origin-relative quotient admits arbitrary positive integer spacing using
at most n buckets. Integer division replaces shift-only address evaluation. -/
namespace MeanWidthPair
open PairBuckets

def width (n lo hi : Nat) := (hi-lo)/n+1

def predict (n lo hi x : Nat) := (x-lo)/width n lo hi

theorem monotone (n lo hi : Nat) : Nondecreasing (predict n lo hi) := by
  intro a b h
  exact Nat.div_le_div_right (Nat.sub_le_sub_right h lo)

abbrev sort := sortWith predict

theorem correct (xs : List Nat) : (sort xs).Pairwise (· ≤ ·) ∧ (sort xs).Perm xs :=
  sortWith_correct _ monotone xs

theorem space (n lo hi : Nat) (hn : 0 < n) : predict n lo hi hi + 1 ≤ n := by
  let w := width n lo hi
  have hw : 0 < w := Nat.zero_lt_succ _
  have gap := (Nat.div_lt_iff_lt_mul hn).mp (Nat.lt_succ_self ((hi-lo)/n))
  change (hi-lo)/w+1 ≤ n
  exact Nat.succ_le_of_lt ((Nat.div_lt_iff_lt_mul hw).mpr (by simpa [w,width,Nat.mul_comm] using gap))

theorem translated_acceptance (base D m : Nat) (u : Nat → Nat)
    (hu : ∀ i ≤ m, u i < D) (xs : List Nat)
    (hp : xs.Perm ((List.range (m+1)).map (key base D u))) :
    (checkedAttempt predict xs).isSome = true := by
  let f := key base D u
  let w := width (m+1) (f 0) (f m)
  let q := predict (m+1) (f 0) (f m)
  obtain ⟨len,lo,hi⟩ := extrema base D m u hu xs hp
  have hw : 0 < w := Nat.zero_lt_succ _
  have span := span_lt base D m u (hu _ (by omega))
  have wle : w ≤ D := Nat.succ_le_of_lt ((Nat.div_lt_iff_lt_mul (by omega : 0 < m+1)).mpr
    (by simpa [f,Nat.mul_comm] using span))
  simp only [checkedAttempt,lo,hi,len,Option.getD_some,attempt_iff]
  change (∀ x ∈ xs, q x < q (f m)+1) ∧ ∀ k, (xs.map q).count k ≤ 2
  constructor
  · intro x hx
    exact Nat.lt_succ_of_le (monotone _ _ _ ((List.max?_eq_some_iff.mp hi).2 x hx))
  · intro k
    rw [(hp.map q).count_eq]
    simp only [List.map_map]
    apply count_le_two (q ∘ f) (m+1) k
    intro i j hij hj
    have gap : f i + D < f j := key_two_gap base D u hij (hu i (by omega))
    have low : f 0 ≤ f i := by
      cases i with
      | zero => exact Nat.le_refl _
      | succ i => exact Nat.le_of_lt (key_lt base D u (by omega) (hu 0 (by omega)))
    have hg : (f i-f 0)+w ≤ f j-f 0 := by omega
    have h := Nat.div_le_div_right (c := w) hg
    rw [Nat.add_div_right _ hw] at h
    change (f i-f 0)/w ≠ (f j-f 0)/w
    omega

example : checkedAttempt predict [15,24,8,10] = some [8,10,15,24] := by decide

end MeanWidthPair

#print axioms MeanWidthPair.correct
#print axioms MeanWidthPair.space
#print axioms MeanWidthPair.translated_acceptance

namespace MeanWidthPair
open PairBuckets

/-- For distinct occupied integer strata, any fitted width up to and including
`D+1` prevents three observations from sharing a bucket. The stratum indices
increase in witness order; the input may be any permutation of those values. -/
theorem accepts_sparse_strata_of_width (base D n : Nat) (slot u : Nat → Nat)
    (increasing : ∀ i j, i < j → j < n → slot i < slot j)
    (offset : ∀ i < n, u (slot i) < D) (xs : List Nat)
    (perm : xs.Perm ((List.range n).map (fun i => key base D u (slot i))))
    (fit : width xs.length (xs.min?.getD 0) (xs.max?.getD 0) ≤ D+1) :
    (checkedAttempt predict xs).isSome = true := by
  let f i := key base D u (slot i)
  let lo := xs.min?.getD 0
  let hi := xs.max?.getD 0
  let w := width xs.length lo hi
  let q := predict xs.length lo hi
  have positive : 0 < w := Nat.zero_lt_succ _
  apply (checkedAttempt_iff predict monotone xs).mpr
  intro k
  change (xs.map q).count k ≤ 2
  rw [(perm.map q).count_eq, List.map_map]
  apply count_le_two (q ∘ f) n k
  intro i j hij hj
  have h₁ := increasing i (i+1) (by omega) (by omega)
  have h₂ := increasing (i+1) j (by omega) hj
  have gap : f i + D < f j := key_two_gap base D u (by omega) (offset i (by omega))
  have member : f i ∈ xs :=
    perm.mem_iff.mpr (List.mem_map.mpr ⟨i, List.mem_range.mpr (by omega), rfl⟩)
  have low : lo ≤ f i := by
    cases he : xs.min? with
    | none => have := List.min?_eq_none_iff.mp he; subst xs; simp at member
    | some x => simpa [lo,he] using (List.min?_eq_some_iff.mp he).2 _ member
  have limit : w ≤ D+1 := fit
  have bound : (f i-lo)+w ≤ f j-lo := by omega
  have div_bound := Nat.div_le_div_right (c := w) bound
  rw [Nat.add_div_right _ positive] at div_bound
  change (f i-lo)/w ≠ (f j-lo)/w
  omega

/-- Fit the mean width to the observed input itself. Of the first `n+g`
strata of width `D`, precisely `n` are occupied. A budget of `g*D ≤ n`
guarantees the actual fitted width is at most `D+1` and placement succeeds. -/
theorem missing_strata_acceptance (base D n g : Nat) (hn : 0 < n) (slot u : Nat → Nat)
    (increasing : ∀ i j, i < j → j < n → slot i < slot j)
    (inside : ∀ i < n, slot i < n+g) (offset : ∀ i < n, u (slot i) < D)
    (budget : g*D ≤ n) (xs : List Nat)
    (perm : xs.Perm ((List.range n).map (fun i => key base D u (slot i)))) :
    width xs.length (xs.min?.getD 0) (xs.max?.getD 0) ≤ D+1 ∧
      (checkedAttempt predict xs).isSome = true := by
  have len : xs.length = n := by simpa using perm.length_eq
  have nonempty : xs ≠ [] := by intro e; simp [e] at len; omega
  obtain ⟨low, hl⟩ : ∃ low, xs.min? = some low := by
    cases h : xs.min? with
    | none => exact False.elim (nonempty (List.min?_eq_none_iff.mp h))
    | some x => exact ⟨x, rfl⟩
  obtain ⟨high, hh⟩ : ∃ high, xs.max? = some high := by
    cases h : xs.max? with
    | none => exact False.elim (nonempty (List.max?_eq_none_iff.mp h))
    | some x => exact ⟨x, rfl⟩
  have bounds (x : Nat) (hx : x ∈ xs) : base ≤ x ∧ x < base+(n+g)*D := by
    obtain ⟨i, hmem, rfl⟩ := List.mem_map.mp (perm.mem_iff.mp hx)
    have hi := List.mem_range.mp hmem
    have hslot := Nat.mul_le_mul_right D (inside i hi)
    change (slot i+1)*D ≤ (n+g)*D at hslot
    rw [Nat.succ_mul] at hslot
    have hoff := offset i hi
    unfold key
    omega
  have start := (bounds low (List.min?_eq_some_iff.mp hl).1).1
  have finish := (bounds high (List.max?_eq_some_iff.mp hh).1).2
  have ordered := (List.min?_eq_some_iff.mp hl).2 high (List.max?_eq_some_iff.mp hh).1
  have span : high-low < (n+g)*D := by omega
  have limit : (n+g)*D ≤ (D+1)*n := by
    rw [Nat.add_mul, Nat.succ_mul, Nat.mul_comm D n]
    omega
  have quotient := (Nat.div_lt_iff_lt_mul hn).mpr (Nat.lt_of_lt_of_le span limit)
  have fit : width xs.length (xs.min?.getD 0) (xs.max?.getD 0) ≤ D+1 := by
    simp only [len, hl, hh, Option.getD_some, width]
    omega
  exact ⟨fit, accepts_sparse_strata_of_width base D n slot u increasing offset xs perm fit⟩

/-- Width-one strata are the keys themselves. With n=4 and g=5, the budget is
exceeded by one, and the three smallest keys land in bucket zero. -/
theorem missing_strata_budget_boundary :
    [0,1,2,8].Nodup ∧ width 4 0 8 = 3 ∧ checkedAttempt predict [0,1,2,8] = none := by
  decide

example : [0,1,2,100].Nodup ∧ width 4 0 100 = 26 ∧
    checkedAttempt predict [0,1,2,100] = none := by decide

/-- For every n ≥ 4, choosing D=1 and g=n+1 already permits failure. The n
distinct keys occupy strata 0 through n−2 and stratum 2n. In every input
permutation the fit is three and the first three stratum values share a bin. -/
theorem missing_strata_sharp (n : Nat) (hn : 4 ≤ n) (xs : List Nat)
    (perm : xs.Perm (List.range (n-1) ++ [2*n])) :
    xs.length = n ∧ xs.Nodup ∧ (∀ x ∈ xs, x < n+(n+1)) ∧
      width xs.length (xs.min?.getD 0) (xs.max?.getD 0) = 3 ∧
      checkedAttempt predict xs = none := by
  have len : xs.length = n := by
    have := perm.length_eq
    simp at this
    omega
  have distinct : xs.Nodup := by
    apply perm.nodup_iff.mpr
    refine List.nodup_append.mpr ⟨List.nodup_range, by simp, ?_⟩
    intro a ha b hb
    simp at hb
    have := List.mem_range.mp ha
    omega
  have bound (x : Nat) (hx : x ∈ xs) : x ≤ 2*n := by
    have h := perm.mem_iff.mp hx
    simp at h
    omega
  have low : xs.min? = some 0 := List.min?_eq_some_iff.mpr
    ⟨perm.mem_iff.mpr (by simp; omega), fun _ _ => Nat.zero_le _⟩
  have high : xs.max? = some (2*n) := List.max?_eq_some_iff.mpr
    ⟨perm.mem_iff.mpr (by simp), bound⟩
  have width3 : width n 0 (2*n) = 3 := by
    simp [width, Nat.mul_div_cancel 2 (by omega : 0 < n)]
  refine ⟨len, distinct, fun x hx => by have := bound x hx; omega,
    by simpa [len,low,high] using width3, ?_⟩
  apply Option.not_isSome_iff_eq_none.mp
  intro success
  have cap := ((checkedAttempt_iff predict monotone xs).mp success) 0
  have predictor : predict n 0 (2*n) = (fun x => x/3) := by
    funext x
    simp [predict,width3]
  simp only [len,low,high,Option.getD_some,predictor] at cap
  rw [(perm.map (fun x => x/3)).count_eq] at cap
  have splitRange : List.range (n-1) = List.range 3 ++ (List.range (n-4)).map (3+·) := by
    rw [← List.range_add]
    congr 1
    omega
  rw [splitRange] at cap
  simp only [List.map_append,List.count_append] at cap
  have first : ((List.range 3).map (fun x => x/3)).count 0 = 3 := by decide
  omega

end MeanWidthPair

#print axioms MeanWidthPair.accepts_sparse_strata_of_width
#print axioms MeanWidthPair.missing_strata_acceptance
#print axioms MeanWidthPair.missing_strata_budget_boundary
#print axioms MeanWidthPair.missing_strata_sharp

namespace MeanWidthPair.Reciprocal

/-- A fixed-width word calculation. B denotes the first integer outside the word. -/
def corrected (B w x : Nat) : Nat :=
  let p := x * ((B - 1) / w) / B
  if w ≤ x - p*w then p+1 else p

theorem corrected_eq_div (B w x : Nat) (hb : 0 < B) (hw : 0 < w)
    (hx : x < B) : corrected B w x = x / w := by
  let m := (B-1) / w
  let p := x*m/B
  have hm : m*w ≤ B := by
    have h := Nat.div_mul_le_self (B-1) w
    dsimp [m]
    omega
  have hm' : B ≤ m*w+w := by
    have h := Nat.lt_div_mul_add (a:=B-1) hw
    dsimp [m]
    omega
  have hp : p*B ≤ x*m := Nat.div_mul_le_self (x*m) B
  have hp' : x*m < p*B+B := Nat.lt_div_mul_add hb
  have lo : p*w ≤ x := by
    apply Nat.le_of_mul_le_mul_right _ hb
    calc
      p*w*B = p*B*w := by ac_rfl
      _ ≤ x*m*w := Nat.mul_le_mul_right _ hp
      _ = x*(m*w) := Nat.mul_assoc _ _ _
      _ ≤ x*B := Nat.mul_le_mul_left _ hm
  have hi : x < (p+2)*w := by
    apply Nat.lt_of_mul_lt_mul_right (a:=B)
    calc
      x*B ≤ x*(m*w+w) := Nat.mul_le_mul_left _ hm'
      _ = x*m*w + x*w := by simp [Nat.mul_add,Nat.mul_assoc]
      _ < (p*B+B)*w + B*w :=
        Nat.add_lt_add (Nat.mul_lt_mul_of_pos_right hp' hw)
          (Nat.mul_lt_mul_of_pos_right hx hw)
      _ = (p+2)*w*B := by
        simp only [Nat.add_mul, Nat.two_mul]
        ac_rfl
  change (if w ≤ x-p*w then p+1 else p) = x/w
  split <;> rename_i choice
  · symm
    apply Nat.div_eq_of_lt_le
    · simp only [Nat.add_mul,Nat.one_mul]
      omega
    · exact hi
  · symm
    apply Nat.div_eq_of_lt_le lo
    simp only [Nat.add_mul,Nat.one_mul]
    omega

/-- An upper reciprocal can skip correction over a certified input range. -/
theorem upper_eq_div (B w x R M e : Nat) (_hb : 0 < B) (hw : 0 < w)
    (hx : x ≤ R) (hm : M*w = B+e) (hc : R*e < B) :
    x*M/B = x/w := by
  let q := x/w
  have hq : q*w ≤ x := Nat.div_mul_le_self x w
  have hq' : x < (q+1)*w := by
    simpa [Nat.add_mul] using (Nat.lt_div_mul_add (a:=x) hw)
  apply Nat.div_eq_of_lt_le (k:=q)
  · apply Nat.le_of_mul_le_mul_right _ hw
    calc
      q*B*w = q*w*B := by ac_rfl
      _ ≤ x*B := Nat.mul_le_mul_right _ hq
      _ ≤ x*(B+e) := Nat.mul_le_mul_left _ (by omega)
      _ = x*M*w := by rw [←hm,Nat.mul_assoc]
  · apply Nat.lt_of_mul_lt_mul_right (a:=w)
    calc
      x*M*w = x*(B+e) := by rw [Nat.mul_assoc,hm]
      _ = x*B+x*e := Nat.mul_add _ _ _
      _ < x*B+B := Nat.add_lt_add_left (Nat.lt_of_le_of_lt (Nat.mul_le_mul_right _ hx) hc) _
      _ = (x+1)*B := by simp [Nat.add_mul]
      _ ≤ ((q+1)*w)*B := Nat.mul_le_mul_right _ (by omega)
      _ = (q+1)*B*w := by ac_rfl

theorem upper_setup (B w : Nat) (hb : 0 < B) (hw : 0 < w) :
    let M := (B-1)/w+1
    B ≤ M*w ∧ M*w-B < w := by
  dsimp only
  have hi := Nat.lt_div_mul_add (a:=B-1) hw
  have lo := Nat.div_mul_le_self (B-1) w
  simp only [Nat.add_mul,Nat.one_mul]
  omega

/-- Use the ordinary high half of x*M whenever the single range check passes. -/
theorem certified_eq_div (B w x R : Nat) (hb : 0 < B) (hw : 0 < w) (hx : x ≤ R)
    (certificate : R*(((B-1)/w+1)*w-B) < B) :
    x*((B-1)/w+1)/B = x/w := by
  have setup := (upper_setup B w hb hw).1
  apply upper_eq_div B w x R ((B-1)/w+1) (((B-1)/w+1)*w-B) hb hw hx _ certificate
  omega

end MeanWidthPair.Reciprocal

#print axioms MeanWidthPair.Reciprocal.corrected_eq_div
#print axioms MeanWidthPair.Reciprocal.certified_eq_div
namespace MeanWidthPair.Reciprocal

/-- The native certificate stores the reciprocal error in a single unsigned word
and tests the high word of its product with the inclusive maximum offset. -/
theorem certified_machine_words (B w x R : Nat) (hb : 1 < B) (hw : 1 < w)
    (hwB : w < B) (hx : x ≤ R) (hR : R < B) :
    let M := (B-1)/w+1
    let e := (M*w)%B
    M < B ∧ e = M*w-B ∧ (R*e/B=0 → x*M/B=x/w) ∧ x*M < B*B := by
  let M := (B-1)/w+1
  have wpos : 0 < w := by omega
  have basepos : 0 < B := by omega
  have mword : M < B := by
    have h := Nat.div_lt_self (n:=B-1) (by omega) hw
    dsimp [M]
    omega
  obtain ⟨bound,small⟩ := upper_setup B w basepos wpos
  change B ≤ M*w at bound
  change M*w-B < w at small
  have emod : M*w % B = M*w-B := by
    calc
      M*w % B = ((M*w-B)+B) % B := by rw [Nat.sub_add_cancel bound]
      _ = (M*w-B) % B := Nat.add_mod_right _ _
      _ = M*w-B := Nat.mod_eq_of_lt (by omega)
  refine ⟨mword,emod,?_,?_⟩
  · intro cert
    rw [emod] at cert
    apply certified_eq_div B w x R basepos wpos hx
    rcases Nat.div_eq_zero_iff.mp cert with h | h
    · omega
    · exact h
  · calc
      x*M ≤ B*M := Nat.mul_le_mul_right _ (by omega)
      _ < B*B := Nat.mul_lt_mul_of_pos_left mword basepos

end MeanWidthPair.Reciprocal

#print axioms MeanWidthPair.Reciprocal.certified_machine_words
