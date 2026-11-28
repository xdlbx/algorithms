import Std

/-! A functional model of the Bracket Count candidate in
`python/benchmarks/discovery/counts.cpp`. Lists model contiguous live views.
The proof covers both bound semantics and all dispatch branches, including
both fallback counts. The galloping advance is specified by its lower-bound
suffix. The exponential probe schedule, std::lower_bound implementation,
raw pointer operations, compiler and foreign interface are outside the proof. -/

set_option autoImplicit false
namespace BracketCount

/-- A strictly increasing list cannot contain more keys than its enclosing interval. -/
private theorem length_bound {xs : List Nat} {lo stop : Nat}
    (sorted : xs.Pairwise (· < ·))
    (bounds : ∀ x ∈ xs, lo ≤ x ∧ x < stop) : xs.length ≤ stop - lo := by
  induction xs generalizing lo with
  | nil => simp
  | cons a tail ih =>
    have head_bounds := bounds a (by simp)
    have strict := List.pairwise_cons.mp sorted
    have tail_length := ih (lo := a + 1) strict.2 (by
      intro x hx
      exact ⟨strict.1 x hx, (bounds x (by simp [hx])).2⟩)
    simp only [List.length_cons]
    omega

/-- If an ordered list fills its capacity in [lo, lo+n), it is exactly that range. -/
theorem full_slice {xs : List Nat} {lo n : Nat}
    (sorted : xs.Pairwise (· < ·))
    (bounds : ∀ x ∈ xs, lo ≤ x ∧ x < lo + n)
    (full : xs.length = n) : xs = List.range' lo n := by
  induction xs generalizing lo n with
  | nil => simp_all
  | cons a tail ih =>
    cases n with
    | zero => simp at full
    | succ k =>
      have head_bounds := bounds a (by simp)
      have strict := List.pairwise_cons.mp sorted
      have after_head : ∀ x ∈ tail, a + 1 ≤ x ∧ x < lo + (k + 1) := by
        intro x hx
        exact ⟨strict.1 x hx, (bounds x (by simp [hx])).2⟩
      have capacity := length_bound strict.2 after_head
      have rest_length : tail.length = k := by simpa using full
      have first_eq : a = lo := by omega
      subst a
      rw [List.range'_succ]
      congr 1
      apply ih strict.2 _ rest_length
      intro x hx
      have bound := after_head x hx
      omega

/-- Endpoints of a nonempty strictly increasing list bound all its members. -/
private theorem endpoint_bounds {xs : List Nat} {lo hi : Nat}
    (sorted : xs.Pairwise (· < ·)) (first : xs.head? = some lo)
    (last : xs.getLast? = some hi) : ∀ x ∈ xs, lo ≤ x ∧ x ≤ hi := by
  intro x hx
  constructor
  · obtain ⟨tail, rfl⟩ := List.head?_eq_some_iff.mp first
    rcases List.mem_cons.mp hx with rfl | h
    · exact Nat.le_refl _
    · exact Nat.le_of_lt ((List.pairwise_cons.mp sorted).1 x h)
  · obtain ⟨front, rfl⟩ := List.getLast?_eq_some_iff.mp last
    rcases List.mem_append.mp hx with h | h
    · exact Nat.le_of_lt ((List.pairwise_append.mp sorted).2.2 x h hi (by simp))
    · have same : x = hi := by simpa using h
      exact Nat.le_of_eq same

/-- The native certificate's inclusive endpoint arithmetic characterizes every key. -/
theorem dense_iff_between {xs : List Nat} {lo hi : Nat}
    (sorted : xs.Pairwise (· < ·)) (first : xs.head? = some lo)
    (last : xs.getLast? = some hi) (full : xs.length = hi - lo + 1) (x : Nat) :
    x ∈ xs ↔ lo ≤ x ∧ x ≤ hi := by
  have bounds := endpoint_bounds sorted first last
  have ordered := (bounds lo (List.mem_of_head? first)).2
  have range := full_slice (lo := lo) sorted (fun k hk => by
    have member := bounds k hk
    constructor <;> omega) full
  rw [range, List.mem_range'_1]
  omega

/-- Count the other operand's matching entries. For duplicate-free inputs, each
entry represents one member of the set intersection. -/
def intersectionCount (xs ys : List Nat) : Nat :=
  (ys.filter (fun x => decide (x ∈ xs))).length

/-- Keep exactly the entries in the closed interval [lo, hi]. -/
def clip (ys : List Nat) (lo hi : Nat) : List Nat :=
  ys.filter (fun x => decide (lo ≤ x ∧ x ≤ hi))

/-- The dense branch can return the clipped length. The equality even holds
with repeated keys in the other operand when each occurrence counts separately. -/
theorem density_shortcut {xs : List Nat} (ys : List Nat) {lo hi : Nat}
    (sorted : xs.Pairwise (· < ·)) (first : xs.head? = some lo)
    (last : xs.getLast? = some hi) (full : xs.length = hi - lo + 1) :
    intersectionCount xs ys = (clip ys lo hi).length := by
  unfold intersectionCount clip
  congr 1
  apply List.filter_congr
  intro x _
  simp only [decide_eq_decide]
  exact dense_iff_between sorted first last full x

/-- The actual native word can hold the entire closed interval's size. -/
theorem capacity_fits_uint64 {lo hi : Nat} (hi32 : hi < 2^32) :
    hi - lo + 1 < 2^64 := by omega

theorem empty_left (ys : List Nat) : intersectionCount [] ys = 0 := by
  simp [intersectionCount]

theorem empty_right (xs : List Nat) : intersectionCount xs [] = 0 := by
  simp [intersectionCount]

example : intersectionCount [4294967295] [0, 4294967294, 4294967295] = 1 := by decide

/-- Ranks returned by lower_bound and upper_bound, counting the monotone prefix. -/
def lowerRank (xs : List Nat) (key : Nat) := (xs.takeWhile (· < key)).length
def upperRank (xs : List Nat) (key : Nat) := (xs.takeWhile (· ≤ key)).length

/-- The suffix/prefix specification of the two successive bounds searches in C++.
Reversed bounds and empty inputs both produce the empty slice. -/
def boundsSlice (xs : List Nat) (lo hi : Nat) :=
  (xs.dropWhile (· < lo)).takeWhile (· ≤ hi)

private theorem monotoneTake {p : Nat → Bool} (down : ∀ a b, a ≤ b → p b → p a)
    {xs : List Nat} (s : xs.Pairwise (· ≤ ·)) : xs.takeWhile p = xs.filter p := by
  induction xs with
  | nil => rfl
  | cons a tail ih =>
    have hs := List.pairwise_cons.mp s
    by_cases h : p a
    · simp [List.takeWhile, h, ih hs.2]
    · have none : tail.filter p = [] := List.filter_eq_nil_iff.mpr
        (fun b hb pb => h (down a b (hs.1 b hb) pb))
      simp [List.takeWhile, h, none]

private theorem monotoneDrop {p : Nat → Bool} (down : ∀ a b, a ≤ b → p b → p a)
    {xs : List Nat} (s : xs.Pairwise (· ≤ ·)) : xs.dropWhile p = xs.filter (fun x => !(p x)) := by
  induction xs with
  | nil => rfl
  | cons a tail ih =>
    have hs := List.pairwise_cons.mp s
    by_cases h : p a
    · simp [List.dropWhile, h, ih hs.2]
    · have allkeep : tail.filter (fun x => !p x) = tail := List.filter_eq_self.mpr (by
        intro b hb
        simpa using (fun pb => h (down a b (hs.1 b hb) pb)))
      simp [List.dropWhile, h, allkeep]

private theorem downLt (k a b : Nat) (ab : a ≤ b) (hb : decide (b < k)) : decide (a < k) := by
  simp_all; omega

private theorem downLe (k a b : Nat) (ab : a ≤ b) (hb : decide (b ≤ k)) : decide (a ≤ k) := by
  simp_all; omega

theorem boundsSlice_eq_clip {xs : List Nat} (s : xs.Pairwise (· ≤ ·)) (lo hi : Nat) :
    boundsSlice xs lo hi = clip xs lo hi := by
  unfold boundsSlice clip
  rw [monotoneDrop (downLt lo) s, monotoneTake (downLe hi) (s.filter _), List.filter_filter]
  apply List.filter_congr
  intro x _
  by_cases h : x < lo
  · simp [h, Nat.not_le.mpr h]
  · simp [h, Nat.le_of_not_gt h]

/-- Rank subtraction counts closed-interval entries even with repeated keys, with
truncated natural subtraction also handling reversed bounds. It never forms hi+1. -/
theorem rank_difference {xs : List Nat} (s : xs.Pairwise (· ≤ ·)) (lo hi : Nat) :
    upperRank xs hi - lowerRank xs lo = (clip xs lo hi).length := by
  unfold upperRank lowerRank clip
  rw [monotoneTake (downLe hi) s, monotoneTake (downLt lo) s]
  by_cases ord : lo ≤ hi
  · suffices h : (xs.filter (· ≤ hi)).length =
        (xs.filter (· < lo)).length + (xs.filter (fun x => decide (lo ≤ x ∧ x ≤ hi))).length by omega
    induction xs with
    | nil => simp
    | cons a tail ih =>
      have ht := ih (List.pairwise_cons.mp s).2
      by_cases hl : a < lo
      · have hh : a ≤ hi := by omega
        simp [hl, hh, Nat.not_le.mpr hl, ht] <;> omega
      · have al : lo ≤ a := by omega
        by_cases hh : a ≤ hi <;> simp [hl, hh, al, ht] <;> omega
  · have empty : xs.filter (fun x => decide (lo ≤ x ∧ x ≤ hi)) = [] := by
      apply List.filter_eq_nil_iff.mpr
      intro x _
      simp; omega
    have included := List.length_filter_le (fun x : Nat => decide (x ≤ hi)) (xs.filter (· < lo))
    have eq : (xs.filter (· < lo)).filter (· ≤ hi) = xs.filter (· ≤ hi) := by
      rw [List.filter_filter]
      apply List.filter_congr
      intro x _
      by_cases hx : x ≤ hi
      · have hxl : x < lo := by omega
        simp [hx, hxl]
      · simp [hx]
    rw [eq] at included
    rw [empty, Nat.sub_eq_zero_of_le included]
    rfl

/-- Reversing the operands preserves set-intersection size for distinct keys. -/
theorem symmetric_count {xs ys : List Nat} (sx : xs.Pairwise (· < ·))
    (sy : ys.Pairwise (· < ·)) : intersectionCount xs ys = intersectionCount ys xs := by
  have nx : xs.Nodup := sx.imp Nat.ne_of_lt
  have ny : ys.Nodup := sy.imp Nat.ne_of_lt
  apply List.Perm.length_eq
  apply (List.perm_ext_iff_of_nodup (ny.filter _) (nx.filter _)).mpr
  intro a
  simp [and_comm]

/-- Removing keys outside an envelope containing every common key loses no matches. -/
theorem clip_both {xs ys : List Nat} {lo hi : Nat}
    (safe : ∀ x ∈ xs, x ∈ ys → lo ≤ x ∧ x ≤ hi) :
    intersectionCount (clip xs lo hi) (clip ys lo hi) = intersectionCount xs ys := by
  unfold intersectionCount clip
  rw [List.filter_filter]
  congr 1
  apply List.filter_congr
  intro x hy
  by_cases hx : x ∈ xs
  · have hb := safe x hx hy
    simp [hx, hb.1, hb.2]
  · simp [hx]

private theorem discard_left {a : Nat} {xs ys : List Nat} (absent : a ∉ ys) :
    intersectionCount (a :: xs) ys = intersectionCount xs ys := by
  unfold intersectionCount
  congr 1
  apply List.filter_congr
  intro x hx
  have diff : x ≠ a := fun eq => absent (eq ▸ hx)
  simp [diff]

private theorem count_cons_right (xs ys : List Nat) (a : Nat) :
    intersectionCount xs (a :: ys) = (if a ∈ xs then 1 else 0) + intersectionCount xs ys := by
  by_cases h : a ∈ xs <;> simp [intersectionCount, h, Nat.add_comm]

/-- The three head comparisons of the native scalar merge, written with lists. -/
def mergeCount : List Nat → List Nat → Nat
  | [], _ | _, [] => 0
  | a :: xs, b :: ys =>
    if a < b then mergeCount xs (b :: ys)
    else if b < a then mergeCount (a :: xs) ys
    else 1 + mergeCount xs ys
termination_by xs ys => xs.length + ys.length

private theorem below_head_absent {a b : Nat} {ys : List Nat}
    (s : (b :: ys).Pairwise (· < ·)) (lt : a < b) : a ∉ b :: ys := by
  intro h
  rcases List.mem_cons.mp h with eq | h
  · omega
  · have := (List.pairwise_cons.mp s).1 a h
    omega

theorem merge_correct (xs ys : List Nat) (sx : xs.Pairwise (· < ·)) (sy : ys.Pairwise (· < ·)) :
    mergeCount xs ys = intersectionCount xs ys := by
  fun_induction mergeCount xs ys with
  | case1 => simp [empty_left]
  | case2 => simp [empty_right]
  | case3 a xs b ys lt ih =>
    rw [discard_left (below_head_absent sy lt)]
    exact ih (List.pairwise_cons.mp sx).2 sy
  | case4 a xs b ys _ lt ih =>
    rw [count_cons_right, ite_eq_right (below_head_absent sx lt), Nat.zero_add]
    exact ih sx (List.pairwise_cons.mp sy).2
  | case5 a xs b ys h1 h2 ih =>
    have same : a = b := by omega
    subst b
    have absent : a ∉ ys := fun h => Nat.lt_irrefl _ ((List.pairwise_cons.mp sy).1 a h)
    rw [count_cons_right, ite_eq_left (by simp), discard_left absent]
    rw [ih (List.pairwise_cons.mp sx).2 (List.pairwise_cons.mp sy).2]

/-- Galloping's functional contract: advance to the first key not less than the
query, consume a hit once, and carry the suffix to the next strictly larger key. -/
def gallopLoop : List Nat → List Nat → Nat
  | [], _ => 0
  | a :: xs, ys =>
    match ys.dropWhile (· < a) with
    | [] => 0
    | b :: tail =>
      if b = a then 1 + gallopLoop xs tail else gallopLoop xs (b :: tail)

private theorem erase_below {a : Nat} {xs ys : List Nat}
    (sx : (a :: xs).Pairwise (· < ·)) (sy : ys.Pairwise (· ≤ ·)) :
    intersectionCount (a :: xs) (ys.dropWhile (· < a)) = intersectionCount (a :: xs) ys := by
  rw [monotoneDrop (downLt a) sy]
  unfold intersectionCount
  rw [List.filter_filter]
  congr 1
  apply List.filter_congr
  intro b _
  by_cases h : b ∈ a :: xs
  · have le : a ≤ b := by
      rcases List.mem_cons.mp h with rfl | hx
      · exact Nat.le_refl _
      · exact Nat.le_of_lt ((List.pairwise_cons.mp sx).1 b hx)
    simp [h, Nat.not_lt.mpr le]
  · simp [h]

theorem gallop_correct (xs ys : List Nat) (sx : xs.Pairwise (· < ·)) (sy : ys.Pairwise (· < ·)) :
    gallopLoop xs ys = intersectionCount xs ys := by
  induction xs generalizing ys with
  | nil => simp [gallopLoop, empty_left]
  | cons a xs ih =>
    have st := (List.pairwise_cons.mp sx).2
    have weak := sy.imp Nat.le_of_lt
    rw [← erase_below sx weak, gallopLoop]
    cases h : ys.dropWhile (· < a) with
    | nil => simp [empty_right]
    | cons b tail =>
      have sb : (b :: tail).Pairwise (· < ·) := h ▸ sy.sublist (List.dropWhile_sublist _)
      have ge : a ≤ b := by
        have mem : b ∈ ys.dropWhile (· < a) := h ▸ List.mem_cons_self
        rw [monotoneDrop (downLt a) weak] at mem
        simpa using (List.mem_filter.mp mem).2
      by_cases eq : b = a
      · subst b
        have absent : a ∉ tail := fun m => Nat.lt_irrefl _ ((List.pairwise_cons.mp sb).1 a m)
        simp only [ite_true, count_cons_right, List.mem_cons_self, discard_left absent]
        rw [ih _ st (List.pairwise_cons.mp sb).2]
      · simp only [ite_eq_right eq]
        rw [discard_left (below_head_absent sb (by omega))]
        exact ih _ st sb

/-- Native small ≤ large / 8 dispatch, including swapping the shorter operand
to the outer galloping loop. -/
def fallback (xs ys : List Nat) : Nat :=
  if min xs.length ys.length ≤ max xs.length ys.length / 8 then
    if xs.length ≤ ys.length then gallopLoop xs ys else gallopLoop ys xs
  else mergeCount xs ys

theorem fallback_correct (xs ys : List Nat) (sx : xs.Pairwise (· < ·)) (sy : ys.Pairwise (· < ·)) :
    fallback xs ys = intersectionCount xs ys := by
  unfold fallback
  split
  · split
    · exact gallop_correct _ _ sx sy
    · exact (gallop_correct _ _ sy sx).trans (symmetric_count sy sx)
  · exact merge_correct _ _ sx sy

inductive Route where
  | empty | disjoint | clippedEmpty | denseLeft | denseRight | fallback
  deriving DecidableEq, Repr

/-- Last value of the nonempty live view. -/
private def lastKey (a : Nat) (xs : List Nat) := (a :: xs).getLast (by simp)

private theorem last_spec (a : Nat) (xs : List Nat) : (a :: xs).getLast? = some (lastKey a xs) :=
  List.getLast?_eq_some_getLast (by simp)

/-- Concrete clipping branches. A compatible first or last key elides the
corresponding search, exactly as in the C++ view constructor. -/
def endpointSlice (xs : List Nat) (lo hi : Nat) : List Nat :=
  if lo > hi then [] else
    match xs with
    | [] => []
    | a :: tail =>
      let live := if a < lo then (a :: tail).dropWhile (· < lo) else a :: tail
      if lastKey a tail > hi then live.takeWhile (· ≤ hi) else live

theorem endpoint_slice_correct {xs : List Nat} (s : xs.Pairwise (· < ·)) (lo hi : Nat) :
    endpointSlice xs lo hi = clip xs lo hi := by
  by_cases reversed : lo > hi
  · have empty : clip xs lo hi = [] := by
      apply List.filter_eq_nil_iff.mpr
      intro k _
      simp; omega
    simp [endpointSlice, reversed, empty]
  · cases xs with
    | nil => simp [endpointSlice, clip, reversed]
    | cons a tail =>
      rw [← boundsSlice_eq_clip (s.imp Nat.le_of_lt)]
      simp only [endpointSlice, ite_eq_right reversed, boundsSlice]
      have first_guard : (if a < lo then (a :: tail).dropWhile (· < lo) else a :: tail) =
          (a :: tail).dropWhile (· < lo) := by
        by_cases h : a < lo <;> simp [h, List.dropWhile]
      rw [first_guard]
      split
      · rfl
      · rename_i upper
        have weak := (s.sublist (List.dropWhile_sublist (fun k => decide (k < lo)))).imp Nat.le_of_lt
        rw [monotoneTake (downLe hi) weak]
        symm
        apply List.filter_eq_self.mpr
        intro k hk
        have original := List.dropWhile_subset _ hk
        have bound := (endpoint_bounds s rfl (last_spec a tail) k original).2
        simp; omega

theorem endpoint_slice_length {xs : List Nat} (s : xs.Pairwise (· < ·)) (lo hi : Nat) :
    (endpointSlice xs lo hi).length = upperRank xs hi - lowerRank xs lo := by
  rw [endpoint_slice_correct s, rank_difference (s.imp Nat.le_of_lt)]

/-- The two density checks run in the same left-first order as counts.cpp. -/
def clippedDispatch : List Nat → List Nat → Route × Nat
  | [], _ | _, [] => (.clippedEmpty, 0)
  | a :: xs, b :: ys =>
    if (a :: xs).length = lastKey a xs - a + 1 then
      (.denseLeft, upperRank (b :: ys) (lastKey a xs) - lowerRank (b :: ys) a)
    else if (b :: ys).length = lastKey b ys - b + 1 then
      (.denseRight, upperRank (a :: xs) (lastKey b ys) - lowerRank (a :: xs) b)
    else (.fallback, fallback (a :: xs) (b :: ys))

theorem clipped_dispatch_correct (xs ys : List Nat) (sx : xs.Pairwise (· < ·))
    (sy : ys.Pairwise (· < ·)) : (clippedDispatch xs ys).2 = intersectionCount xs ys := by
  cases xs with
  | nil => simp [clippedDispatch, empty_left]
  | cons a xs =>
    cases ys with
    | nil => simp [clippedDispatch, empty_right]
    | cons b ys =>
      simp only [clippedDispatch]
      split
      · rename_i full
        exact (rank_difference (sy.imp Nat.le_of_lt) _ _).trans
          (density_shortcut _ sx rfl (last_spec a xs) full).symm
      · split
        · rename_i full
          exact ((rank_difference (sx.imp Nat.le_of_lt) _ _).trans
            (density_shortcut _ sy rfl (last_spec b ys) full).symm).trans (symmetric_count sy sx)
        · exact fallback_correct _ _ sx sy

/-- Complete list-level model of the candidate. Input validation and foreign
pointer ownership belong to the caller. The route component is observable. -/
def bracketModel : List Nat → List Nat → Route × Nat
  | [], _ | _, [] => (.empty, 0)
  | a :: xs, b :: ys =>
    let lo := max a b
    let hi := min (lastKey a xs) (lastKey b ys)
    if lo > hi then (.disjoint, 0)
    else clippedDispatch (endpointSlice (a :: xs) lo hi) (endpointSlice (b :: ys) lo hi)

/-- The complete count returned by the dispatch model agrees with the mathematical
set intersection for every pair of strictly increasing inputs, on every route. -/
theorem bracket_correct (xs ys : List Nat) (sx : xs.Pairwise (· < ·))
    (sy : ys.Pairwise (· < ·)) : (bracketModel xs ys).2 = intersectionCount xs ys := by
  cases xs with
  | nil => simp [bracketModel, empty_left]
  | cons a xs =>
    cases ys with
    | nil => simp [bracketModel, empty_right]
    | cons b ys =>
      let lo := max a b
      let hi := min (lastKey a xs) (lastKey b ys)
      have safe : ∀ k ∈ a :: xs, k ∈ b :: ys → lo ≤ k ∧ k ≤ hi := by
        intro k hx hy
        have ha := endpoint_bounds sx rfl (last_spec a xs) k hx
        have hb := endpoint_bounds sy rfl (last_spec b ys) k hy
        exact ⟨Nat.max_le.mpr ⟨ha.1, hb.1⟩, Nat.le_min.mpr ⟨ha.2, hb.2⟩⟩
      have keep := clip_both safe
      simp only [bracketModel]
      split
      · rename_i apart
        have empty : clip (a :: xs) lo hi = [] := by
          apply List.filter_eq_nil_iff.mpr
          intro k _
          change ¬(decide (max a b ≤ k ∧ k ≤ min (lastKey a xs) (lastKey b ys)) = true)
          simp; omega
        rw [← keep, empty, empty_left]
      · rw [endpoint_slice_correct sx, endpoint_slice_correct sy]
        exact (clipped_dispatch_correct _ _ (sx.filter _) (sy.filter _)).trans keep

/-- The widened C++ expression is exact as a UInt64 operation, including when
both extreme UInt32 endpoints enclose all 2^32 keys. -/
theorem widened_capacity (lo hi : UInt32) (ordered : lo.toNat ≤ hi.toNat) :
    (hi.toUInt64 - lo.toUInt64 + 1).toNat = hi.toNat - lo.toNat + 1 := by
  have wideOrder : lo.toUInt64 ≤ hi.toUInt64 := by
    change lo.toUInt64.toNat ≤ hi.toUInt64.toNat
    simpa using ordered
  rw [UInt64.toNat_add, UInt64.toNat_sub_of_le _ _ wideOrder]
  simp only [UInt32.toNat_toUInt64]
  change (hi.toNat - lo.toNat + 1) % 2^64 = _
  apply Nat.mod_eq_of_lt
  exact capacity_fits_uint64 hi.toNat_lt_size

-- Executable route and boundary regressions. The last two tests distinguish
-- lower_bound from upper_bound at the maximum and widening from UInt32 wrap.
example : bracketModel [] [0] = (.empty, 0) := by decide
example : bracketModel [0] [2] = (.disjoint, 0) := by decide
example : bracketModel [0, 4] [2, 3] = (.clippedEmpty, 0) := by decide
example : bracketModel [0, 1, 2] [0, 2] = (.denseLeft, 2) := by decide
example : bracketModel [0, 2] [0, 1, 2] = (.denseRight, 2) := by decide
#guard bracketModel [0, 2, 4] [0, 3, 4] == (.fallback, 2)
example : bracketModel [0, 100] (List.range 19 ++ [100]) = (.fallback, 2) := by decide
example : bracketModel [4294967294, 4294967295] [0, 4294967295] = (.denseLeft, 1) := by decide
example : lowerRank [0, 4, 6] 4 - lowerRank [0, 4, 6] 2 ≠
    (endpointSlice [0, 4, 6] 2 4).length := by decide
example : lowerRank [4294967295] 4294967295 ≠ upperRank [4294967295] 4294967295 := by decide
example : ((4294967295 : UInt32) + 1).toNat ≠ ((4294967295 : UInt32).toUInt64 + 1).toNat := by decide

/-- A valid distinct-u32 operand has at most 2^32 members, hence every returned
cardinality fits the native unsigned 64-bit result. -/
theorem result_fits_uint64 {xs ys : List Nat} (sx : xs.Pairwise (· < ·))
    (sy : ys.Pairwise (· < ·)) (keys32 : ∀ y ∈ ys, y < 2^32) :
    (bracketModel xs ys).2 < 2^64 := by
  rw [bracket_correct _ _ sx sy]
  have cap := length_bound (lo := 0) sy (fun y m => ⟨Nat.zero_le _, keys32 y m⟩)
  have hits := List.length_filter_le (fun k => decide (k ∈ xs)) ys
  unfold intersectionCount
  omega

end BracketCount

#print axioms BracketCount.full_slice
#print axioms BracketCount.dense_iff_between
#print axioms BracketCount.density_shortcut
#print axioms BracketCount.capacity_fits_uint64
#print axioms BracketCount.empty_left
#print axioms BracketCount.empty_right
#print axioms BracketCount.boundsSlice_eq_clip
#print axioms BracketCount.rank_difference
#print axioms BracketCount.symmetric_count
#print axioms BracketCount.clip_both
#print axioms BracketCount.merge_correct
#print axioms BracketCount.gallop_correct
#print axioms BracketCount.fallback_correct
#print axioms BracketCount.endpoint_slice_correct
#print axioms BracketCount.endpoint_slice_length
#print axioms BracketCount.clipped_dispatch_correct
#print axioms BracketCount.bracket_correct
#print axioms BracketCount.widened_capacity
#print axioms BracketCount.result_fits_uint64
