import Std

/-! Standalone verification. Checked with Lean 4.36.0. -/


-- GridSort


/-! A checked direct-address integer sort with a comparison-sort fallback.
The occupied table is an actual Lean Array. Lists specify the input traversal
and the ascending table scan. The support code uses only the Lean distribution.
-/
namespace GridSort

abbrev Table := Array (Option Nat)

/-- Scan in ascending slot order, omitting empty slots. -/
def contents (slots : List (Option Nat)) : List Nat := slots.filterMap id

/-- An out-of-range subscript returns outer none; a vacant cell is some none. -/
def placeAll (q : Nat → Nat) : List Nat → Table → Option Table
  | [], table => some table
  | x :: xs, table =>
    if table[q x]? = some none then
      placeAll q xs (table.setIfInBounds (q x) (some x))
    else none

def attempt (q : Nat → Nat) (xs : List Nat) : Option (List Nat) :=
  (placeAll q xs (Array.replicate xs.length none)).map (fun t => contents t.toList)

/-- Monotonicity is a property of the predictor, not an assumption on the input. -/
def Nondecreasing (q : Nat → Nat) : Prop := ∀ {a b}, a ≤ b → q a ≤ q b

private def Aligned (q : Nat → Nat) : Nat → List (Option Nat) → Prop
  | _, [] => True
  | k, none :: slots => Aligned q (k+1) slots
  | k, some x :: slots => q x = k ∧ Aligned q (k+1) slots

private theorem aligned_empty (q : Nat → Nat) (k n : Nat) :
    Aligned q k (List.replicate n none) := by
  induction n generalizing k with
  | zero => trivial
  | succ n ih => simpa [List.replicate_succ, Aligned] using ih (k+1)

private theorem aligned_lower (q : Nat → Nat) (k : Nat) (slots : List (Option Nat))
    (h : Aligned q k slots) {x : Nat} (hx : x ∈ contents slots) : k ≤ q x := by
  induction slots generalizing k with
  | nil => simp [contents] at hx
  | cons a as ih =>
    cases a with
    | none =>
      have := ih (k+1) h (by simpa [contents] using hx)
      omega
    | some y =>
      obtain ⟨hy, ha⟩ := h
      simp [contents] at hx
      rcases hx with rfl | hx
      · exact Nat.le_of_eq hy.symm
      · have := ih (k+1) ha (by simpa [contents] using hx)
        omega

private theorem aligned_strict (q : Nat → Nat) (mono : Nondecreasing q)
    (k : Nat) (slots : List (Option Nat)) (h : Aligned q k slots) :
    (contents slots).Pairwise (· < ·) := by
  induction slots generalizing k with
  | nil => simp [contents]
  | cons a as ih =>
    cases a with
    | none => simpa [contents] using ih (k+1) h
    | some y =>
      obtain ⟨hy, ha⟩ := h
      apply List.pairwise_cons.mpr
      refine ⟨?_, ih (k+1) ha⟩
      intro z hz
      have hlo := aligned_lower q (k+1) as ha hz
      apply Nat.lt_of_not_ge
      intro hzy
      have := mono hzy
      omega

private theorem write_aligned (q : Nat → Nat) (x k i : Nat) (slots : List (Option Nat))
    (ha : Aligned q k slots) (hr : q x = k+i) (free : slots[i]? = some none) :
    Aligned q k (slots.set i (some x)) := by
  induction slots generalizing k i with
  | nil => simp at free
  | cons a as ih =>
    cases i with
    | zero =>
      cases a <;> simp_all [Aligned]
    | succ i =>
      have ft : as[i]? = some none := free
      have rk : q x = (k+1)+i := by omega
      cases a with
      | none => exact ih (k+1) i ha rk ft
      | some y => exact ⟨ha.1, ih (k+1) i ha.2 rk ft⟩

private theorem write_perm (x i : Nat) (slots : List (Option Nat))
    (free : slots[i]? = some none) :
    (contents (slots.set i (some x))).Perm (x :: contents slots) := by
  induction slots generalizing i with
  | nil => simp at free
  | cons a as ih =>
    cases i with
    | zero => cases a <;> simp_all [contents]
    | succ i =>
      have tail := ih i (show as[i]? = some none from free)
      cases a with
      | none => exact tail
      | some y => exact (tail.cons y).trans (.swap x y _)

private theorem placeAll_invariant (q : Nat → Nat) (xs : List Nat) (t u : Table)
    (aligned : Aligned q 0 t.toList) (done_ : placeAll q xs t = some u) :
    Aligned q 0 u.toList ∧ (contents u.toList).Perm (xs ++ contents t.toList) := by
  induction xs generalizing t with
  | nil =>
    have : t = u := Option.some.inj done_
    subst u
    exact ⟨aligned, .refl _⟩
  | cons x xs ih =>
    simp only [placeAll] at done_
    split at done_ <;> rename_i free
    · have fl : t.toList[q x]? = some none := by simpa using free
      have ha := write_aligned q x 0 (q x) t.toList aligned (by simp) fl
      obtain ⟨hu, perm⟩ := ih _ (by simpa using ha) done_
      refine ⟨hu, perm.trans ?_⟩
      have wp := write_perm x (q x) t.toList fl
      exact ((by simpa using wp : (contents (t.setIfInBounds (q x) (some x)).toList).Perm
        (x :: contents t.toList)).append_left xs).trans List.perm_middle
    · contradiction

/-- Success produces a strictly increasing permutation, even on arbitrary input order. -/
theorem attempt_correct (q : Nat → Nat) (mono : Nondecreasing q) (xs ys : List Nat)
    (done_ : attempt q xs = some ys) : ys.Pairwise (· < ·) ∧ ys.Perm xs := by
  unfold attempt at done_
  cases h : placeAll q xs (Array.replicate xs.length none) with
  | none => simp [h] at done_
  | some u =>
    simp [h] at done_
    subst ys
    have init : Aligned q 0 (Array.replicate xs.length (none : Option Nat)).toList := by
      simpa using aligned_empty q 0 xs.length
    obtain ⟨ha, hp⟩ := placeAll_invariant q xs _ u init h
    exact ⟨aligned_strict q mono 0 _ ha, by simpa [contents] using hp⟩

private theorem placeAll_size (q : Nat → Nat) (xs : List Nat) (t u : Table)
    (done_ : placeAll q xs t = some u) : u.size = t.size := by
  induction xs generalizing t with
  | nil => have := Option.some.inj done_; simp_all
  | cons x xs ih =>
    simp only [placeAll] at done_
    split at done_
    · simpa using ih _ done_
    · contradiction

/-- With exactly n cells for n inputs, success authorizes an unconditional copy
of every cell. No key may have been dropped, no cell may be uninitialized. -/
theorem successful_table_full (q : Nat → Nat) (xs : List Nat) (t : Table)
    (done_ : placeAll q xs (Array.replicate xs.length none) = some t) :
    t.size = xs.length ∧ ∀ cell ∈ t.toList, cell.isSome := by
  have hn : t.size = xs.length := by simpa using placeAll_size q xs _ _ done_
  have ha : Aligned q 0 (Array.replicate xs.length (none : Option Nat)).toList := by
    simpa using aligned_empty q 0 xs.length
  have hp := (placeAll_invariant q xs _ t ha done_).2
  have hc : (t.toList.filterMap id).length = t.toList.length := by
    simpa [contents, hn] using hp.length_eq
  exact ⟨hn, List.filterMap_length_eq_length.mp hc⟩

/-- After one write, a slot is free precisely if it is a different previously free slot. -/
private theorem free_after_write (t : Table) (i j x : Nat) :
    (t.setIfInBounds i (some x))[j]? = some none ↔ i ≠ j ∧ t[j]? = some none := by
  by_cases he : i = j
  · subst j
    simp only [Array.getElem?_setIfInBounds_self, ne_eq, not_true_eq_false,
      false_and, iff_false]
    split <;> simp
  · simp [he]

private theorem placeAll_accepts_iff (q : Nat → Nat) (xs : List Nat) (t : Table) :
    (placeAll q xs t).isSome = true ↔
      (xs.map q).Nodup ∧ ∀ x ∈ xs, t[q x]? = some none := by
  induction xs generalizing t with
  | nil => simp [placeAll]
  | cons x xs ih =>
    by_cases hx : t[q x]? = some none
    · simp only [placeAll, hx, ite_true, ih, free_after_write, List.map_cons,
        List.nodup_cons, List.mem_map, List.mem_cons, forall_eq_or_imp, true_and]
      constructor
      · rintro ⟨nd, free⟩
        refine ⟨⟨?_, nd⟩, fun y hy => (free y hy).2⟩
        rintro ⟨y, hy, he⟩
        exact (free y hy).1 he.symm
      · rintro ⟨⟨hd, nd⟩, free⟩
        refine ⟨nd, fun y hy => ⟨fun e => hd ⟨y, hy, e.symm⟩, free y hy⟩⟩
    · simp [placeAll, hx]

/-- Full characterization of acceptance; no order or randomness assumption appears. -/
theorem attempt_accepts_iff (q : Nat → Nat) (xs : List Nat) :
    (attempt q xs).isSome = true ↔
      (xs.map q).Nodup ∧ ∀ x ∈ xs, q x < xs.length := by
  simp only [attempt, Option.isSome_map, placeAll_accepts_iff, Array.getElem?_replicate]
  have inBounds (i : Nat) :
      (if i < xs.length then some (none : Option Nat) else none) = some none ↔ i < xs.length := by
    split <;> simp_all
  simp only [inBounds]

private theorem dense_ranks (q : Nat → Nat) (k : Nat) (slots : List (Option Nat))
    (aligned : Aligned q k slots) (full : ∀ cell ∈ slots, cell.isSome) :
    (contents slots).map q = List.range' k slots.length := by
  induction slots generalizing k with
  | nil => simp [contents]
  | cons head tail ih =>
    cases head with
    | none => have := full none (by simp); contradiction
    | some x =>
      have htail := ih (k+1) aligned.2 (fun c hc => full c (by simp [hc]))
      simp [contents] at htail
      simp [contents, List.range'_succ, aligned.1, htail]

/-- Equivalent rank-based acceptance statement: exactly a permutation of 0,...,n-1. -/
theorem attempt_iff_rank_perm (q : Nat → Nat) (xs : List Nat) :
    (attempt q xs).isSome = true ↔ (xs.map q).Perm (List.range xs.length) := by
  constructor
  · intro accepts
    cases h : placeAll q xs (Array.replicate xs.length none) with
    | none => simp [attempt, h] at accepts
    | some t =>
      have init : Aligned q 0 (Array.replicate xs.length (none : Option Nat)).toList := by
        simpa using aligned_empty q 0 xs.length
      obtain ⟨ha, hp⟩ := placeAll_invariant q xs _ t init h
      obtain ⟨hsize, hfull⟩ := successful_table_full q xs t h
      have hperm : (contents t.toList).Perm xs := by simpa [contents] using hp
      have hr : (contents t.toList).map q = List.range xs.length := by
        simpa [List.range_eq_range', hsize] using dense_ranks q 0 t.toList ha hfull
      exact hr ▸ hperm.symm.map q
  · intro hp
    apply (attempt_accepts_iff q xs).2
    refine ⟨hp.symm.nodup List.nodup_range, ?_⟩
    intro x hx
    exact List.mem_range.mp (hp.subset (List.mem_map.mpr ⟨x, hx, rfl⟩))

/-- The C++ quotient-difference predictor with word keys interpreted as naturals. -/
def bin (minimum shift x : Nat) : Nat := (x >>> shift) - (minimum >>> shift)

theorem bin_nondecreasing (minimum shift : Nat) : Nondecreasing (bin minimum shift) := by
  intro x y h
  apply Nat.sub_le_sub_right
  simp only [Nat.shiftRight_eq_div_pow]
  exact Nat.div_le_div_right h

/-- With true extrema and a passing range guard, the native scatter can omit
the per-key bounds test and use word subtraction without wrapping. -/
theorem guarded_bin_safe {lo hi x shift n : Nat} (hn : 0 < n)
    (hlo : lo ≤ x) (hhi : x ≤ hi) (guard : bin lo shift hi = n-1) :
    lo >>> shift ≤ x >>> shift ∧ bin lo shift x < n := by
  refine ⟨?_, ?_⟩
  · simp only [Nat.shiftRight_eq_div_pow]
    exact Nat.div_le_div_right hlo
  · have := bin_nondecreasing lo shift hhi
    omega

def IsSorting (fallback : List Nat → List Nat) : Prop :=
  ∀ xs, (fallback xs).Pairwise (· ≤ ·) ∧ (fallback xs).Perm xs

def hybrid (guard : Bool) (q : Nat → Nat) (fallback : List Nat → List Nat) (xs : List Nat) :
    List Nat :=
  if guard then
    match attempt q xs with
    | some ys => ys
    | none => fallback xs
  else fallback xs

/-- An arbitrary preliminary rejection guard is sound with any correct fallback. -/
theorem hybrid_correct (guard : Bool) (q : Nat → Nat) (mono : Nondecreasing q)
    (fallback : List Nat → List Nat) (hf : IsSorting fallback) :
    IsSorting (hybrid guard q fallback) := by
  intro xs
  cases guard with
  | false => exact hf xs
  | true =>
    cases h : attempt q xs with
    | none => simpa [hybrid, h] using hf xs
    | some ys =>
      obtain ⟨hs, hp⟩ := attempt_correct q mono xs ys h
      simpa [hybrid, h] using And.intro (hs.imp (fun h => Nat.le_of_lt h)) hp

def mergeFallback (xs : List Nat) : List Nat := xs.mergeSort

theorem merge_correct : IsSorting mergeFallback := by
  intro xs
  refine ⟨?_, List.mergeSort_perm xs _⟩
  have h := List.pairwise_mergeSort (le := fun a b : Nat => decide (a ≤ b))
    (by intro a b c; simp; omega) (by intro a b; simp; omega) xs
  simpa [mergeFallback] using h

theorem guarded_bin_sort_correct (minimum shift : Nat) (guard : Bool) :
    IsSorting (hybrid guard (bin minimum shift) mergeFallback) :=
  hybrid_correct guard _ (bin_nondecreasing minimum shift) _ merge_correct

/-- Natural-number version of std::bit_width on an unsigned word. -/
def bitWidth (x : Nat) : Nat := if x = 0 then 0 else x.log2 + 1

def fittedShift (n minimum maximum : Nat) : Nat := bitWidth ((maximum-minimum)/n)

/-- For unsigned 64-bit keys and at least two keys, C++'s shift count is valid. -/
theorem fittedShift_lt_64 (lo hi : UInt64) (n : Nat) (hn : 2 ≤ n) :
    fittedShift n lo.toNat hi.toNat < 64 := by
  let d := hi.toNat - lo.toNat
  have hd : d < 2 ^ 64 := Nat.lt_of_le_of_lt (Nat.sub_le _ _) hi.toNat_lt
  have hq : d / n < 2 ^ 63 := by
    have := Nat.div_le_div_left (a := d) hn (by decide : 0 < 2)
    omega
  show bitWidth (d / n) < 64
  unfold bitWidth
  split
  · decide
  · rename_i hnz
    have := (Nat.log2_lt hnz).2 hq
    omega

/-- The native unsigned subtraction and division in the extrema fit agree with Nat. -/
theorem word_fit_agrees (lo hi n : UInt64) (ordered : lo ≤ hi) :
    bitWidth (((hi-lo)/n).toNat) = fittedShift n.toNat lo.toNat hi.toNat := by
  simp [fittedShift, UInt64.toNat_sub_of_le _ _ ordered]

/-- The two machine shifts and the subtraction implement the mathematical bin. -/
theorem word_bin_agrees (lo x : UInt64) (s : Nat) (ordered : lo ≤ x) (hs : s < 64) :
    ((x >>> UInt64.ofNat s) - (lo >>> UInt64.ofNat s)).toNat = bin lo.toNat s x.toNat := by
  have hw : s < UInt64.size := by change s < 18446744073709551616; omega
  have hshift (v : UInt64) : (v >>> UInt64.ofNat s).toNat = v.toNat >>> s := by
    rw [UInt64.toNat_shiftRight, UInt64.toNat_ofNat_of_lt' hw, Nat.mod_eq_of_lt hs]
  have hsub : lo >>> UInt64.ofNat s ≤ x >>> UInt64.ofNat s := by
    rw [UInt64.le_iff_toNat_le, hshift, hshift]
    simp only [Nat.shiftRight_eq_div_pow]
    exact Nat.div_le_div_right (UInt64.le_iff_toNat_le.mp ordered)
  rw [UInt64.toNat_sub_of_le _ _ hsub, hshift, hshift]
  rfl

/-- Executable adaptive sorting algorithm. The extrema and size are computed
from the actual input. The native implementation fuses the two extrema scans. -/
def sort : List Nat → List Nat
  | [] => []
  | [x] => [x]
  | x :: y :: rest =>
    let xs := x :: y :: rest
    let lo := (y :: rest).foldl min x
    let hi := (y :: rest).foldl max x
    let shift := fittedShift xs.length lo hi
    let q := bin lo shift
    hybrid (decide (q hi = xs.length-1)) q mergeFallback xs

/-- End-to-end correctness for every input, including duplicates and tiny arrays. -/
theorem sort_correct : IsSorting sort := by
  intro xs
  match xs with
  | [] => simp [sort]
  | [x] => simp [sort]
  | x :: y :: rest => exact guarded_bin_sort_correct _ _ _ (x :: y :: rest)

end GridSort

#print axioms GridSort.sort_correct
#print axioms GridSort.attempt_iff_rank_perm
#print axioms GridSort.attempt_accepts_iff
#print axioms GridSort.successful_table_full
#print axioms GridSort.guarded_bin_safe

#print axioms GridSort.fittedShift_lt_64
#print axioms GridSort.word_fit_agrees
#print axioms GridSort.word_bin_agrees


-- ScaleRecovery


/-! Exact recovery of the power-of-two grid width from two endpoint keys.
A key in cell i is (c+i)*2^s + r, where 0 ≤ r < 2^s.
The count is written m+4 to express the required lower bound. -/
namespace ScaleRecovery

open GridSort

theorem endpoint_recovery (m c s r₀ r₁ : Nat)
    (h₀ : r₀ < 2^s) (h₁ : r₁ < 2^s) :
    fittedShift (m+4) (c * 2^s + r₀) ((c+(m+3)) * 2^s + r₁) = s := by
  unfold fittedShift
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

theorem cell_rank (s c i r : Nat) (hr : r < 2^s) :
    ((c+i)*2^s + r) / 2^s - c = i := by
  rw [Nat.mul_comm (c+i) (2^s), Nat.mul_add_div (Nat.two_pow_pos s), Nat.div_eq_of_lt hr]
  omega


/-- Every permutation of one key per aligned cell passes the range guard and
    the actual scatter when supplied the first and last cell values as extrema. -/
theorem stratified_placement (m c s : Nat) (r : Nat → Nat) (hr : ∀ i, r i < 2^s)
    (xs : List Nat)
    (hp : xs.Perm ((List.range (m+4)).map (fun i => (c+i)*2^s + r i))) :
    let lo := c*2^s + r 0
    let hi := (c+(m+3))*2^s + r (m+3)
    let q := bin lo (fittedShift xs.length lo hi)
    q hi = xs.length - 1 ∧ (attempt q xs).isSome = true := by
  dsimp only
  have len : xs.length = m+4 := by simpa using hp.length_eq
  rw [len, endpoint_recovery m c s _ _ (hr 0) (hr (m+3))]
  have hcell (i : Nat) :
      bin (c*2^s + r 0) s ((c+i)*2^s + r i) = i := by
    unfold bin
    simp only [Nat.shiftRight_eq_div_pow]
    rw [Nat.mul_comm c (2^s), Nat.mul_add_div (Nat.two_pow_pos s), Nat.div_eq_of_lt (hr 0)]
    simpa using cell_rank s c i (r i) (hr i)
  constructor
  · rw [hcell]
    omega
  · rw [attempt_iff_rank_perm, len]
    have ranks := hp.map (bin (c*2^s + r 0) s)
    simpa [List.map_map, Function.comp_def, hcell] using ranks

end ScaleRecovery

#print axioms ScaleRecovery.endpoint_recovery
#print axioms ScaleRecovery.cell_rank

#print axioms ScaleRecovery.stratified_placement


-- Alignment


/-! Exact translation sensitivity for a single key from each consecutive aligned cell.
All indices 0,...,m are present. The phase t and residuals u i are in [0,W).
-/
namespace Alignment

def address (d : Nat → Nat) (i : Nat) : Nat := i + d i - d 0

/-- Binary carries retain all n consecutive distinct addresses if and only if they
are constant. The forward implication allows arbitrary 0/1 sequences. -/
theorem perm_iff_constant_carry (d : Nat → Nat) (m : Nat) (binary : ∀ i ≤ m, d i ≤ 1) :
    (((List.range (m+1)).map (address d)).Perm (List.range (m+1))) ↔
      ∀ i ≤ m, d i = d 0 := by
  constructor
  · intro hp
    have nd := hp.symm.nodup List.nodup_range
    have adjacent (i : Nat) (hi : i < m) : d i ≤ d (i+1) := by
      apply Nat.le_of_not_gt
      intro hdrop
      have bi := binary i (by omega)
      have bj := binary (i+1) (by omega)
      have equal : address d i = address d (i+1) := by dsimp [address]; omega
      have h₁ : i < ((List.range (m+1)).map (address d)).length := by simp; omega
      have h₂ : i+1 < ((List.range (m+1)).map (address d)).length := by simp; omega
      have : i = i+1 := nd.getElem_inj.mp (by simpa using equal :
        ((List.range (m+1)).map (address d))[i]'h₁ =
        ((List.range (m+1)).map (address d))[i+1]'h₂)
      omega
    have chain (i k : Nat) (hk : i+k ≤ m) : d i ≤ d (i+k) := by
      induction k with
      | zero => simp
      | succ k ih => exact Nat.le_trans (ih (by omega)) (adjacent (i+k) (by omega))
    have last : address d m ∈ List.range (m+1) :=
      hp.subset (List.mem_map.mpr ⟨m, List.mem_range.mpr (by omega), rfl⟩)
    have upper := List.mem_range.mp last
    unfold address at upper
    intro i hi
    have lower : d 0 ≤ d i := by simpa using chain 0 i (by omega)
    have higher : d i ≤ d m := by simpa [Nat.add_sub_of_le hi] using chain i (m-i) (by omega)
    omega
  · intro constant
    have fixed (i : Nat) (hi : i ∈ List.range (m+1)) : address d i = id i := by
      rw [address, constant i (by have := List.mem_range.mp hi; omega), Nat.add_sub_cancel]
      rfl
    have same := List.map_congr_left fixed
    simp [same]

/-- The maximum-address guard tests the equality of the first and last carries. -/
theorem range_guard_iff (d : Nat → Nat) (m : Nat) :
    address d m = m ↔ d m = d 0 := by
  cases m with
  | zero => simp [address]
  | succ m => unfold address; omega

/-- The later member of every colliding pair immediately follows a 1→0 descent;
there are no nonadjacent collisions, hence no triple occupancies. -/
theorem collision_pair_iff (d : Nat → Nat) {i j : Nat} (hij : i < j)
    (h₀ : d 0 ≤ 1) (hi : d i ≤ 1) :
    address d i = address d j ↔ i+1 = j ∧ d i = 1 ∧ d j = 0 := by
  have left : d 0 ≤ i + d i := by
    cases i with
    | zero => simp
    | succ i => omega
  have right : d 0 ≤ j + d j := by omega
  unfold address
  omega

/-- Index i marks a repeated cell when key i+1 shares a bin with *any* earlier
key. This executable list of repeated cells is exactly the list of 1→0 descents. -/
theorem repeated_positions_eq_descents (d : Nat → Nat) (m : Nat)
    (binary : ∀ i ≤ m, d i ≤ 1) :
    (List.range m).filter (fun i => (List.range (i+1)).any
      (fun k => address d k == address d (i+1))) =
    (List.range m).filter (fun i => decide (d i = 1 ∧ d (i+1) = 0)) := by
  apply List.filter_congr
  intro i hi
  apply Bool.eq_iff_iff.mpr
  simp only [List.any_eq_true, List.mem_range, beq_iff_eq, decide_eq_true_eq]
  have bounded := List.mem_range.mp hi
  constructor
  · rintro ⟨k, hk, e⟩
    obtain ⟨adj, left, right⟩ :=
      (collision_pair_iff d hk (binary 0 (by omega)) (binary k (by omega))).mp e
    have : k = i := by omega
    exact ⟨this ▸ left, right⟩
  · rintro ⟨left, right⟩
    exact ⟨i, by omega, (collision_pair_iff d (by omega) (binary 0 (by omega))
      (binary i (by omega))).mpr ⟨rfl, left, right⟩⟩

def carry (w t : Nat) (u : Nat → Nat) (i : Nat) : Nat :=
  if w ≤ t + u i then 1 else 0

def key (w c t : Nat) (u : Nat → Nat) (i : Nat) : Nat := (c+i)*w + t + u i

theorem cell_quotient (w c t : Nat) (u : Nat → Nat) (i : Nat)
    (ht : t < w) (hu : u i < w) :
    key w c t u i / w = c+i + carry w t u i := by
  rw [key, Nat.add_assoc, Nat.mul_comm (c+i) w, Nat.mul_add_div (by omega)]
  simp [Nat.add_div (by omega : 0 < w), Nat.div_eq_of_lt ht, Nat.div_eq_of_lt hu,
    Nat.mod_eq_of_lt ht, Nat.mod_eq_of_lt hu, carry]

/-- Key order follows the original cell order even after a common translation. -/
theorem key_strict (w c t : Nat) (u : Nat → Nat) {i j : Nat}
    (hij : i < j) (hu : u i < w) : key w c t u i < key w c t u j := by
  have mul := Nat.mul_le_mul_right w (show c+i+1 ≤ c+j by omega)
  simp only [Nat.add_mul, Nat.one_mul] at mul
  simp only [key, Nat.add_mul]
  omega

/-- The arithmetic statement for the translated key family (also valid for
non-power-of-two w). Addresses are normalized by the first key's quotient. -/
theorem translated_rank_perm_iff (w c t m : Nat) (u : Nat → Nat)
    (ht : t < w) (hu : ∀ i ≤ m, u i < w) :
    (((List.range (m+1)).map (fun i => key w c t u i / w - key w c t u 0 / w)).Perm
      (List.range (m+1))) ↔ ∀ i ≤ m, carry w t u i = carry w t u 0 := by
  have same (i : Nat) (hi : i ∈ List.range (m+1)) :
      key w c t u i / w - key w c t u 0 / w = address (carry w t u) i := by
    rw [cell_quotient _ _ _ _ _ ht (hu i (by have := List.mem_range.mp hi; omega)),
        cell_quotient _ _ _ _ _ ht (hu 0 (by omega))]
    unfold address
    omega
  rw [List.map_congr_left same]
  exact perm_iff_constant_carry _ _ (by intro i _; unfold carry; split <;> decide)

end Alignment

#print axioms Alignment.translated_rank_perm_iff

#print axioms Alignment.range_guard_iff
#print axioms Alignment.repeated_positions_eq_descents
