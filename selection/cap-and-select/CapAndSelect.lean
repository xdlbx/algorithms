import Std

/-!
Exact selection of observed counts. The theorem covers all natural-number values
and therefore all uint32 inputs. An inclusive cap of 255 gives 256 exact bins.
The definitions model frequency counts and exact tail selection. Arrays, counter
width, allocation, and the cost of constructing the histogram are implementation
details outside the theorem.
-/
namespace CapAndSelect

/-- The specification for a histogram cell is its input multiplicity. -/
def bins (xs : List Nat) (width : Nat) : List (Nat × Nat) :=
  (List.range width).map fun v => (v, xs.count v)

/-- Expansion occurs only in the proof. -/
private def expand (bs : List (Nat × Nat)) : List Nat :=
  bs.flatMap fun (v, count) => List.replicate count v

private theorem expand_succ (xs : List Nat) (w : Nat) :
    expand (bins xs (w + 1)) = expand (bins xs w) ++ List.replicate (xs.count w) w := by
  simp [bins, expand, List.range_succ]

private theorem expand_count (xs : List Nat) (w v : Nat) :
    (expand (bins xs w)).count v = if v < w then xs.count v else 0 := by
  induction w with
  | zero => simp [expand, bins]
  | succ w ih =>
    rw [expand_succ, List.count_append, ih, List.count_replicate]
    by_cases h : v = w
    · subst v
      simp
    · have h' : w ≠ v := Ne.symm h
      by_cases hv : v < w
      · have hs : v < w + 1 := by omega
        simp [h', hv, hs]
      · have hs : ¬ v < w + 1 := by omega
        simp [h', hv, hs]

private theorem expand_mem_lt {xs : List Nat} {w v : Nat} (h : v ∈ expand (bins xs w)) :
    v < w := by
  by_cases hv : v < w
  · exact hv
  · exact False.elim ((List.count_eq_zero.mp (by simp [expand_count, hv])) h)

private theorem expand_sorted (xs : List Nat) (w : Nat) :
    (expand (bins xs w)).Pairwise (· ≤ ·) := by
  induction w with
  | zero => simp [expand, bins]
  | succ w ih =>
    rw [expand_succ, List.pairwise_append]
    refine ⟨ih, by simp, ?_⟩
    intro a ha b hb
    have hab := expand_mem_lt ha
    have hv := (List.mem_replicate.mp hb).2
    omega

private def low (xs : List Nat) (width : Nat) := xs.filter (· < width)
private def high (xs : List Nat) (width : Nat) := xs.filter (fun x => !(x < width))

private theorem expand_perm_low (xs : List Nat) (w : Nat) :
    (expand (bins xs w)).Perm (low xs w) := by
  apply List.perm_iff_count.mpr
  intro v
  rw [expand_count]
  by_cases hv : v < w
  · simp [hv, low]
  · have hn : v ∉ low xs w := by simp [low, hv]
    simp [hv, List.count_eq_zero_of_not_mem hn]

private theorem sort_pairwise (xs : List Nat) : xs.mergeSort.Pairwise (· ≤ ·) := by
  apply List.Pairwise.imp (R := fun a b : Nat => decide (a ≤ b) = true)
            (fun h => of_decide_eq_true h)
  apply List.pairwise_mergeSort
  · intro a b c hab hbc
    simpa using Nat.le_trans (of_decide_eq_true hab) (of_decide_eq_true hbc)
  · intro a b
    simpa using (Nat.le_total a b)

private theorem sorted_decomposition (xs : List Nat) (w : Nat) :
    expand (bins xs w) ++ (high xs w).mergeSort = xs.mergeSort := by
  apply List.Perm.eq_of_pairwise (le := Nat.le) (fun _ _ _ _ => Nat.le_antisymm)
  · rw [List.pairwise_append]
    refine ⟨expand_sorted xs w, sort_pairwise _, ?_⟩
    intro a ha b hb
    have h₁ := expand_mem_lt ha
    have h₂ : ¬ b < w := by
      simpa [high] using (List.mem_filter.mp (List.mem_mergeSort.mp hb)).2
    exact Nat.le_trans (Nat.le_of_lt h₁) (Nat.le_of_not_lt h₂)
  · exact sort_pairwise _
  · exact (((expand_perm_low xs w).append (List.mergeSort_perm _ _)).trans
      (List.filter_append_perm (· < w) xs)).trans (List.mergeSort_perm xs _).symm

/-- Subtract each whole bin until its half-open rank interval contains the query. -/
def lookup : List (Nat × Nat) → Nat → Option Nat
  | [], _ => none
  | (v, count) :: rest, rank =>
    if rank < count then some v else lookup rest (rank - count)

private theorem lookup_exact (bs : List (Nat × Nat)) (rank : Nat) :
    lookup bs rank = (expand bs)[rank]? := by
  induction bs generalizing rank with
  | nil => simp [lookup, expand]
  | cons b bs ih =>
    obtain ⟨v, c⟩ := b
    change (if rank < c then some v else lookup bs (rank - c)) =
      (List.replicate c v ++ expand bs)[rank]?
    rw [List.getElem?_append]
    by_cases h : rank < c <;> simp [h, ih]

/-- The number of input values in exact bins. -/
def mass (bs : List (Nat × Nat)) := (bs.map Prod.snd).sum

private theorem mass_exact (bs : List (Nat × Nat)) : mass bs = (expand bs).length := by
  induction bs with
  | nil => rfl
  | cons b bs ih =>
    obtain ⟨v, c⟩ := b
    change c + mass bs = (List.replicate c v ++ expand bs).length
    rw [ih, List.length_append, List.length_replicate]

theorem mass_counts_low (xs : List Nat) (cap : Nat) :
    mass (bins xs (cap+1)) = (xs.filter (· ≤ cap)).length := by
  rw [mass_exact, (expand_perm_low xs (cap+1)).length_eq]
  simp [low, Nat.lt_succ_iff]

/-- Native code increments bin min(value, spill) in each lane. -/
def clippedCell (xs : List Nat) (spill bucket : Nat) :=
  (xs.map (fun v => min v spill)).count bucket

private theorem clipped_append (a b : List Nat) (s k : Nat) :
    clippedCell (a ++ b) s k = clippedCell a s k + clippedCell b s k := by
  simp [clippedCell]

/-- Regrouping any lanes that collectively contain every occurrence once
    preserves every cell, including the spill cell. -/
theorem merge_lanes (xs : List Nat) (lanes : List (List Nat)) (s k : Nat)
    (partition : lanes.flatten.Perm xs) :
    (lanes.map (fun lane => clippedCell lane s k)).sum = clippedCell xs s k := by
  have hf : (lanes.map (fun lane => clippedCell lane s k)).sum =
      clippedCell lanes.flatten s k := by
    clear partition
    induction lanes with
    | nil => simp [clippedCell]
    | cons lane rest ih => simp [ih, clipped_append]
  exact hf.trans ((partition.map (fun v => min v s)).count_eq k)

theorem clipped_exact_bin (xs : List Nat) (s k : Nat) (hk : k < s) :
    clippedCell xs s k = xs.count k := by
  induction xs with
  | nil => rfl
  | cons v rest ih =>
    change List.count k (min v s :: _) = _
    rw [List.count_cons, List.count_cons]
    change clippedCell rest s k + _ = _
    rw [ih]
    by_cases hv : v ≤ s
    · simp [Nat.min_eq_left hv]
    · have hvs : s ≤ v := by omega
      have hsk : s ≠ k := by omega
      have hvk : v ≠ k := by omega
      simp [Nat.min_eq_right hvs, hsk, hvk]

theorem clipped_spill (xs : List Nat) (s : Nat) :
    clippedCell xs s s = (high xs s).length := by
  induction xs with
  | nil => rfl
  | cons v rest ih =>
    change List.count s (min v s :: _) = _
    rw [List.count_cons]
    change clippedCell rest s s + _ = _
    rw [ih]
    by_cases hv : v < s
    · have hne : v ≠ s := by omega
      simp [high, hv, Nat.min_eq_left (Nat.le_of_lt hv), hne]
    · simp [high, hv, Nat.min_eq_right (Nat.le_of_not_lt hv)]

theorem first_tail_from_spill (xs : List Nat) (cap : Nat) :
    xs.length - clippedCell xs (cap + 1) (cap + 1) = mass (bins xs (cap+1)) := by
  have h := congrArg List.length (sorted_decomposition xs (cap+1))
  simp only [List.length_append, List.length_mergeSort] at h
  rw [clipped_spill, mass_exact]
  omega

/-- Saturating each input at the largest histogram symbol merges two disjoint
    groups: exact matches at the cap and strictly larger input values. -/
theorem saturated_top_partition (xs : List Nat) (cap : Nat) :
    clippedCell xs cap cap = xs.count cap + (high xs (cap+1)).length := by
  rw [clipped_spill]
  induction xs with
  | nil => rfl
  | cons v rest ih =>
    rcases Nat.lt_trichotomy v cap with h | rfl | h
    · have h' : v < cap + 1 := by omega
      simpa [high, List.count_cons, h, h', Nat.ne_of_lt h] using ih
    · simp [high] at ih ⊢
      omega
    · have h₁ : ¬ v < cap := by omega
      have h₂ : ¬ v < cap + 1 := by omega
      have h₃ : v ≠ cap := by omega
      simp [high] at ih
      simp [high, h₁, h₂, h₃]
      omega

/-- The byte adapter uses cap 255, subtracting its separately counted wide
    inputs only from the last of the 256 upstream histogram cells. -/
def correctedBins (xs : List Nat) (cap : Nat) : List (Nat × Nat) :=
  let overflow := (high xs (cap+1)).length
  (List.range (cap+1)).map fun k =>
    (k, if k = cap then clippedCell xs cap k - overflow else clippedCell xs cap k)

theorem corrected_bins_exact (xs : List Nat) (cap : Nat) :
    correctedBins xs cap = bins xs (cap+1) := by
  unfold correctedBins bins
  apply List.map_congr_left
  intro k hk
  have hk' := List.mem_range.mp hk
  by_cases he : k = cap
  · subst k
    simp [saturated_top_partition]
  · have hlt : k < cap := by omega
    simp [he, clipped_exact_bin xs cap k hlt]

/-- Tail sorting supplies an exact oracle for partition/selection at the adjusted rank. -/
def select (xs : List Nat) (cap rank : Nat) : Option Nat :=
  let bs := bins xs (cap+1)
  if rank < mass bs then lookup bs rank
  else (high xs (cap+1)).mergeSort[rank - mass bs]?

theorem select_exact (xs : List Nat) (cap rank : Nat) :
    select xs cap rank = xs.mergeSort[rank]? := by
  simp only [select]
  rw [← sorted_decomposition xs (cap+1), List.getElem?_append, mass_exact, lookup_exact]

/-- Feeding a saturated and corrected histogram to the rank selector recovers
    the full-sort order statistic, including queries in the original wide tail. -/
theorem corrected_select_exact (xs : List Nat) (cap rank : Nat) :
    (let bs := correctedBins xs cap
     if rank < mass bs then lookup bs rank
     else (high xs (cap+1)).mergeSort[rank - mass bs]?) = xs.mergeSort[rank]? := by
  simpa only [select, corrected_bins_exact] using select_exact xs cap rank

theorem all_low (xs ranks : List Nat) (cap : Nat)
    (h : ∀ r ∈ ranks, r < mass (bins xs (cap+1))) :
    ranks.map (select xs cap) = ranks.map (lookup (bins xs (cap+1))) := by
  apply List.map_congr_left
  intro r hr
  simp [select, h r hr]

theorem tail_adjustment (xs : List Nat) (cap rank : Nat)
    (h : mass (bins xs (cap+1)) ≤ rank) :
    xs.mergeSort[rank]? = (high xs (cap+1)).mergeSort[rank - mass (bins xs (cap+1))]? := by
  rw [← select_exact xs cap rank]
  simp [select, Nat.not_lt.mpr h]

/-- The branch guard is necessary and sufficient to return an actual low value.
    For an out-of-range query the existential is false. -/
theorem low_iff (xs : List Nat) (cap rank : Nat) :
    rank < mass (bins xs (cap+1)) ↔ ∃ v ≤ cap, xs.mergeSort[rank]? = some v := by
  rw [mass_exact, ← sorted_decomposition xs (cap+1), List.getElem?_append]
  split
  next h =>
    constructor
    · intro _
      have hv := expand_mem_lt (List.getElem_mem h)
      exact ⟨_, by omega, List.getElem?_eq_getElem h⟩
    · exact fun _ => h
  next h =>
    constructor
    · exact fun hr => False.elim (h hr)
    · rintro ⟨v, hv, he⟩
      have hm := List.mem_mergeSort.mp (List.mem_of_getElem? he)
      have hhigh : ¬ v < cap + 1 := by simpa [high] using (List.mem_filter.mp hm).2
      omega

theorem adjusted_rank_valid (xs : List Nat) (cap rank : Nat)
    (valid : rank < xs.length) (over : mass (bins xs (cap+1)) ≤ rank) :
    rank - mass (bins xs (cap+1)) < (high xs (cap+1)).length := by
  have h := congrArg List.length (sorted_decomposition xs (cap+1))
  simp only [List.length_append, List.length_mergeSort] at h
  rw [mass_exact] at over ⊢
  omega

/-- The four ranks use integer arithmetic throughout. -/
def ranks (n : Nat) :=
  let m := n - 1
  [m * 500 / 1000, m * 900 / 1000, m * 990 / 1000, m * 999 / 1000]

theorem ranks_valid {n : Nat} (hn : 0 < n) : ∀ r ∈ ranks n, r < n := by
  intro r hr
  simp [ranks] at hr
  omega

/-- The largest of the four queries decides whether the shared tail pass is needed. -/
theorem all_four_low_iff (n lowCount : Nat) :
    (∀ r ∈ ranks n, r < lowCount) ↔ (n - 1) * 999 / 1000 < lowCount := by
  constructor
  · exact fun h => h _ (by simp [ranks])
  · intro h r hr
    simp [ranks] at hr
    omega

theorem four_exact (xs : List Nat) (cap : Nat) :
    (ranks xs.length).map (select xs cap) =
      (ranks xs.length).map (fun r => xs.mergeSort[r]?) := by
  apply List.map_congr_left
  intro r _
  exact select_exact xs cap r

theorem empty_input (cap : Nat) : (ranks 0).map (select [] cap) = [none, none, none, none] := by
  simp [ranks, select_exact]

/- At the first tail rank, using ≤ instead of < picks an exhausted histogram.
    Subtracting one extra from the next tail rank silently returns the wrong value. -/
set_option maxRecDepth 8192 in
set_option maxHeartbeats 1000000 in
example :
    let xs := [255, 900, 255, 256]
    let bs := bins xs 256
    mass bs = 2 ∧ lookup bs 2 = none ∧ select xs 255 2 = some 256 ∧
      select xs 255 3 = some 900 ∧ (high xs 256).mergeSort[3 - mass bs - 1]? = some 256 := by
  cbv

/-- A mixed top cell exposes both errors: leaving it saturated counts two
    exact matches; subtracting everything at or above the cap counts zero. -/
example :
    let xs := [255, 256]
    clippedCell xs 255 255 = 2 ∧ xs.count 255 = 1 ∧
      clippedCell xs 255 255 - (high xs 256).length = 1 ∧
      clippedCell xs 255 255 - (high xs 255).length = 0 := by decide

#print axioms merge_lanes
#print axioms clipped_exact_bin
#print axioms clipped_spill
#print axioms saturated_top_partition
#print axioms corrected_bins_exact
#print axioms corrected_select_exact
#print axioms first_tail_from_spill
#print axioms low_iff
#print axioms adjusted_rank_valid
#print axioms all_four_low_iff
#print axioms select_exact
#print axioms mass_counts_low
#print axioms all_low
#print axioms tail_adjustment
#print axioms four_exact
#print axioms empty_input
end CapAndSelect
