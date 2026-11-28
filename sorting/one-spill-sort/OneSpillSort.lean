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


-- Repair


/-! Single-collision repair. A two-key cell represents the occupied native slot
and the one shared spill, recorded together for the ascending output scan. -/
namespace GridRepair

inductive Cell where
  | empty
  | one (x : Nat)
  | two (x y : Nat)
  deriving Repr, DecidableEq

def Cell.keys : Cell → List Nat
  | .empty => []
  | .one x => [x]
  | .two x y => [x,y]

def Cell.insert (c : Cell) (x : Nat) (spare : Bool) : Option (Cell × Bool) :=
  match c, spare with
  | .empty, b => some (.one x, b)
  | .one y, true =>
    if x ≤ y then some (.two x y, false) else some (.two y x, false)
  | _, _ => none

def scan (cs : List Cell) : List Nat := cs.flatMap Cell.keys

def place (q : Nat → Nat) : List Nat → Array Cell → Bool → Option (Array Cell)
  | [], t, _ => some t
  | x :: xs, t, spare => do
    let c ← t[q x]?
    let (d, b) ← c.insert x spare
    place q xs (t.setIfInBounds (q x) d) b

def attempt (q : Nat → Nat) (xs : List Nat) : Option (List Nat) :=
  (place q xs (Array.replicate xs.length .empty) true).map (fun t => scan t.toList)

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

private theorem scan_sorted (q : Nat → Nat) (mono : GridSort.Nondecreasing q)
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

private theorem insert_facts (q : Nat → Nat) (x : Nat) (c d : Cell) (s b : Bool)
    (hc : GoodCell q (q x) c) (step : c.insert x s = some (d,b)) :
    GoodCell q (q x) d ∧ d.keys.Perm (x :: c.keys) := by
  cases c with
  | empty => simp [Cell.insert] at step; obtain ⟨rfl,rfl⟩ := step; simp [GoodCell, Cell.keys]
  | two y z => cases s <;> simp [Cell.insert] at step
  | one y =>
    have hy : q y = q x := hc.2 y (by simp [Cell.keys])
    cases s with
    | false => simp [Cell.insert] at step
    | true =>
      by_cases hxy : x ≤ y
      · simp [Cell.insert,hxy] at step
        obtain ⟨rfl,rfl⟩ := step
        simp [GoodCell, Cell.keys, hxy, hy]
      · simp [Cell.insert,hxy] at step
        obtain ⟨rfl,rfl⟩ := step
        exact ⟨by simp [GoodCell, Cell.keys, Nat.le_of_lt (Nat.lt_of_not_ge hxy), hy],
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

private theorem place_facts (q : Nat → Nat) (xs : List Nat) (t u : Array Cell) (s : Bool)
    (good : Good q 0 t.toList) (done_ : place q xs t s = some u) :
    Good q 0 u.toList ∧ (scan u.toList).Perm (xs ++ scan t.toList) := by
  induction xs generalizing t s with
  | nil =>
    have he : t = u := Option.some.inj done_
    subst u
    exact ⟨good, .refl _⟩
  | cons x xs ih =>
    cases h : t[q x]? with
    | none => simp [place,h] at done_
    | some c =>
      cases hstep : c.insert x s with
      | none => simp [place,h,hstep] at done_
      | some pair =>
        rcases pair with ⟨d,b⟩
        have dl : t.toList[q x]? = some c := by simpa using h
        have cg : GoodCell q (q x) c := by simpa using good_get q 0 (q x) _ _ good dl
        obtain ⟨gd, pd⟩ := insert_facts q x c d s b cg hstep
        obtain ⟨gw, pw⟩ := write_facts q 0 (q x) x _ c d good dl (by simpa using gd) pd
        have rest : place q xs (t.setIfInBounds (q x) d) b = some u := by
          simpa [place, h, hstep] using done_
        obtain ⟨gu, pu⟩ := ih _ b (by simpa using gw) rest
        refine ⟨gu, pu.trans ?_⟩
        have written : (scan (t.setIfInBounds (q x) d).toList).Perm (x :: scan t.toList) := by
          simpa using pw
        exact (written.append_left xs).trans List.perm_middle

theorem attempt_correct (q : Nat → Nat) (mono : GridSort.Nondecreasing q)
    (xs ys : List Nat) (done_ : attempt q xs = some ys) :
    ys.Pairwise (· ≤ ·) ∧ ys.Perm xs := by
  unfold attempt at done_
  cases h : place q xs (Array.replicate xs.length .empty) true with
  | none => simp [h] at done_
  | some t =>
    simp [h] at done_
    subst ys
    have init : Good q 0 (Array.replicate xs.length Cell.empty).toList := by
      simpa using good_empty q 0 xs.length
    obtain ⟨good, hp⟩ := place_facts q xs _ _ true init h
    have hempty : ∀ n, scan (List.replicate n Cell.empty) = [] := by
      intro n
      induction n with
      | zero => rfl
      | succ n ih => simp [List.replicate_succ, scan, Cell.keys]
    exact ⟨scan_sorted q mono 0 _ good, by simpa [hempty] using hp⟩

def sort : List Nat → List Nat
  | [] => []
  | [x] => [x]
  | x :: y :: rest =>
    let xs := x :: y :: rest
    let lo := (y :: rest).foldl min x
    let hi := (y :: rest).foldl max x
    let q := GridSort.bin lo (GridSort.fittedShift xs.length lo hi)
    if q hi = xs.length - 1 then
      match attempt q xs with
      | some ys => ys
      | none => GridSort.mergeFallback xs
    else GridSort.mergeFallback xs

theorem sort_correct : GridSort.IsSorting sort := by
  intro xs
  match xs with
  | [] => simp [sort]
  | [x] => simp [sort]
  | x :: y :: rest =>
    simp only [sort]
    split
    · generalize hq : GridSort.bin _ _ = q
      have hm : GridSort.Nondecreasing q := hq ▸ GridSort.bin_nondecreasing _ _
      cases h : attempt q (x::y::rest) with
      | none => exact GridSort.merge_correct _
      | some ys => exact attempt_correct q hm _ _ h
    · exact GridSort.merge_correct _

/-- Auxiliary set of distinct ranks, stored as a duplicate-free list starting from []. -/
def distinctRanks (q : Nat → Nat) : List Nat → List Nat → List Nat
  | [], seen => seen
  | x :: xs, seen => distinctRanks q xs (List.insert (q x) seen)


private theorem distinct_nodup (q : Nat → Nat) (xs seen : List Nat) (hn : seen.Nodup) :
    (distinctRanks q xs seen).Nodup := by
  induction xs generalizing seen with
  | nil => exact hn
  | cons x xs ih =>
    apply ih (List.insert (q x) seen)
    by_cases hx : q x ∈ seen
    · simpa [List.insert_of_mem hx] using hn
    · simp [List.nodup_cons, hx, hn]

private theorem distinct_mem (q : Nat → Nat) (xs seen : List Nat) (i : Nat) :
    i ∈ distinctRanks q xs seen ↔ i ∈ seen ∨ i ∈ xs.map q := by
  induction xs generalizing seen with
  | nil => simp [distinctRanks]
  | cons x xs ih =>
    rw [distinctRanks, ih]
    by_cases hx : q x ∈ seen
    · simp only [List.insert_of_mem hx, List.map_cons, List.mem_cons]
      constructor
      · rintro (h|h)
        · exact Or.inl h
        · exact Or.inr (Or.inr h)
      · rintro (h|rfl|h)
        · exact Or.inl h
        · exact Or.inl hx
        · exact Or.inr h
    · simp only [List.insert_of_not_mem hx, List.map_cons, List.mem_cons]
      grind

/-- The cardinality in the acceptance theorem counts each input rank exactly once. -/
theorem distinctRanks_spec (q : Nat → Nat) (xs : List Nat) :
    (distinctRanks q xs []).Nodup ∧ ∀ i, i ∈ distinctRanks q xs [] ↔ i ∈ xs.map q := by
  exact ⟨distinct_nodup q xs [] (by simp), fun i => by simpa using distinct_mem q xs [] i⟩

private theorem distinct_bounded (q : Nat → Nat) (xs seen : List Nat) :
    (distinctRanks q xs seen).length ≤ xs.length + seen.length := by
  induction xs generalizing seen with
  | nil => simp [distinctRanks]
  | cons x xs ih =>
    by_cases hx : q x ∈ seen
    · simp only [distinctRanks, List.insert_of_mem hx, List.length_cons]
      have := ih seen
      omega
    · simp only [distinctRanks, List.insert_of_not_mem hx, List.length_cons]
      have := ih (q x :: seen)
      simp only [List.length_cons] at this
      omega

private def Tracks (t : Array Cell) (seen : List Nat) (spare : Bool) : Prop :=
  (∀ i, i < t.size → (t[i]? = some Cell.empty ↔ i ∉ seen)) ∧
  ∀ (i a b : Nat), t[i]? = some (Cell.two a b) → spare = false

private theorem track_one (t : Array Cell) (seen : List Nat) (s : Bool) (i x : Nat)
    (ht : Tracks t seen s) (bound : i < t.size) :
    Tracks (t.setIfInBounds i (.one x)) (i :: seen) s := by
  constructor
  · intro j hj
    by_cases he : i = j
    · subst j
      simp [bound]
    · simpa [Array.getElem?_setIfInBounds, he, Ne.symm he] using ht.1 j (by simpa using hj)
  · intro j a b h
    by_cases he : i = j
    · subst j
      simp [bound] at h
    · exact ht.2 j a b (by simpa [Array.getElem?_setIfInBounds, he] using h)

private theorem track_two (t : Array Cell) (seen : List Nat) (s : Bool) (i x y : Nat)
    (ht : Tracks t seen s) (bound : i < t.size) (hi : i ∈ seen) :
    Tracks (t.setIfInBounds i (.two x y)) seen false := by
  constructor
  · intro j hj
    by_cases he : i = j
    · subst j
      simp [bound, hi]
    · simpa [Array.getElem?_setIfInBounds, he] using ht.1 j (by simpa using hj)
  · simp

private theorem place_bounds (q : Nat → Nat) (xs : List Nat) (t u : Array Cell) (s : Bool)
    (h : place q xs t s = some u) : ∀ x ∈ xs, q x < t.size := by
  induction xs generalizing t s with
  | nil => simp
  | cons x xs ih =>
    cases hg : t[q x]? with
    | none => simp [place,hg] at h
    | some c =>
      cases hs : c.insert x s with
      | none => simp [place,hg,hs] at h
      | some db =>
        rcases db with ⟨d,b⟩
        obtain ⟨bound,_⟩ := Array.getElem?_eq_some_iff.mp hg
        have hh : place q xs (t.setIfInBounds (q x) d) b = some u := by
          simpa [place,hg,hs] using h
        have ht := ih _ b hh
        simpa [bound] using ht

private theorem place_count (q : Nat → Nat) (xs : List Nat) (t : Array Cell)
    (s : Bool) (seen : List Nat) (ht : Tracks t seen s)
    (bound : ∀ x ∈ xs, q x < t.size) :
    (place q xs t s).isSome = true ↔
      xs.length + seen.length ≤ (distinctRanks q xs seen).length + s.toNat := by
  induction xs generalizing t s seen with
  | nil => simp [place, distinctRanks]
  | cons x xs ih =>
    have bx := bound x (by simp)
    have rest : ∀ z ∈ xs, q z < t.size := fun z hz => bound z (by simp [hz])
    cases hg : t[q x]? with
    | none => have h := Array.getElem?_eq_none_iff.mp hg; omega
    | some c =>
      cases c with
      | empty =>
        have absent := (ht.1 (q x) bx).mp hg
        have new := track_one t seen s (q x) x ht bx
        have step := ih _ s (q x :: seen) new (by simpa using rest)
        simpa [place, hg, Cell.insert, distinctRanks, List.insert_of_not_mem absent,
          Nat.add_assoc, Nat.add_comm, Nat.add_left_comm] using step
      | one y =>
        have present : q x ∈ seen := by
          by_cases h : q x ∈ seen
          · exact h
          · have he := (ht.1 (q x) bx).mpr h
            simp [hg] at he
        cases s with
        | false =>
          have maxl := distinct_bounded q xs seen
          simp [place, hg, Cell.insert, distinctRanks, List.insert_of_mem present]
          omega
        | true =>
          by_cases hxy : x ≤ y
          · have new := track_two t seen true (q x) x y ht bx present
            have step := ih _ false seen new (by simpa using rest)
            simp [place, hg, Cell.insert, hxy, distinctRanks, List.insert_of_mem present]
            exact step.trans (by simp; omega)
          · have new := track_two t seen true (q x) y x ht bx present
            have step := ih _ false seen new (by simpa using rest)
            simp [place, hg, Cell.insert, hxy, distinctRanks, List.insert_of_mem present]
            exact step.trans (by simp; omega)
      | two a b =>
        have spent := ht.2 (q x) a b hg
        subst s
        have present : q x ∈ seen := by
          by_cases h : q x ∈ seen
          · exact h
          · have he := (ht.1 (q x) bx).mpr h
            simp [hg] at he
        have maxl := distinct_bounded q xs seen
        simp [place, hg, Cell.insert, distinctRanks, List.insert_of_mem present]
        omega

theorem attempt_accepts_iff (q : Nat → Nat) (xs : List Nat) :
    (attempt q xs).isSome = true ↔
      (∀ x ∈ xs, q x < xs.length) ∧ xs.length ≤ (distinctRanks q xs []).length + 1 := by
  have init : Tracks (Array.replicate xs.length Cell.empty) [] true := by
    constructor
    · intro i hi
      simp only [Array.size_replicate] at hi
      simp [hi]
    · intro i a b h
      simp only [Array.getElem?_replicate] at h
      split at h <;> cases h
  simp only [attempt, Option.isSome_map]
  constructor
  · intro h
    obtain ⟨t,lt⟩ := Option.isSome_iff_exists.mp h
    have hb := place_bounds q xs _ _ true lt
    exact ⟨by simpa using hb, by simpa using (place_count q xs _ true [] init hb).mp h⟩
  · rintro ⟨hb,hn⟩
    apply (place_count q xs _ true [] init (by simpa using hb)).mpr
    simpa using hn

-- Distinct colliding keys, equal keys, an exhausted budget, and an invalid rank.
#guard attempt (· / 10) [20, 13, 10, 30] == some [10, 13, 20, 30]
#guard attempt (· / 10) [20, 13, 13, 30] == some [13, 13, 20, 30]
#guard attempt (· / 10) [20, 13, 13, 12] == none
#guard attempt (· / 10) [10, 10, 40, 30] == none

end GridRepair

#print axioms GridRepair.attempt_correct
#print axioms GridRepair.sort_correct

#print axioms GridRepair.attempt_accepts_iff

#print axioms GridRepair.distinctRanks_spec


-- RepairPhase


/-! A connection between the executable single-spill scatter and the
1→0 descent count, including arbitrary permutations of the input keys. -/
namespace RepairPhase

open Alignment GridRepair

def numberOfDescents (d : Nat → Nat) (m : Nat) : Nat :=
  (List.range m).countP (fun i => decide (d i = 1 ∧ d (i+1) = 0))

private theorem distinct_snoc (q : Nat → Nat) (xs seen : List Nat) (x : Nat) :
    distinctRanks q (xs ++ [x]) seen = List.insert (q x) (distinctRanks q xs seen) := by
  induction xs generalizing seen with
  | nil => rfl
  | cons a xs ih => exact ih _

private theorem distinct_count_congr (q r : Nat → Nat) (xs ys : List Nat)
    (hp : (xs.map q).Perm (ys.map r)) :
    (distinctRanks q xs []).length = (distinctRanks r ys []).length := by
  obtain ⟨hx, mx⟩ := distinctRanks_spec q xs
  obtain ⟨hy, my⟩ := distinctRanks_spec r ys
  apply Nat.le_antisymm
  · apply hx.length_le_of_subset
    intro a ha
    exact (my a).mpr (hp.mem_iff.mp ((mx a).mp ha))
  · apply hy.length_le_of_subset
    intro a ha
    exact (mx a).mpr (hp.mem_iff.mpr ((my a).mp ha))

private theorem next_present (d : Nat → Nat) (m : Nat) (binary : ∀ i ≤ m+1, d i ≤ 1) :
    address d (m+1) ∈ distinctRanks (address d) (List.range (m+1)) [] ↔
    d m = 1 ∧ d (m+1) = 0 := by
  rw [(distinctRanks_spec _ _).2, List.mem_map]
  constructor
  · rintro ⟨k, hk, he⟩
    have bound := List.mem_range.mp hk
    obtain ⟨adj, prev, curr⟩ := (collision_pair_iff d bound (binary 0 (by omega))
      (binary k (by omega))).mp he
    have : k = m := by omega
    exact ⟨this ▸ prev, curr⟩
  · rintro ⟨a,b⟩
    exact ⟨m, List.mem_range.mpr (by omega), (collision_pair_iff d (by omega)
      (binary 0 (by omega)) (binary m (by omega))).mpr ⟨rfl,a,b⟩⟩

/-- The number of distinct occupied cells plus the descents equals the key count. -/
theorem distinct_plus_descents (d : Nat → Nat) (m : Nat) (binary : ∀ i ≤ m, d i ≤ 1) :
    (distinctRanks (address d) (List.range (m+1)) []).length + numberOfDescents d m = m+1 := by
  induction m with
  | zero => simp [List.range_succ, distinctRanks, numberOfDescents]
  | succ m ih =>
    have prev := ih (fun i hi => binary i (by omega))
    rw [List.range_succ, distinct_snoc]
    have desc_inc : numberOfDescents d (m+1) = numberOfDescents d m +
        (if d m = 1 ∧ d (m+1) = 0 then 1 else 0) := by
      unfold numberOfDescents
      rw [List.range_succ, List.countP_append]
      simp
    rw [desc_inc]
    by_cases hd : d m = 1 ∧ d (m+1) = 0
    · have present := (next_present d m binary).mpr hd
      simp [List.insert_of_mem present, hd]
      omega
    · have absent := fun h => hd ((next_present d m binary).mp h)
      simp [List.insert_of_not_mem absent, hd]
      omega

/-- The actual single-spill attempt, under the extrema guard, accepts exactly
equal endpoint carries with at most one descent. The keys may arrive in any order. -/
theorem repair_accepts_iff (q d : Nat → Nat) (xs : List Nat) (m : Nat)
    (binary : ∀ i ≤ m, d i ≤ 1)
    (hp : (xs.map q).Perm ((List.range (m+1)).map (address d))) :
    (address d m = m ∧ (GridRepair.attempt q xs).isSome = true) ↔
    (d m = d 0 ∧ numberOfDescents d m ≤ 1) := by
  have len : xs.length = m+1 := by simpa using hp.length_eq
  have cnt := distinct_count_congr q (address d) xs (List.range (m+1)) hp
  have formula := distinct_plus_descents d m binary
  rw [range_guard_iff, GridRepair.attempt_accepts_iff, len, cnt]
  constructor
  · rintro ⟨h, _, e⟩
    exact ⟨h, by omega⟩
  · rintro ⟨eq, small⟩
    refine ⟨eq, ?_, by omega⟩
    intro x hx
    obtain ⟨i, hi, a⟩ := List.mem_map.mp (hp.subset (List.mem_map.mpr ⟨x,hx,rfl⟩))
    rw [← a]
    have bound := List.mem_range.mp hi
    have bit := binary i (by omega)
    unfold address
    by_cases last : i = m
    · subst i; omega
    · omega

end RepairPhase

#print axioms RepairPhase.distinct_plus_descents
#print axioms RepairPhase.repair_accepts_iff


-- PhaseCount


/-! Counting phase patterns under independent fair carries. For an n-key family
there are m=n-1 transitions. Each assignment of the m remaining bits extends a
fixed first bit, with the final bit required to match the first. -/
namespace PhaseCount

def tails : Nat → List (List Bool)
  | 0 => [[]]
  | m+1 => (tails m).map (false :: ·) ++ (tails m).map (true :: ·)

def endBit (first : Bool) : List Bool → Bool
  | [] => first
  | x :: xs => endBit x xs

def descents (first : Bool) : List Bool → Nat
  | [] => 0
  | x :: xs => (if first && !x then 1 else 0) + descents x xs

def accepted (current target : Bool) (budget : Nat) : List Bool → Bool
  | [] => current == target
  | x :: xs =>
    if current && !x then
      match budget with
      | 0 => false
      | k+1 => accepted x target k xs
    else accepted x target budget xs

theorem accepted_iff (b end_ : Bool) (k : Nat) (xs : List Bool) :
    accepted b end_ k xs = true ↔ endBit b xs = end_ ∧ descents b xs ≤ k := by
  induction xs generalizing b k with
  | nil => simp [accepted, endBit, descents]
  | cons x xs ih =>
    cases b <;> cases x <;> cases k <;> simp [accepted, endBit, descents, ih] <;> omega

def count (b end_ : Bool) (k m : Nat) : Nat :=
  (tails m).countP (accepted b end_ k)

theorem tails_length (m : Nat) : (tails m).length = 2^m := by
  induction m with
  | zero => decide
  | succ m ih => simp [tails, ih, Nat.pow_succ]; omega

theorem tails_nodup (m : Nat) : (tails m).Nodup := by
  induction m with
  | zero => decide
  | succ m ih =>
    simp only [tails, List.nodup_append, List.mem_map]
    constructor
    · simpa [List.Nodup, List.pairwise_map] using ih
    constructor
    · simpa [List.Nodup, List.pairwise_map] using ih
    · rintro a ⟨l, _, rfl⟩ b ⟨k, _, rfl⟩
      simp

theorem mem_tails_iff (xs : List Bool) (m : Nat) : xs ∈ tails m ↔ xs.length = m := by
  induction m generalizing xs with
  | zero => simp [tails]
  | succ m ih =>
    cases xs with
    | nil => simp [tails]
    | cons b bs => cases b <;> simp [tails, ih]

private theorem count_zero (b t : Bool) (k : Nat) :
    count b t k 0 = (if b = t then 1 else 0) := by cases b <;> cases t <;> rfl

private theorem count_false (t : Bool) (k m : Nat) :
    count false t k (m+1) = count false t k m + count true t k m := by
  simp [count, tails, List.countP_map, Function.comp_def, accepted]

private theorem count_true_zero (t : Bool) (m : Nat) :
    count true t 0 (m+1) = count true t 0 m := by
  simp [count, tails, List.countP_map, Function.comp_def, accepted]

private theorem count_true_succ (t : Bool) (k m : Nat) :
    count true t (k+1) (m+1) = count false t k m + count true t (k+1) m := by
  simp [count, tails, List.countP_map, Function.comp_def, accepted]

private theorem paths (m : Nat) :
    count true false 0 m = 0 ∧ count true true 0 m = 1 ∧
    count false false 0 m = 1 ∧ count false true 0 m = m ∧ count true false 1 m = m := by
  induction m with
  | zero => decide
  | succ m ih =>
    obtain ⟨a,b,c,d,e⟩ := ih
    simp [count_true_zero, count_false, count_true_succ, a,b,c,d,e, Nat.add_comm]

/-- Total count of the equal-endpoint patterns with at most one descent.
This is 2(1 + choose(m,2)). All 2^(m+1) equiprobable patterns are enumerated
by the two starting bits and the tails of length m. -/
theorem fair_pattern_count (m : Nat) :
    count false false 1 m + count true true 1 m = 2 + m*(m-1) := by
  induction m with
  | zero => decide
  | succ m ih =>
    obtain ⟨_,_,_,up,down⟩ := paths m
    rw [count_false, count_true_succ, up, down]
    cases m with
    | zero => decide
    | succ m =>
      simp only [Nat.zero_add, Nat.add_sub_cancel, Nat.succ_mul, Nat.mul_succ] at *
      omega

end PhaseCount

#print axioms PhaseCount.accepted_iff
#print axioms PhaseCount.tails_nodup
#print axioms PhaseCount.mem_tails_iff
#print axioms PhaseCount.fair_pattern_count


-- Emit


/-! Bulk-copy refinement for a successful single-spill table.
The hole's data word is universally quantified: the output cannot depend on it.
The two exceptional positions split every other entry into three singleton runs.
Ranges are half-open, as in std::copy. -/
namespace BulkEmit
open GridRepair

def segment (words : List Nat) (first stop : Nat) : List Nat :=
  (words.drop first).take (stop - first)

def emit (words : List Nat) (hole double spill : Nat) : List Nat :=
  let resident := words[double]?.getD 0
  let pair := [min resident spill, max resident spill]
  if hole < double then
    segment words 0 hole ++ segment words (hole+1) double ++ pair ++
      segment words (double+1) words.length
  else
    segment words 0 double ++ pair ++ segment words (double+1) hole ++
      segment words (hole+1) words.length

def layout (pre mid post : List Nat) (a b : Nat) : List Nat :=
  pre ++ a :: (mid ++ b :: post)

private theorem slices (pre mid post : List Nat) (a b : Nat) :
    let words := layout pre mid post a b
    let p := pre.length
    let q := p + 1 + mid.length
    segment words 0 p = pre ∧ segment words (p+1) q = mid ∧
    segment words (q+1) words.length = post ∧ words[p]? = some a ∧ words[q]? = some b := by
  dsimp only
  have getAt (xs : List Nat) (v : Nat) (ys : List Nat) :
      (xs ++ v :: ys)[xs.length]? = some v := by simp
  have afterPre : (layout pre mid post a b).drop (pre.length+1) = mid ++ b :: post := by
    rw [layout, List.drop_append]
    simp [List.drop_of_length_le]
  have afterMid : (layout pre mid post a b).drop (pre.length+1+mid.length+1) = post := by
    rw [show pre.length+1+mid.length+1 = (pre.length+1)+(mid.length+1) by omega,
        ← List.drop_drop, afterPre, List.drop_append]
    simp [List.drop_of_length_le]
  refine ⟨?_, ?_, ?_, getAt _ _ _, ?_⟩
  · simp [segment, layout]
  · simp [segment, afterPre]
  · rw [segment, afterMid]
    have e : (layout pre mid post a b).length - (pre.length+1+mid.length+1) = post.length := by
      simp [layout]; omega
    simp [e]
  · rw [layout, List.getElem?_append_right (by omega)]
    rw [show pre.length + 1 + mid.length - pre.length = mid.length + 1 by omega]
    exact getAt mid b post

private theorem singletons (xs : List Nat) : scan (xs.map Cell.one) = xs := by
  induction xs with
  | nil => rfl
  | cons x xs ih => simpa [scan,Cell.keys] using congrArg (x :: ·) ih

private theorem scan_parts (pre mid post : List Nat) (a b : Cell) :
    scan (pre.map Cell.one ++ a :: (mid.map Cell.one ++ b :: post.map Cell.one)) =
    pre ++ a.keys ++ mid ++ b.keys ++ post := by
  simp only [scan, List.flatMap_append, List.flatMap_cons]
  change scan (pre.map Cell.one) ++ (a.keys ++ (scan (mid.map Cell.one) ++
    (b.keys ++ scan (post.map Cell.one)))) = _
  simp [singletons, List.append_assoc]

/-- Hole before the double cell, with arbitrary (even empty) copy runs. -/
theorem hole_before_double (pre mid post : List Nat) (holeWord resident spill : Nat) :
    emit (layout pre mid post holeWord resident) pre.length (pre.length+1+mid.length) spill =
    scan (pre.map Cell.one ++ .empty :: (mid.map Cell.one ++
      .two (min resident spill) (max resident spill) :: post.map Cell.one)) := by
  obtain ⟨prefix_, middle, suffix, _, atDouble⟩ := slices pre mid post holeWord resident
  rw [emit, ite_eq_left (by omega), atDouble, prefix_, middle, suffix, scan_parts]
  simp [Cell.keys]

/-- Double cell before the hole, with arbitrary (even empty) copy runs. -/
theorem double_before_hole (pre mid post : List Nat) (holeWord resident spill : Nat) :
    emit (layout pre mid post resident holeWord) (pre.length+1+mid.length) pre.length spill =
    scan (pre.map Cell.one ++ .two (min resident spill) (max resident spill) ::
      (mid.map Cell.one ++ .empty :: post.map Cell.one)) := by
  obtain ⟨prefix_, middle, suffix, atDouble, _⟩ := slices pre mid post resident holeWord
  rw [emit, ite_eq_right (by omega), atDouble, prefix_, middle, suffix, scan_parts]
  simp [Cell.keys]

end BulkEmit

#print axioms BulkEmit.hole_before_double
#print axioms BulkEmit.double_before_hole
