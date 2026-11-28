import Std

/-! Clock Repair. The upper bound is a gap index in [0,n]. Gap zero means
there is no predecessor, and gap n has no next timestamp. Timestamps can repeat.
The observation store is represented by its length and an accessor. Values of
the accessor outside [0,n) do not affect the results. -/

namespace ClockRepair

def Sorted (n : Nat) (atTime : Nat → Int) : Prop :=
  ∀ i j, i ≤ j → j < n → atTime i ≤ atTime j

/-- Every earlier index qualifies by time, and every later index has a future timestamp. -/
def Cut (n : Nat) (atTime : Nat → Int) (q : Int) (b : Nat) : Prop :=
  b ≤ n ∧ ∀ i, i < n → (i < b ↔ atTime i ≤ q)

/-- Two local comparisons suffice to certify a predicted upper bound. -/
def bracket (n : Nat) (atTime : Nat → Int) (q : Int) (b : Nat) : Bool :=
  decide (b ≤ n ∧ (b = 0 ∨ atTime (b - 1) ≤ q) ∧ (b = n ∨ q < atTime b))

theorem bracket_iff {n b : Nat} {atTime : Nat → Int} {q : Int} (hs : Sorted n atTime) :
    bracket n atTime q b = true ↔ Cut n atTime q b := by
  simp only [bracket, decide_eq_true_eq]
  constructor
  · rintro ⟨hb, left, right⟩
    refine ⟨hb, fun i hi => ⟨?_, ?_⟩⟩
    · intro h
      have := hs i (b - 1) (by omega) (by omega)
      omega
    · intro h
      apply Classical.byContradiction
      intro bad
      have := hs b i (by omega) hi
      omega
  · rintro ⟨hb, sides⟩
    refine ⟨hb, ?_, ?_⟩
    · by_cases zero : b = 0
      · exact Or.inl zero
      · exact Or.inr ((sides (b - 1) (by omega)).mp (by omega))
    · by_cases last : b = n
      · exact Or.inl last
      · have h := (sides b (by omega)).mpr
        exact Or.inr (by omega)

theorem cut_unique {n a b : Nat} {atTime : Nat → Int} {q : Int}
    (ha : Cut n atTime q a) (hb : Cut n atTime q b) : a = b := by
  obtain ⟨an, asides⟩ := ha
  obtain ⟨bn, bsides⟩ := hb
  apply Classical.byContradiction
  intro ne
  rcases Nat.lt_or_gt_of_ne ne with h | h
  · have := (asides a (by omega)).mpr ((bsides a (by omega)).mp h)
    omega
  · have := (bsides b (by omega)).mpr ((asides b (by omega)).mp h)
    omega

/-- Right-biased binary upper bound on the half-open source interval [lo,hi). -/
def bisect (atTime : Nat → Int) (q : Int) (lo hi : Nat) : Nat :=
  if lo < hi then
    let mid := lo + (hi - lo) / 2
    if atTime mid ≤ q then bisect atTime q (mid + 1) hi else bisect atTime q lo mid
  else lo
termination_by hi - lo
decreasing_by all_goals omega

theorem bisect_cut {n : Nat} {atTime : Nat → Int} {q : Int} (hs : Sorted n atTime)
    (lo hi : Nat) (bounds : lo ≤ hi ∧ hi ≤ n)
    (left : ∀ i, i < lo → atTime i ≤ q) (right : ∀ i, hi ≤ i → i < n → q < atTime i) :
    Cut n atTime q (bisect atTime q lo hi) := by
  rw [bisect]
  split
  next nonempty =>
    let mid := lo + (hi - lo) / 2
    have mid_bounds : lo ≤ mid ∧ mid < hi := by dsimp [mid]; omega
    change Cut n atTime q (if atTime mid ≤ q then _ else _)
    split
    next past =>
      apply bisect_cut hs (mid + 1) hi (by omega) _ right
      intro i h
      exact Int.le_trans (hs i mid (by omega) (by omega)) past
    next future =>
      apply bisect_cut hs lo mid (by omega) left
      intro i h hi'
      have := hs mid i h hi'
      omega
  next empty =>
    refine ⟨by omega, fun i h => ⟨left i, ?_⟩⟩
    intro eligible
    apply Classical.byContradiction
    intro outside
    have := right i (by omega) h
    omega
termination_by hi - lo
decreasing_by all_goals omega

/-- Convert a predicted source index to an upper bound. Choose repair direction from
the timestamp at the hint. The estimator can supply an arbitrarily poor prediction. -/
def repairedBound (n : Nat) (atTime : Nat → Int) (q : Int) (hint : Nat) : Nat :=
  if n = 0 ∨ q < atTime 0 then 0 else
    let k := min (n - 1) hint
    if bracket n atTime q (k + 1) then k + 1 else
      let neighbor := if q < atTime k then k - 1 else min (n - 1) (k + 1)
      if bracket n atTime q (neighbor + 1) then neighbor + 1 else bisect atTime q 0 n

theorem repair_cut {n : Nat} {atTime : Nat → Int} (hs : Sorted n atTime)
    (q : Int) (hint : Nat) : Cut n atTime q (repairedBound n atTime q hint) := by
  unfold repairedBound
  split
  next early =>
    apply (bracket_iff hs).mp
    simp [bracket]
    omega
  dsimp only
  split
  next h => exact (bracket_iff hs).mp h
  split <;> split
  all_goals first
    | exact (bracket_iff hs).mp ‹_ = true›
    | exact bisect_cut hs 0 n (by omega) (by intro i hi; omega) (by intro i h hi; omega)

/-- The native fallback subtracts one only after rejecting the before-first case. -/
theorem fallback_positive {n : Nat} {atTime : Nat → Int} {q : Int}
    (hs : Sorted n atTime) (nonempty : 0 < n) (firstPast : atTime 0 ≤ q) :
    0 < bisect atTime q 0 n := by
  have cut := bisect_cut (q := q) hs 0 n (by omega) (by intro i hi; omega)
    (by intro i h hi; omega)
  exact (cut.2 0 nonempty).mpr firstPast

/-- Apply inclusive age tolerance after locating the latest predecessor. -/
def result (atTime : Nat → Int) (q tolerance : Int) (b : Nat) : Int :=
  if b = 0 then -1 else if q - atTime (b - 1) ≤ tolerance then ((b - 1 : Nat) : Int) else -1

def Eligible (n : Nat) (atTime : Nat → Int) (q tolerance : Int) (i : Nat) : Prop :=
  i < n ∧ atTime i ≤ q ∧ q - atTime i ≤ tolerance

def Answer (n : Nat) (atTime : Nat → Int) (q tolerance output : Int) : Prop :=
  (output = -1 ∧ ∀ i, ¬Eligible n atTime q tolerance i) ∨
    ∃ j : Nat, output = (j : Int) ∧ Eligible n atTime q tolerance j ∧
      ∀ i, Eligible n atTime q tolerance i → i ≤ j

theorem result_correct {n b : Nat} {atTime : Nat → Int} {q tolerance : Int}
    (hs : Sorted n atTime) (hb : Cut n atTime q b) :
    Answer n atTime q tolerance (result atTime q tolerance b) := by
  obtain ⟨bound, sides⟩ := hb
  by_cases empty : b = 0
  · refine Or.inl ⟨by simp [result, empty], ?_⟩
    rintro i ⟨hi, past, _⟩
    have := (sides i hi).mpr past
    omega
  · have inside : b - 1 < n := by omega
    have past := (sides (b - 1) inside).mp (by omega)
    by_cases fresh : q - atTime (b - 1) ≤ tolerance
    · refine Or.inr ⟨b - 1, by simp [result, empty, fresh], ⟨inside, past, fresh⟩, ?_⟩
      rintro i ⟨hi, ih, _⟩
      have := (sides i hi).mpr ih
      omega
    · refine Or.inl ⟨by simp [result, empty, fresh], ?_⟩
      rintro i ⟨hi, ih, age⟩
      have := (sides i hi).mpr ih
      have := hs i (b - 1) (by omega) inside
      omega

theorem clock_correct {n : Nat} {atTime : Nat → Int} (hs : Sorted n atTime)
    (q tolerance : Int) (hint : Nat) :
    Answer n atTime q tolerance (result atTime q tolerance (repairedBound n atTime q hint)) :=
  result_correct hs (repair_cut hs q hint)

/-- Reuse the same cut throughout a nondecreasing query run before its next timestamp. -/
theorem reuse_cut {n b : Nat} {atTime : Nat → Int} {q later : Int}
    (hs : Sorted n atTime) (hb : Cut n atTime q b)
    (inOrder : q ≤ later) (beforeNext : b = n ∨ later < atTime b) :
    Cut n atTime later b := by
  have ⟨bound, left, _⟩ := of_decide_eq_true ((bracket_iff hs).mpr hb)
  apply (bracket_iff hs).mp
  apply decide_eq_true
  exact ⟨bound, left.imp_right (fun h => Int.le_trans h inOrder), beforeNext⟩

theorem run_answer {n b : Nat} {atTime : Nat → Int} {q later : Int}
    (hs : Sorted n atTime) (hb : Cut n atTime q b) (inOrder : q ≤ later)
    (beforeNext : b = n ∨ later < atTime b) (tolerance : Int) :
    Answer n atTime later tolerance (result atTime later tolerance b) :=
  result_correct hs (reuse_cut hs hb inOrder beforeNext)

/-- Once a reused predecessor expires, every later query in its run is also stale. -/
theorem expired_tail {atTime : Nat → Int} {q later tolerance : Int} {b : Nat}
    (inOrder : q ≤ later) (expired : tolerance < q - atTime (b - 1)) :
    result atTime later tolerance b = -1 := by
  have stale : ¬ later - atTime (b - 1) ≤ tolerance := by omega
  simp [result, stale]

/-- The native emitter writes the index for the fresh prefix, then fills the stale
suffix with -1. Its caller has already established the run's right-exclusive bound. -/
def emit (observed : Int) (k : Nat) (tolerance : Int) : List Int → List Int
  | [] => []
  | q :: tail =>
    if q - observed ≤ tolerance then (k : Int) :: emit observed k tolerance tail
    else List.replicate (tail.length + 1) (-1)

theorem emit_eq_pointwise (atTime : Nat → Int) (k : Nat) (tolerance : Int)
    (queries : List Int) (order : queries.Pairwise (· ≤ ·)) :
    emit (atTime k) k tolerance queries =
      queries.map (fun q => result atTime q tolerance (k + 1)) := by
  induction queries with
  | nil => rfl
  | cons q tail ih =>
    obtain ⟨firstLe, sortedTail⟩ := List.pairwise_cons.mp order
    by_cases fresh : q - atTime k ≤ tolerance
    · simp [emit, result, fresh, ih sortedTail]
    · have stale : ∀ later ∈ tail, result atTime later tolerance (k + 1) = -1 := by
        intro later member
        apply expired_tail (firstLe later member)
        simpa using Int.lt_of_not_ge fresh
      have allMissing : tail.map (fun later => result atTime later tolerance (k + 1)) =
          List.replicate tail.length (-1) := by
        apply List.ext_getElem
        · simp
        · intro i hi hrep
          simp only [List.getElem_map, List.getElem_replicate]
          exact stale _ (List.getElem_mem _)
      rw [List.map_cons, allMissing]
      simp [emit, fresh, List.replicate_succ, result]

/-- The machine-word subtraction is exact as an unsigned age once signed order is known. -/
theorem unsigned_age (p q : BitVec 64) (past : p.toInt ≤ q.toInt) :
    ((q - p).toNat : Int) = q.toInt - p.toInt := by
  have hp := p.isLt
  have hq := q.isLt
  simp only [BitVec.toInt_eq_toNat_cond, BitVec.toNat_sub] at *
  split at past <;> split at past <;> (repeat' split) <;> omega

/-- Executable examples use list-backed random access. -/
def lookup (times : List Int) (q tolerance : Int) (hint : Nat) : Int :=
  let atTime := fun i => times[i]?.getD 0
  result atTime q tolerance (repairedBound times.length atTime q hint)

example : lookup [] 0 3600 9 = -1 := by decide
example : lookup [600, 660] 645 60 1 = 0 := by decide
example : lookup [600, 660] 725 60 1 = -1 := by decide
example : lookup [4, 4, 4, 4, 4, 4, 9] 4 0 0 = 5 := by decide +kernel
example : lookup [4, 4, 4, 4, 4, 4, 9] 3 0 200 = -1 := by decide +kernel
example : lookup [0, 10, 10] 13 3 100 = 2 := by decide
example : lookup [0, 10, 10] 14 3 100 = -1 := by decide
example : lookup [-9223372036854775808] 9223372036854775807 9223372036854775807 0 = -1 := by decide
example : ((9223372036854775807#64 - 9223372036854775808#64).toInt) = -1 := by decide

end ClockRepair

#print axioms ClockRepair.bracket_iff
#print axioms ClockRepair.repair_cut
#print axioms ClockRepair.clock_correct
#print axioms ClockRepair.run_answer
#print axioms ClockRepair.emit_eq_pointwise
#print axioms ClockRepair.unsigned_age
