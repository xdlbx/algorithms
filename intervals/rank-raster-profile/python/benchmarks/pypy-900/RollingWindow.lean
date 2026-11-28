import Std

/-! One-tick sliding windows, counted with multiplicity. Coordinates and starts are
integers, so a window may start before the first tick or before zero. The result
values remain natural numbers. No assumption about input order is needed. -/
namespace RollingWindow

def occupancy (xs : List Int) (left width : Int) : Nat :=
  xs.countP fun x => decide (left ≤ x ∧ x < left + width)

def frequency (xs : List Int) (t : Int) : Nat :=
  xs.countP fun x => decide (x = t)

private theorem single_tick (x a w : Int) (hw : 0 < w) :
    ((if a + 1 ≤ x ∧ x < a + 1 + w then 1 else 0) : Nat) +
      (if x = a then 1 else 0) =
    (if a ≤ x ∧ x < a + w then 1 else 0) + (if x = a + w then 1 else 0) := by
  split <;> split <;> split <;> split <;> omega

/-- The outgoing copies and the next load together exactly account for the old
load and the incoming copies. This identity avoids truncated subtraction. -/
theorem window_balance (xs : List Int) (a w : Int) (hw : 0 < w) :
    occupancy xs (a + 1) w + frequency xs a =
    occupancy xs a w + frequency xs (a + w) := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    have h := single_tick x a w hw
    simp only [occupancy, frequency, List.countP_cons, decide_eq_true_eq] at ih ⊢
    omega

theorem window_step (xs : List Int) (a w : Int) (hw : 0 < w) :
    occupancy xs a w + frequency xs (a + w) - frequency xs a =
    occupancy xs (a + 1) w := by
  have h := window_balance xs a w hw
  omega

/-- After k updates, the window starts at origin + k. The input to the scan is
the point-frequency table, not access to the direct window counts. -/
def rolling (freq : Int → Nat) (origin width : Int) (initial : Nat) : Nat → Nat
  | 0 => initial
  | k + 1 => rolling freq origin width initial k +
      freq (origin + k + width) - freq (origin + k)

theorem rolling_exact (xs : List Int) (origin w : Int) (hw : 0 < w) (k : Nat) :
    rolling (frequency xs) origin w (occupancy xs origin w) k =
    occupancy xs (origin + k) w := by
  induction k with
  | zero => simp [rolling]
  | succ k ih =>
    rw [rolling, ih, window_step xs _ w hw]
    congr 1
    omega

/-- The padded comparator initializes the window [base-w,base) to zero. -/
theorem empty_before (xs : List Int) (base w : Int) (hbase : ∀ x ∈ xs, base ≤ x) :
    occupancy xs (base - w) w = 0 := by
  apply List.countP_eq_zero.mpr
  intro x hx hit
  have upper := (of_decide_eq_true hit).2
  have lower := hbase x hx
  omega

/-- Each (row, column) update records the new load. This is the k = row*w+p+1
entry of the scan, since k = 0 precedes the first update. -/
def phasePeak (load : Nat → Nat) (w rows p : Nat) : Nat :=
  ((List.range rows).map fun j => load (j*w + p + 1)).foldr max 0

def phaseHistogram (load : Nat → Nat) (w rows height : Nat) : Nat :=
  ((List.range w).map fun p => phasePeak load w rows p).count height

theorem padded_scan_exact (xs : List Int) (base : Int) (w : Nat) (hw : 0 < w)
    (hbase : ∀ x ∈ xs, base ≤ x) :
    rolling (frequency xs) (base - w) w 0 =
    fun k : Nat => occupancy xs (base - w + k) w := by
  funext k
  have h := rolling_exact xs (base - w) w (by omega) k
  rw [empty_before xs base w hbase] at h
  exact h

theorem phase_peak_exact (xs : List Int) (base : Int) (w rows p : Nat) (hw : 0 < w)
    (hbase : ∀ x ∈ xs, base ≤ x) :
    phasePeak (rolling (frequency xs) (base - w) w 0) w rows p =
    phasePeak (fun k : Nat => occupancy xs (base - w + k) w) w rows p := by
  rw [padded_scan_exact xs base w hw hbase]

theorem phase_histogram_exact (xs : List Int) (base : Int) (w rows height : Nat)
    (hw : 0 < w) (hbase : ∀ x ∈ xs, base ≤ x) :
    phaseHistogram (rolling (frequency xs) (base - w) w 0) w rows height =
    phaseHistogram (fun k : Nat => occupancy xs (base - w + k) w) w rows height := by
  rw [padded_scan_exact xs base w hw hbase]

/-- The left endpoint of the bin visited at row j and column p after its update.
For positive width, consecutive integer rows partition the line at fixed p. -/
def binStart (base : Int) (w p : Nat) (j : Int) : Int :=
  base - w + j*w + p + 1

theorem outside_rows (xs : List Int) (base : Int) (w rows p : Nat) (hp : p < w)
    (support : ∀ x ∈ xs, base ≤ x ∧ x ≤ base + (rows : Int)*w - w)
    (j : Int) (outside : j < 0 ∨ (rows : Int) ≤ j) :
    occupancy xs (binStart base w p j) w = 0 := by
  apply List.countP_eq_zero.mpr
  intro x hx hit
  have h := of_decide_eq_true hit
  change binStart base w p j ≤ x ∧ x < binStart base w p j + w at h
  have bounds := support x hx
  unfold binStart at h
  rcases outside with hj | hj
  · have hm := Int.mul_le_mul_of_nonneg_right (show j ≤ -1 by omega)
      (show (0 : Int) ≤ w by omega)
    simp at hm
    omega
  · have hm := Int.mul_le_mul_of_nonneg_right hj (show (0 : Int) ≤ w by omega)
    omega

private theorem fold_max_le (ys : List Nat) (cap : Nat) :
    ys.foldr max 0 ≤ cap ↔ ∀ y ∈ ys, y ≤ cap := by
  induction ys with
  | nil => simp
  | cons y ys ih => simp [Nat.max_le, ih]

/-- With a covering row count, a rolling column peak is at most cap exactly
when every bin of that phase on the entire integer line meets cap. -/
theorem peak_le_iff_all_bins (xs : List Int) (base : Int) (w rows p cap : Nat)
    (hp : p < w) (support : ∀ x ∈ xs, base ≤ x ∧ x ≤ base + (rows : Int)*w - w) :
    phasePeak (rolling (frequency xs) (base - w) w 0) w rows p ≤ cap ↔
    ∀ j : Int, occupancy xs (binStart base w p j) w ≤ cap := by
  rw [phase_peak_exact xs base w rows p (by omega) (fun x hx => (support x hx).1)]
  simp only [phasePeak, fold_max_le, List.forall_mem_map, List.mem_range]
  constructor
  · intro h j
    by_cases hj : 0 ≤ j ∧ j < rows
    · have seen := h j.toNat (by omega)
      simpa [binStart, Int.natCast_add, Int.natCast_mul, Int.toNat_of_nonneg hj.1,
        Int.add_assoc] using seen
    · rw [outside_rows xs base w rows p hp support j (by omega)]
      exact Nat.zero_le _
  · intro h j _
    simpa [binStart, Int.natCast_add, Int.natCast_mul, Int.add_assoc] using h (j : Int)

/-- The comparator’s row formula provides the support bound above for any event
at most span ticks beyond base. -/
theorem allocated_rows_cover (span w : Nat) (hw : 0 < w) :
    (span : Int) ≤ ((span / w + 2 : Nat) : Int)*w - w := by
  have h : span < (span / w + 1)*w :=
    (Nat.div_lt_iff_lt_mul hw).mp (Nat.lt_succ_self _)
  have hi : (span : Int) < (((span / w : Nat) : Int) + 1)*w := by exact_mod_cast h
  simp only [Int.natCast_add, Int.cast_ofNat_Int, Int.add_mul, Int.one_mul] at *
  omega

end RollingWindow

#print axioms RollingWindow.window_balance
#print axioms RollingWindow.window_step
#print axioms RollingWindow.rolling_exact
#print axioms RollingWindow.padded_scan_exact
#print axioms RollingWindow.phase_peak_exact
#print axioms RollingWindow.phase_histogram_exact

#print axioms RollingWindow.peak_le_iff_all_bins
#print axioms RollingWindow.allocated_rows_cover
