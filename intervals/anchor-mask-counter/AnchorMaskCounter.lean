import Std

/-! Standalone verification of Anchor Mask Counter with Lean 4.36.0.
The PhaseWindow namespace reproduces the companion Phase Window Counter
reference from intervals/phase-window-counter/PhaseWindowCounter.lean, used here
for the sorted-exclusion fallback and the independent occupancy specification.
The new executable and theorems are in namespace AnchorMask below. -/


-- Sweep


/-! Counting the complement of an interval union. The executable sweep never
constructs the discrete range being counted. All interval endpoints are half-open. -/
namespace PhaseWindow

abbrev Interval := Nat × Nat

def avoids (xs : List Interval) (p : Nat) : Bool :=
  xs.all (fun x => decide (¬ (x.1 ≤ p ∧ p < x.2)))

@[simp] theorem avoids_cons (x : Interval) (xs : List Interval) (p : Nat) :
    avoids (x::xs) p = true ↔ ¬ (x.1 ≤ p ∧ p < x.2) ∧ avoids xs p = true := by
  simp only [avoids,List.all_cons,Bool.and_eq_true,decide_eq_true_eq]

def interval (a b : Nat) := List.range' a (b-a)

theorem interval_mem {a b x : Nat} : x ∈ interval a b ↔ a ≤ x ∧ x < b := by
  simp only [interval,List.mem_range'_1]; omega

theorem interval_split {a b c : Nat} (hab : a ≤ b) (hbc : b ≤ c) :
    interval a c = interval a b ++ interval b c := by
  unfold interval
  have eq := List.range'_append_1 (s := a) (m := b-a) (n := c-b)
  simpa [show a+(b-a)=b by omega, show b-a+(c-b)=c-a by omega] using eq.symm

def gaps (cur stop : Nat) : List Interval → Nat
  | [] => stop - cur
  | r :: rest =>
    let first := min stop (max cur r.1)
    let next := min stop (max first r.2)
    (first-cur) + gaps next stop rest

theorem gaps_spec (rs : List Interval) (cur stop : Nat) (hs : cur ≤ stop)
    (sorted : rs.Pairwise (fun x y => x.1 ≤ y.1)) :
    gaps cur stop rs = (interval cur stop).countP (avoids rs) := by
  induction rs generalizing cur with
  | nil => change stop-cur = (List.range' cur (stop-cur)).countP (fun _ => true); simp
  | cons r rs ih =>
    let first := min stop (max cur r.1)
    let next := min stop (max first r.2)
    have fb : cur ≤ first ∧ first ≤ next ∧ next ≤ stop := by dsimp [first,next]; omega
    have sr := List.pairwise_cons.mp sorted
    change (first-cur)+gaps next stop rs = _
    rw [ih next fb.2.2 sr.2,interval_split fb.1 (Nat.le_trans fb.2.1 fb.2.2),
      interval_split fb.2.1 fb.2.2,List.countP_append,List.countP_append]
    have h1 : (interval cur first).countP (avoids (r::rs)) = first-cur := by
      rw [← show (interval cur first).length = first-cur by simp [interval],List.countP_eq_length]
      intro p hp
      have h := interval_mem.mp hp
      have pre : p < r.1 := by dsimp [first] at h; omega
      apply (avoids_cons _ _ _).mpr
      refine ⟨by omega, List.all_eq_true.mpr ?_⟩
      intro t ht
      have := sr.1 t ht
      simp; omega
    have h2 : (interval first next).countP (avoids (r::rs)) = 0 := by
      apply List.countP_eq_zero.mpr
      intro p hp h
      have range := interval_mem.mp hp
      have bad := ((avoids_cons _ _ _).mp h).1
      dsimp [first,next] at range
      omega
    have h3 : (interval next stop).countP (avoids (r::rs)) =
        (interval next stop).countP (avoids rs) := by
      apply List.countP_congr
      intro p hp
      have h := interval_mem.mp hp
      have after : r.2 ≤ p := by dsimp [next] at h; omega
      rw [avoids_cons]; simp [show ¬p<r.2 by omega]
    rw [h1,h2,h3,Nat.zero_add]

/-- Sort the exclusions by lower endpoint, then count the uncovered integers. -/
def uncovered (a b : Nat) (holes : List Interval) : Nat :=
  gaps a (max a b) (holes.mergeSort (fun x y => decide (x.1 ≤ y.1)))

theorem uncovered_spec (a b : Nat) (holes : List Interval) :
    uncovered a b holes = (interval a b).countP (avoids holes) := by
  let cmp := fun x y : Interval => decide (x.1 ≤ y.1)
  have sorted := List.pairwise_mergeSort (le := cmp) (by intro x y z; simp [cmp]; omega)
    (by intro x y; simp [cmp]; omega) holes
  have sr : (holes.mergeSort cmp).Pairwise (fun x y => x.1 ≤ y.1) := by simpa [cmp] using sorted
  have e : interval a (max a b) = interval a b := by simp only [interval]; congr 1; omega
  rw [uncovered, gaps_spec _ _ _ (Nat.le_max_left ..) sr,e]
  apply List.countP_congr
  intro p hp
  simp only [avoids,List.all_eq_true,decide_eq_true_eq]
  exact ⟨fun h t ht => h t ((List.mergeSort_perm holes cmp).mem_iff.mpr ht),
    fun h t ht => h t ((List.mergeSort_perm holes cmp).mem_iff.mp ht)⟩

end PhaseWindow


-- PhaseGeometry


/-! Residue geometry of grid boundaries. Phase p means all boundaries having
remainder p modulo the positive grid width w. -/
namespace PhaseWindow

inductive Arc where
  | all
  | empty
  | inside (first stop : Nat)
  | outside (first stop : Nat)
  deriving Repr, DecidableEq

def Arc.accept (a : Arc) (p : Nat) : Bool :=
  match a with
  | .all => true
  | .empty => false
  | .inside l r => decide (l ≤ p ∧ p < r)
  | .outside l r => decide (¬(l ≤ p ∧ p < r))

def classify (w x y : Nat) : Arc :=
  let d := y-x
  let a := x%w
  if d = 0 then .empty
  else if w ≤ d then .all
  else if a+d < w then .inside (a+1) (a+d+1)
  else .outside (a+d-w+1) (a+1)

def distance (w p x : Nat) : Nat :=
  if x%w < p then p-x%w else w+p-x%w

theorem classify_spec (w p x y : Nat) (hw : 0<w) (hp : p<w) :
    (classify w x y).accept p = true ↔ distance w p x ≤ y-x := by
  have ha := Nat.mod_lt x hw
  by_cases zero : y-x = 0 <;> by_cases long : w ≤ y-x <;>
    by_cases wrap : x%w + (y-x) < w <;> by_cases phase : x%w < p <;>
    simp [classify,distance,zero,long,wrap,phase,Arc.accept] <;> omega

def firstBoundary (w p x : Nat) : Nat :=
  w*(x/w) + (if x%w < p then p else w+p)

theorem first_eq_distance (w p x : Nat) (hw : 0<w) (_hp : p<w) :
    firstBoundary w p x = x + distance w p x := by
  have h := Nat.div_add_mod x w
  have a := Nat.mod_lt x hw
  unfold firstBoundary distance; split <;> omega

theorem boundary_residue (w p x : Nat) (_hw : 0<w) (hp : p<w) :
    firstBoundary w p x % w = p := by
  unfold firstBoundary
  split <;> simp [Nat.mod_eq_of_lt hp]

theorem first_pos (w p x : Nat) (hw : 0<w) (hp : p<w) : x < firstBoundary w p x := by
  have h := Nat.mod_lt x hw
  rw [first_eq_distance _ _ _ hw hp]; unfold distance; split <;> omega

theorem hits_iff (w p x y : Nat) (hw : 0<w) (hp : p<w) :
    (classify w x y).accept p = true ↔ ∃ z, x < z ∧ z ≤ y ∧ z%w = p := by
  rw [classify_spec _ _ _ _ hw hp]
  have next := first_eq_distance w p x hw hp
  have pos := first_pos w p x hw hp
  constructor
  · intro h
    exact ⟨_,pos,by omega,boundary_residue w p x hw hp⟩
  · rintro ⟨z,hx,hy,rz⟩
    have dx := Nat.div_add_mod x w
    have dz := Nat.div_add_mod z w
    rw [rz] at dz
    have qle := Nat.div_le_div_right (c := w) (Nat.le_of_lt hx)
    have minimal : firstBoundary w p x ≤ z := by
      unfold firstBoundary
      by_cases same : x/w = z/w
      · rw [same] at dx ⊢; split <;> omega
      · have mm := Nat.mul_le_mul_left w (show x/w+1 ≤ z/w by omega)
        rw [Nat.mul_add,Nat.mul_one] at mm
        split <;> omega
    omega

/-- Number of phase-p boundaries through x; equivalent to a bucket index up to
an additive constant, including phases whose first boundary follows x. -/
def bucket (w p x : Nat) : Nat := x/w + (if p ≤ x%w then 1 else 0)

theorem bucket_step (w p x y : Nat) (hw : 0<w) (hp : p<w) (hxy : x ≤ y) :
    bucket w p x < bucket w p y ↔ (classify w x y).accept p = true := by
  rw [classify_spec _ _ _ _ hw hp]
  have dx := Nat.div_add_mod x w
  have dy := Nat.div_add_mod y w
  have mx := Nat.mod_lt x hw
  have my := Nat.mod_lt y hw
  have qle := Nat.div_le_div_right (c := w) hxy
  unfold bucket distance
  by_cases same : x/w = y/w
  · rw [same] at dx ⊢
    split <;> split <;> split <;> omega
  · by_cases adjacent : x/w+1 = y/w
    · have prod := congrArg (w*·) adjacent
      rw [Nat.mul_add,Nat.mul_one] at prod
      split <;> split <;> split <;> omega
    · have mm := Nat.mul_le_mul_left w (show x/w+2 ≤ y/w by omega)
      rw [Nat.mul_add,Nat.mul_two] at mm
      split <;> split <;> split <;> omega

theorem bucket_mono (w p x y : Nat) (_hw : 0<w) (hxy : x≤y) : bucket w p x ≤ bucket w p y := by
  have qle := Nat.div_le_div_right (c := w) hxy
  have dx := Nat.div_add_mod x w
  have dy := Nat.div_add_mod y w
  unfold bucket
  by_cases same : x/w = y/w
  · rw [same] at dx ⊢
    split <;> split <;> omega
  · split <;> split <;> omega

end PhaseWindow


-- Occupancy


/-! For a sorted bucket-rank sequence, capacity c is equivalent to a strict
increase between every pair of ranks c positions apart. Multiplicities count
duplicate occurrences. -/
namespace PhaseWindow

def everyPair (R : Nat → Nat → Prop) (c : Nat) (xs : List Nat) : Prop :=
  ∀ i a b, xs[i]? = some a → xs[i+c]? = some b → R a b

def pairs (c : Nat) (xs : List Nat) : List (Nat × Nat) :=
  List.zipWith Prod.mk xs (xs.drop c)

theorem pairs_iff (xs : List Nat) (c : Nat) (a b : Nat) :
    (a,b) ∈ pairs c xs ↔ ∃ i, xs[i]? = some a ∧ xs[i+c]? = some b := by
  rw [List.mem_iff_getElem?]
  apply exists_congr
  intro i
  simp only [pairs,List.getElem?_zipWith,List.getElem?_drop,Nat.add_comm c i]
  cases xs[i]? <;> cases xs[i+c]? <;> simp

private theorem every_cons (R : Nat → Nat → Prop) (c a : Nat) (xs : List Nat) :
    everyPair R c (a::xs) ↔ (∀ y, (a::xs)[c]? = some y → R a y) ∧ everyPair R c xs := by
  constructor
  · intro all
    constructor
    · intro y hy; exact all 0 a y rfl (by simpa using hy)
    · intro i x y hx hy
      exact all (i+1) x y hx (by simpa [Nat.succ_add] using hy)
  · rintro ⟨head_,tail_⟩ i x y hx hy
    cases i with
    | zero =>
      have e : a=x := Option.some.inj hx
      subst x; exact head_ _ (by simpa using hy)
    | succ i => exact tail_ i x y hx (by simpa [Nat.succ_add] using hy)

private theorem min_prefix (xs : List Nat) (a i : Nat) (hs : xs.Pairwise (· ≤ ·))
    (lower : ∀ z ∈ xs, a ≤ z) : xs[i]? = some a ↔ i < xs.count a := by
  induction xs generalizing i with
  | nil => simp
  | cons b bs ih =>
    have sorted := List.pairwise_cons.mp hs
    by_cases eq : b=a
    · subst b
      cases i with
      | zero => simp
      | succ i => simpa using ih i sorted.2 (fun z hz => lower z (by simp [hz]))
    · have ab := lower b (by simp)
      have absent : a ∉ b::bs := by
        simp only [List.mem_cons,not_or]
        exact ⟨Ne.symm eq,fun h => by have := sorted.1 a h; omega⟩
      rw [List.count_eq_zero_of_not_mem absent]
      exact ⟨fun h => False.elim (absent (List.mem_of_getElem? h)), by omega⟩

theorem capacity_iff (xs : List Nat) (c : Nat) (hs : xs.Pairwise (· ≤ ·)) :
    (∀ k, xs.count k ≤ c) ↔ everyPair (· < ·) c xs := by
  induction xs with
  | nil => simp [everyPair]
  | cons a xs ih =>
    have st := List.pairwise_cons.mp hs
    have lower : ∀ z ∈ (a::xs), a ≤ z := by simpa using st.1
    have pr := min_prefix (a::xs) a c hs lower
    rw [every_cons]
    constructor
    · intro cap
      constructor
      · intro z hz
        have le := lower z (List.mem_of_getElem? hz)
        by_cases az : z=a
        · subst z; have bad := pr.mp hz; have := cap a; omega
        · omega
      · apply (ih st.2).mp
        intro k; exact Nat.le_trans List.count_le_count_cons (cap k)
    · rintro ⟨head_,tail_⟩ k
      by_cases ak : a=k
      · subst k
        apply Nat.le_of_not_gt
        intro many
        have := head_ a (pr.mpr many); omega
      · simpa [ak] using (ih st.2).mpr tail_ k

theorem all_windows_iff (xs : List Nat) (w p c : Nat) (hw : 0<w) (hp : p<w)
    (hs : xs.Pairwise (· ≤ ·)) :
    (∀ a b, (a,b) ∈ pairs c xs → (classify w a b).accept p = true) ↔
    ∀ k, (xs.map (bucket w p)).count k ≤ c := by
  have sr : (xs.map (bucket w p)).Pairwise (· ≤ ·) :=
    List.pairwise_map.mpr (hs.imp (fun h => bucket_mono w p _ _ hw h))
  rw [capacity_iff _ c sr]
  have ordered (i a b : Nat) (hx : xs[i]? = some a) (hy : xs[i+c]? = some b) : a ≤ b := by
    by_cases same : c=0
    · subst c; simp at hy; have := hx.symm.trans hy; simp_all
    · obtain ⟨hi,ea⟩ := List.getElem?_eq_some_iff.mp hx
      obtain ⟨hj,eb⟩ := List.getElem?_eq_some_iff.mp hy
      exact ea ▸ eb ▸ hs.rel_getElem_of_lt hi hj (by omega)
  constructor
  · intro all i x y hx hy
    simp only [List.getElem?_map,Option.map_eq_some_iff] at hx hy
    obtain ⟨a,ha,rfl⟩ := hx
    obtain ⟨b,hb,rfl⟩ := hy
    exact (bucket_step w p a b hw hp (ordered _ _ _ ha hb)).mpr
      (all a b ((pairs_iff xs c a b).mpr ⟨i,ha,hb⟩))
  · intro all a b hab
    obtain ⟨i,ha,hb⟩ := (pairs_iff xs c a b).mp hab
    apply (bucket_step w p a b hw hp (ordered i a b ha hb)).mp
    exact all i _ _ (by simp [ha]) (by simp [hb])

end PhaseWindow


-- PhaseWindowCounter


/-! An executable, width-independent counter for all feasible discrete grid
translations. The phase-by-phase counting function occurs only in the specification. -/
namespace PhaseWindow

structure Window where
  lo : Nat
  stop : Nat
  holes : List Interval

def Window.accept (s : Window) (p : Nat) : Bool :=
  decide (s.lo ≤ p ∧ p < s.stop) && avoids s.holes p

def Window.add (s : Window) : Arc → Window
  | .all => s
  | .empty => {s with stop := 0}
  | .inside l r => {s with lo := max s.lo l, stop := min s.stop r}
  | .outside l r => {s with holes := (l,r)::s.holes}

theorem Window.add_accept (s : Window) (a : Arc) (p : Nat) :
    (s.add a).accept p = true ↔ s.accept p = true ∧ a.accept p = true := by
  cases a <;> simp [Window.add,Window.accept,Arc.accept] <;> grind

def gather (w : Nat) (s : Window) (edges : List (Nat × Nat)) : Window :=
  edges.foldl (fun acc e => acc.add (classify w e.1 e.2)) s

theorem gather_spec (w p : Nat) (s : Window) (edges : List (Nat × Nat)) :
    (gather w s edges).accept p = true ↔
    s.accept p = true ∧ ∀ a b, (a,b) ∈ edges → (classify w a b).accept p = true := by
  induction edges generalizing s with
  | nil => simp [gather]
  | cons e es ih =>
    rcases e with ⟨x,y⟩
    change (gather w (s.add (classify w x y)) es).accept p = true ↔ _
    rw [ih,Window.add_accept]
    constructor
    · rintro ⟨⟨hs,he⟩,hrest⟩
      refine ⟨hs,fun a b h => ?_⟩
      rcases List.mem_cons.mp h with eq | tail_
      · cases eq; exact he
      · exact hrest _ _ tail_
    · rintro ⟨hs,all⟩
      exact ⟨⟨hs,all _ _ (by simp)⟩,fun a b h => all a b (by simp [h])⟩

/-- All exclusions are clipped to the common window by the sorted sweep. -/
def countWindow (w : Nat) (s : Window) := uncovered (min w s.lo) (min w s.stop) s.holes

theorem countWindow_spec (w : Nat) (s : Window) :
    countWindow w s = (List.range w).countP s.accept := by
  let l := min w s.lo
  let r := min w s.stop
  have universeEq : List.range w = interval 0 w := by simp [interval,List.range_eq_range']
  rw [countWindow,uncovered_spec,universeEq]
  change (interval l r).countP (avoids s.holes) = _
  by_cases nonempty : l ≤ r
  · rw [interval_split (a:=0) (b:=l) (c:=w) (by omega) (by dsimp [l]; omega),
      interval_split (a:=l) (b:=r) (c:=w) nonempty (by dsimp [r]; omega),
      List.countP_append,List.countP_append]
    have left : (interval 0 l).countP s.accept = 0 := List.countP_eq_zero.mpr (by
      intro p hp ha
      have bounds := interval_mem.mp hp
      simp only [Window.accept,Bool.and_eq_true,decide_eq_true_eq] at ha
      have a := ha.1
      dsimp [l] at bounds; omega)
    have right : (interval r w).countP s.accept = 0 := List.countP_eq_zero.mpr (by
      intro p hp ha
      have bounds := interval_mem.mp hp
      simp only [Window.accept,Bool.and_eq_true,decide_eq_true_eq] at ha
      have a := ha.1
      dsimp [r] at bounds; omega)
    rw [left,right,Nat.zero_add,Nat.add_zero]
    apply List.countP_congr
    intro p hp
    have limits := interval_mem.mp hp
    dsimp [l,r] at limits
    simp [Window.accept, show s.lo≤p by omega, show p<s.stop by omega]
  · have no : interval l r = [] := by simp [interval,show r-l=0 by omega]
    rw [no]; symm; apply List.countP_eq_zero.mpr
    intro p hp ha
    have limits := interval_mem.mp hp
    simp only [Window.accept,Bool.and_eq_true,decide_eq_true_eq] at ha
    have a := ha.1
    dsimp [l,r] at nonempty; omega

def count (w capacity : Nat) (sortedKeys : List Nat) : Nat :=
  countWindow w (gather w ⟨0,w,[]⟩ (pairs capacity sortedKeys))

/-- Exhaustive occupancy check for a single phase. Only occupied buckets need
inspection. This function serves as an independent, executable specification. -/
def fits (w c : Nat) (xs : List Nat) (p : Nat) : Bool :=
  let ranks := xs.map (bucket w p)
  ranks.all (fun k => decide (ranks.count k ≤ c))

theorem fits_spec (w c : Nat) (xs : List Nat) (p : Nat) :
    fits w c xs p = true ↔ ∀ k, (xs.map (bucket w p)).count k ≤ c := by
  simp only [fits,List.all_eq_true,decide_eq_true_eq]
  constructor
  · intro all k
    by_cases mem : k ∈ xs.map (bucket w p)
    · exact all k mem
    · simp [List.count_eq_zero_of_not_mem mem]
  · exact fun h k _ => h k

/-- Main theorem. Compute exactly the number of valid phases without looping
through w candidates, including arrays with duplicate keys. -/
theorem count_exact (w c : Nat) (xs : List Nat) (hw : 0<w) (sorted : xs.Pairwise (· ≤ ·)) :
    count w c xs = (List.range w).countP (fits w c xs) := by
  rw [count,countWindow_spec]
  apply List.countP_congr
  intro p hp
  have bound := List.mem_range.mp hp
  rw [gather_spec,fits_spec,← all_windows_iff xs w p c hw bound sorted]
  simp [Window.accept,avoids,bound]

theorem short_input (w c : Nat) (xs : List Nat) (h : xs.length ≤ c) :
    count w c xs = w := by
  simp [count,pairs,List.drop_of_length_le h,gather,countWindow,uncovered,gaps]

#guard count 4 1 [0,3,7] == 3
#guard count 5 1 [3,5] == 2
#guard count 1000000000000 2 [4,4,4] == 0

end PhaseWindow


/-! A capacity constraint restricts the phase to a circular interval. An anchor
rotates a certified interval of at most 64 phases into the low bits of one word. -/
namespace AnchorMask
open PhaseWindow
abbrev Word := BitVec 64

/-- Overflow-free modular subtraction, on residues in [0,w). -/
def offset (w a p : Nat) := if a ≤ p then p-a else w-a+p
/-- Inverse rotation, on residues in [0,w). -/
def phase (w a i : Nat) := if i < w-a then a+i else i-(w-a)
def next (w x : Nat) := if x%w+1 < w then x%w+1 else 0

theorem offset_lt {w a p : Nat} (ha : a<w) (hp : p<w) : offset w a p < w := by
  unfold offset; split <;> omega
theorem phase_lt {w a i : Nat} (ha : a<w) (hi : i<w) : phase w a i < w := by
  unfold phase; split <;> omega
theorem offset_phase {w a i : Nat} (ha : a<w) (hi : i<w) : offset w a (phase w a i) = i := by
  unfold phase offset; split <;> split <;> omega
theorem phase_offset {w a p : Nat} (ha : a<w) (hp : p<w) : phase w a (offset w a p) = p := by
  unfold phase offset; split <;> split <;> omega
theorem next_lt {w : Nat} (x : Nat) (hw : 0<w) : next w x < w := by
  unfold next; split <;> omega

def circular (l h i : Nat) : Bool :=
  if l ≤ h then decide (l ≤ i ∧ i ≤ h) else decide (l ≤ i ∨ i ≤ h)

theorem circular_rotated {w a l h p : Nat} (ha : a<w) (hl : l<w) (hh : h<w) (hp : p<w) :
    circular (offset w a l) (offset w a h) (offset w a p) = circular l h p := by
  unfold offset circular
  split <;> split <;> split <;> split <;> split <;>
    simp only [decide_eq_decide] <;> omega

theorem accept_offset {w p x y : Nat} (hw : 0<w) (hp : p<w) :
    (classify w x y).accept p = true ↔ offset w (next w x) p < y-x := by
  rw [classify_spec _ _ _ _ hw hp]
  have := Nat.mod_lt x hw
  unfold offset distance next
  split <;> split <;> split <;> omega

theorem phase_mod {w a i : Nat} (ha : a<w) (hi : i<w) : phase w a i = (a+i)%w := by
  unfold phase
  split
  · rw [Nat.mod_eq_of_lt (by omega)]
  · rw [Nat.mod_eq_sub_mod (by omega),Nat.mod_eq_of_lt (by omega)]; omega

theorem next_mod {w x : Nat} (hw : 0<w) : next w x = (x+1)%w := by
  have := Nat.mod_lt x hw
  calc next w x = (x%w+1)%w := by
         unfold next; split
         · exact (Nat.mod_eq_of_lt (by omega)).symm
         · rw [show x%w+1=w by omega,Nat.mod_self]
       _ = (x+1)%w := Nat.mod_add_mod ..

theorem end_mod {w x y : Nat} (hw : 0<w) (hd : 0<y-x) (hs : y-x<w) :
    phase w (next w x) (y-x-1) = y%w := by
  rw [phase_mod (next_lt x hw) (by omega),next_mod hw,Nat.mod_add_mod]
  congr 1; omega

theorem circular_from_length {w a d p : Nat} (ha : a<w) (hd : 0<d) (hs : d≤w) (hp : p<w) :
    circular a (phase w a (d-1)) p = true ↔ offset w a p < d := by
  unfold circular phase offset; split <;> split <;> split <;> simp <;> omega

/-- Low k bits, with saturating shift arithmetic at the 64-bit boundary. -/
def low (k : Nat) : Word := BitVec.allOnes 64 >>> (64-k)
def line (l h : Nat) : Word := (~~~low l) &&& low (h+1)
def arcMask (l h : Nat) : Word :=
  if l ≤ h then line l h else (~~~low l) ||| low (h+1)

theorem low_bit (k i : Nat) : (low k).getLsbD i = true ↔ i<64 ∧ i<k := by
  simp only [low,BitVec.getLsbD_ushiftRight,BitVec.getLsbD_allOnes,decide_eq_true_eq]; omega

theorem arcMask_bit {l h i : Nat} (hi : i<64) :
    (arcMask l h).getLsbD i = circular l h i := by
  have left : (low l).getLsbD i = decide (i<l) := by
    apply Bool.eq_iff_iff.mpr; rw [low_bit,decide_eq_true_eq]; omega
  have right : (low (h+1)).getLsbD i = decide (i≤h) := by
    apply Bool.eq_iff_iff.mpr; rw [low_bit,decide_eq_true_eq]; omega
  unfold arcMask circular line
  split <;> simp only [BitVec.getLsbD_and,BitVec.getLsbD_or,BitVec.getLsbD_not,left,right,
    decide_eq_true hi,Bool.true_and] <;> apply Bool.eq_iff_iff.mpr <;> simp <;> omega

def constraint (w a : Nat) (e : Nat × Nat) : Word :=
  let d := e.2-e.1
  if d=0 then 0
  else if w≤d then BitVec.allOnes 64
  else arcMask (offset w a (next w e.1)) (offset w a (e.2%w))

/-- Each single-interval or wrapping bit mask has exactly the specified membership. -/
theorem constraint_bit {w a i : Nat} (e : Nat × Nat) (ha : a<w) (hi : i<w) (word : i<64) :
    (constraint w a e).getLsbD i = (classify w e.1 e.2).accept (phase w a i) := by
  have hw : 0<w := by omega
  have hp := phase_lt ha hi
  by_cases hz : e.2-e.1=0
  · simp [constraint,hz,classify,Arc.accept]
  by_cases hd : w≤e.2-e.1
  · simp only [constraint,classify,hz,hd,ite_false,ite_true,Arc.accept]
    change (BitVec.allOnes 64).getLsbD i = true
    rw [BitVec.getLsbD_allOnes,decide_eq_true word]
  simp only [constraint,hz,hd,ite_false,arcMask_bit word]
  have rotated := circular_rotated ha (next_lt e.1 hw) (Nat.mod_lt e.2 hw) hp
  rw [offset_phase ha hi] at rotated
  rw [rotated]
  apply Bool.eq_iff_iff.mpr
  rw [← end_mod hw (by omega : 0<e.2-e.1) (by omega : e.2-e.1<w),
    circular_from_length (next_lt e.1 hw) (by omega) (by omega) hp, accept_offset hw hp]

def intersect (w a : Nat) (mask : Word) : List (Nat × Nat) → Word
  | [] => mask
  | e::es => intersect w a (mask &&& constraint w a e) es

theorem intersect_bit {w a i : Nat} (es : List (Nat × Nat)) (m : Word)
    (ha : a<w) (hi : i<w) (word : i<64) :
    (intersect w a m es).getLsbD i = true ↔
      m.getLsbD i = true ∧ ∀ e ∈ es, (classify w e.1 e.2).accept (phase w a i) = true := by
  induction es generalizing m with
  | nil => simp [intersect]
  | cons e es ih =>
    rw [intersect,ih,BitVec.getLsbD_and,constraint_bit e ha hi word]
    simp [and_assoc]

theorem intersect_subset (w a i : Nat) (es : List (Nat × Nat)) (m : Word) :
    (intersect w a m es).getLsbD i = true → m.getLsbD i = true := by
  induction es generalizing m with
  | nil => exact id
  | cons e es ih =>
    intro h
    have h' := ih _ h
    rw [BitVec.getLsbD_and] at h'
    exact (Bool.and_eq_true_iff.mp h').1

theorem population_count (m : Word) :
    m.cpop.toNat = (List.range 64).countP m.getLsbD := by
  rw [BitVec.toNat_cpop]
  suffices h : ∀ n acc, m.cpopNatRec n acc = acc+(List.range n).countP m.getLsbD by
    simpa using h 64 0
  intro n
  induction n with
  | zero => simp [BitVec.cpopNatRec]
  | succ n ih =>
    intro acc
    rw [BitVec.cpopNatRec,ih,List.range_succ,List.countP_append]
    cases eq : m.getLsbD n <;> simp [eq,Bool.toNat] <;> omega

private theorem count_prefix (q : Nat → Bool) {d n : Nat} (le : d≤n)
    (outside : ∀ i, d≤i → i<n → q i = false) :
    (List.range n).countP q = (List.range d).countP q := by
  let k := n-d
  have hk : n=d+k := by dsimp [k]; omega
  rw [hk,List.range_add,List.countP_append,Nat.add_eq_left]
  apply List.countP_eq_zero.mpr
  intro i hi
  obtain ⟨j,hj,rfl⟩ := List.mem_map.mp hi
  have h := List.mem_range.mp hj
  simp [outside (d+j) (by omega) (by dsimp [k] at h; omega)]

theorem phase_permutation {w a : Nat} (ha : a<w) :
    ((List.range w).map (phase w a)).Perm (List.range w) := by
  have nd : ((List.range w).map (phase w a)).Nodup := by
    apply List.pairwise_map.mpr
    apply List.nodup_range.imp_of_mem
    intro i j im jm neq equal
    have same := congrArg (offset w a) equal
    rw [offset_phase ha (List.mem_range.mp im), offset_phase ha (List.mem_range.mp jm)] at same
    exact neq same
  apply (List.perm_ext_iff_of_nodup nd List.nodup_range).mpr
  intro p
  simp only [List.mem_map,List.mem_range]
  constructor
  · rintro ⟨i,hi,rfl⟩; exact phase_lt ha hi
  · intro hp; exact ⟨offset w a p,offset_lt ha hp,phase_offset ha hp⟩

theorem bounded_domain {w a d : Nat} (q : Nat → Bool) (ha : a<w) (hd : d≤w)
    (cover : ∀ p, p<w → q p = true → offset w a p < d) :
    (List.range d).countP (fun i => q (phase w a i)) = (List.range w).countP q := by
  rw [← (phase_permutation ha).countP_eq q,List.countP_map]
  symm
  apply count_prefix _ hd
  intro i hl hi
  cases h : q (phase w a i) with
  | false => exact h
  | true =>
    have h' := cover _ (phase_lt ha hi) h
    rw [offset_phase ha hi] at h'; omega

def wordCount (w a d c : Nat) (xs : List Nat) : Nat :=
  (intersect w a (low d) (pairs c xs)).cpop.toNat

theorem word_exact {w a d : Nat} (c : Nat) (xs : List Nat) (ha : a<w)
    (hd : d≤w) (word : d≤64) (sorted : xs.Pairwise (· ≤ ·))
    (cover : ∀ p, p<w → fits w c xs p = true → offset w a p<d) :
    wordCount w a d c xs = (List.range w).countP (fits w c xs) := by
  rw [wordCount,population_count]
  rw [count_prefix _ word (by
    intro i hil _; apply Bool.eq_false_iff.mpr; intro h
    have h' := (low_bit d i).mp (intersect_subset w a i (pairs c xs) (low d) h)
    omega), ← bounded_domain (fits w c xs) ha hd cover]
  apply List.countP_congr
  intro i hi
  have hin := List.mem_range.mp hi
  have hiw : i<w := by omega
  have w64 : i<64 := by omega
  rw [intersect_bit _ _ ha hiw w64,low_bit]
  simp only [w64,hin,true_and,fits_spec,←all_windows_iff xs w (phase w a i) c (by omega) (phase_lt ha hiw) sorted]
  exact ⟨fun h x y mem => h (x,y) mem,fun h e mem => h e.1 e.2 mem⟩

/-- A feasible phase must fall in the d consecutive residues after the witness's left key. -/
theorem witness_covers {w c p : Nat} {xs : List Nat} {e : Nat × Nat}
    (hw : 0<w) (hp : p<w) (sorted : xs.Pairwise (· ≤ ·))
    (member : e ∈ pairs c xs) (valid : fits w c xs p = true) :
    offset w (next w e.1) p < e.2-e.1 := by
  have cap := (fits_spec w c xs p).mp valid
  have pair := (all_windows_iff xs w p c hw hp sorted).mpr cap e.1 e.2 member
  exact (accept_offset hw hp).mp pair

def firstShort (c : Nat) (xs : List Nat) :=
  (pairs c xs).find? (fun e => decide (e.2-e.1 ≤ 64))

theorem firstShort_certified {c : Nat} {xs : List Nat} {e : Nat × Nat}
    (h : firstShort c xs = some e) : e ∈ pairs c xs ∧ e.2-e.1 ≤ 64 := by
  exact ⟨List.mem_of_find?_eq_some h, of_decide_eq_true (List.find?_some (p := fun e : Nat × Nat => decide (e.2-e.1 ≤ 64)) h)⟩

/-- For large w the first gap at most 64 gives either a contradiction or an
anchor. With no such gap, use the verified interval-union counter. Small
universes use an unrotated word. -/
def count (w c : Nat) (xs : List Nat) : Nat :=
  if xs.length ≤ c then w
  else if w ≤ 64 then wordCount w 0 w c xs
  else match firstShort c xs with
       | none => PhaseWindow.count w c xs
       | some e =>
         if e.2-e.1 = 0 then 0 else wordCount w (next w e.1) (e.2-e.1) c xs

theorem count_exact (w c : Nat) (xs : List Nat) (hw : 0<w) (sorted : xs.Pairwise (· ≤ ·)) :
    count w c xs = (List.range w).countP (fits w c xs) := by
  unfold count
  split
  · rename_i h
    rw [← PhaseWindow.count_exact w c xs hw sorted,PhaseWindow.short_input w c xs h]
  split
  · rename_i h
    apply word_exact c xs hw (Nat.le_refl _) h sorted
    intro p hp _; exact offset_lt hw hp
  rename_i wide
  split
  · exact PhaseWindow.count_exact w c xs hw sorted
  next e selected =>
    obtain ⟨member,word⟩ := firstShort_certified selected
    split
    · rename_i zero
      symm; apply List.countP_eq_zero.mpr
      intro p hp valid
      have h := witness_covers hw (List.mem_range.mp hp) sorted member valid
      omega
    · apply word_exact c xs (next_lt _ hw) (by omega) word sorted
      intro p hp valid; exact witness_covers hw hp sorted member valid

theorem agrees_with_interval_count (w c : Nat) (xs : List Nat) (hw : 0<w)
    (sorted : xs.Pairwise (· ≤ ·)) : count w c xs = PhaseWindow.count w c xs := by
  rw [count_exact w c xs hw sorted, PhaseWindow.count_exact w c xs hw sorted]

/-- Any witness of gap d bounds the result, even when d is larger than one word. -/
theorem witness_upper_bound {w c : Nat} {xs : List Nat} {e : Nat × Nat} (hw : 0<w)
    (sorted : xs.Pairwise (· ≤ ·)) (member : e ∈ pairs c xs) (hd : e.2-e.1 ≤ w) :
    count w c xs ≤ e.2-e.1 := by
  rw [count_exact w c xs hw sorted,
    ←bounded_domain (fits w c xs) (next_lt e.1 hw) hd
      (fun p hp h => witness_covers hw hp sorted member h)]
  simpa using List.countP_le_length (l := List.range (e.2-e.1))
    (p := fun i => fits w c xs (phase w (next w e.1) i))

/-- A two-key input attains the bound for every origin, including wrapping
cases, every positive width, and every gap up to the entire period. -/
theorem two_key_sharp (w x d : Nat) (hw : 0<w) (hdw : d≤w) :
    count w 1 [x,x+d] = d := by
  have sr : [x,x+d].Pairwise (· ≤ ·) := by simp
  have criterion (p : Nat) (hp : p<w) :
      fits w 1 [x,x+d] p = true ↔ offset w (next w x) p < d := by
    rw [fits_spec,← all_windows_iff [x,x+d] w p 1 hw hp sr]
    simpa [pairs] using (accept_offset (x := x) (y := x+d) hw hp)
  rw [count_exact w 1 _ hw sr,
    ← bounded_domain _ (next_lt x hw) hdw (fun p hp h => (criterion p hp).mp h)]
  suffices h : (List.range d).countP (fun i => fits w 1 [x,x+d] (phase w (next w x) i)) =
      (List.range d).length by simpa using h
  apply List.countP_eq_length.mpr
  intro i hi
  have hin := List.mem_range.mp hi
  apply (criterion _ (phase_lt (next_lt x hw) (by omega))).mpr
  rwa [offset_phase (next_lt x hw) (by omega)]

#guard count 8 1 [2,9,21,28] == 6
#guard count 257 1 [256,260] == 4
#guard count 257 1 [256,320] == 64
#guard count 257 1 [20,20] == 0
#guard count 257 1 [0,128] == 128
#guard count 64 1 [0,64] == 64

end AnchorMask

namespace AnchorMask
open PhaseWindow

/-- Refinement used by array implementations. Clamp shift limits to the live
domain, and terminate the scan immediately when all candidate bits disappear. -/
def clippedArc (d l h : Nat) : Word :=
  let below := low (min l d)
  let through := low (min (h+1) d)
  if l≤h then (~~~below) &&& through else (~~~below) ||| through

private theorem prefix_clamp {d i : Nat} (k : Nat) (hi : i<d) :
    (low (min k d)).getLsbD i = (low k).getLsbD i := by
  apply Bool.eq_iff_iff.mpr
  simp only [low_bit]; omega

theorem clippedArc_bit {d i : Nat} (l h : Nat) (hi : i<d) :
    (clippedArc d l h).getLsbD i = (arcMask l h).getLsbD i := by
  unfold clippedArc arcMask line
  split <;> simp only [BitVec.getLsbD_and,BitVec.getLsbD_or,BitVec.getLsbD_not,prefix_clamp _ hi]

def clippedConstraint (w a d : Nat) (e : Nat × Nat) : Word :=
  let gap := e.2-e.1
  if gap=0 then 0 else if w≤gap then BitVec.allOnes 64 else
    clippedArc d (offset w a (next w e.1)) (offset w a (e.2%w))

theorem masked_clipping (m : Word) (w a d : Nat) (e : Nat × Nat)
    (live : ∀ i, m.getLsbD i = true → i<d) :
    m &&& clippedConstraint w a d e = m &&& constraint w a e := by
  apply BitVec.eq_of_getLsbD_eq
  intro i _
  simp only [BitVec.getLsbD_and]
  cases h : m.getLsbD i with
  | false => rfl
  | true =>
    simp only [Bool.true_and,clippedConstraint,constraint]
    split
    · rfl
    split
    · rfl
    exact clippedArc_bit _ _ (live i h)

/-- A fast exit at the zero word agrees with processing every later pair. -/
theorem zero_absorbing (w a : Nat) (es : List (Nat × Nat)) :
    intersect w a (0 : Word) es = 0 := by
  induction es with
  | nil => rfl
  | cons e es ih => simpa [intersect] using ih

def clippedScan (w a d : Nat) (m : Word) : List (Nat × Nat) → Word
  | [] => m
  | e :: es =>
    if m=0 then 0 else clippedScan w a d (m &&& clippedConstraint w a d e) es

theorem clipped_scan_exact (w a d : Nat) (es : List (Nat × Nat)) (m : Word)
    (live : ∀ i, m.getLsbD i = true → i<d) : clippedScan w a d m es = intersect w a m es := by
  induction es generalizing m with
  | nil => rfl
  | cons e es ih =>
    rw [clippedScan]
    split
    · rename_i empty; subst m; exact (zero_absorbing w a (e::es)).symm
    · rw [masked_clipping m w a d e live, intersect]
      apply ih; intro i h
      rw [BitVec.getLsbD_and] at h
      exact live i (Bool.and_eq_true_iff.mp h).1

theorem clipped_word_exact {w a d : Nat} (c : Nat) (xs : List Nat) (ha : a<w)
    (hd : d≤w) (word : d≤64) (sorted : xs.Pairwise (· ≤ ·))
    (cover : ∀ p, p<w → fits w c xs p = true → offset w a p<d) :
    (clippedScan w a d (low d) (pairs c xs)).cpop.toNat =
      (List.range w).countP (fits w c xs) := by
  rw [clipped_scan_exact _ _ _ _ _ (fun i h => ((low_bit d i).mp h).2)]
  exact word_exact c xs ha hd word sorted cover
end AnchorMask

#print axioms AnchorMask.clipped_scan_exact
#print axioms AnchorMask.clipped_word_exact

#print axioms AnchorMask.constraint_bit
#print axioms AnchorMask.intersect_bit
#print axioms AnchorMask.population_count
#print axioms AnchorMask.firstShort_certified
#print axioms AnchorMask.witness_covers
#print axioms AnchorMask.word_exact
#print axioms AnchorMask.count_exact
#print axioms AnchorMask.agrees_with_interval_count
#print axioms AnchorMask.witness_upper_bound
#print axioms AnchorMask.two_key_sharp


/-! Equal-length sorted prefixes that realize arbitrary candidate masks. -/
namespace AnchorPatterns
open PhaseWindow

def walk (R : Nat → Nat → Prop) (prev : Nat) : List Nat → Prop
  | [] => True
  | x::xs => R prev x ∧ walk R x xs

private theorem le_members (prev : Nat) (xs : List Nat) (h : walk (· ≤ ·) prev xs) :
    ∀ x ∈ xs, prev ≤ x := by
  induction xs generalizing prev with
  | nil => simp
  | cons y ys ih =>
    obtain ⟨first,rest⟩ := h
    intro x hx
    rcases List.mem_cons.mp hx with e | tail
    · simpa [e] using first
    · exact Nat.le_trans first (ih _ rest x tail)

private theorem walk_sorted (prev : Nat) (xs : List Nat) (h : walk (· ≤ ·) prev xs) :
    (prev::xs).Pairwise (· ≤ ·) := by
  induction xs generalizing prev with
  | nil => simp
  | cons x xs ih =>
    exact List.pairwise_cons.mpr ⟨le_members _ _ h, ih _ h.2⟩

private theorem walk_pairs (R : Nat → Nat → Prop) (prev : Nat) (xs : List Nat) :
    walk R prev xs ↔ ∀ a b, (a,b) ∈ pairs 1 (prev::xs) → R a b := by
  induction xs generalizing prev with
  | nil => simp [walk,pairs]
  | cons x xs ih =>
    have list_eq : pairs 1 (prev::x::xs) = (prev,x)::pairs 1 (x::xs) := rfl
    rw [list_eq]
    change (R prev x ∧ walk R x xs) ↔ _
    rw [ih]
    constructor
    · rintro ⟨first,rest⟩ a b mem
      rcases List.mem_cons.mp mem with e | tail
      · cases e; exact first
      · exact rest _ _ tail
    · intro h
      exact ⟨h _ _ (.head _),fun a b hm => h a b (.tail _ hm)⟩

/-- The slot at residue u gets a neutral length-w pair if selected and a
length-(w-1) pair excluding u otherwise. Four grid periods separate slots. -/
def blocks (w u k : Nat) (keep : Nat → Bool) : Nat → List Nat
  | 0 => []
  | n+1 =>
    let x := k*w+u
    x :: (x + (if keep u then w else w-1)) :: blocks w (u+1) (k+4) keep n

def probe (w k : Nat) : Option Nat → List Nat
  | none => []
  | some r => [k*w+(r-1), k*w+r]

def probeOK (p : Nat) : Option Nat → Prop
  | none => True
  | some r => p=r

private theorem long_arc (w x y p : Nat) (hw : 0<w) (h : x+w≤y) :
    (classify w x y).accept p = true := by
  simp [classify,Arc.accept,show y-x≠0 by omega,show w≤y-x by omega]

private theorem slot_arc (w u k p : Nat) (b : Bool) (hu : 0<u) (uw : u<w)
    (hp : p<w) :
    (classify w (k*w+u) (k*w+u+if b then w else w-1)).accept p = true ↔
    (b=true ∨ p≠u) := by
  have hw : 0<w := by omega
  have rem : (k*w+u)%w=u := by simp [Nat.add_mod, Nat.mod_eq_of_lt uw]
  cases b with
  | false =>
    rw [classify_spec _ _ _ _ hw hp]
    simp [distance,rem]
    split <;> omega
  | true =>
    simp [long_arc _ _ _ _ hw (Nat.le_refl _)]

private theorem singleton_arc (w r k p : Nat) (hr : 0<r) (rw' : r<w) (hp : p<w) :
    (classify w (k*w+(r-1)) (k*w+r)).accept p = true ↔ p=r := by
  have rem : (k*w+(r-1))%w=r-1 := by simp [Nat.add_mod, Nat.mod_eq_of_lt (show r-1<w by omega)]
  rw [classify_spec _ _ _ _ (by omega) hp]
  simp only [distance,rem]
  split <;> omega

def tailKeys (w u k n : Nat) (keep : Nat → Bool) (test : Option Nat) :=
  blocks w u k keep n ++ probe w (k+4*n) test

private theorem tail_geometry (w n : Nat) (keep : Nat → Bool) (p : Nat) (test : Option Nat)
    (hp : p<w) (probeBound : ∀ r, test=some r → 0<r ∧ r<w) :
    ∀ u k prev, 0<u → u+n≤w → prev+w≤k*w →
      walk (· ≤ ·) prev (tailKeys w u k n keep test) ∧
      (walk (fun x y => (classify w x y).accept p = true) prev (tailKeys w u k n keep test) ↔
       (∀ q, u≤q → q<u+n → p=q → keep q=true) ∧ probeOK p test) := by
  induction n with
  | zero =>
    intro u k prev _ _ far
    have vac : ∀ q, u≤q → q<u → p=q → keep q=true := by intro q h1 h2; omega
    cases test with
    | none => simp [tailKeys,blocks,probe,probeOK,walk]; exact vac
    | some r =>
      obtain ⟨hr,hw⟩ := probeBound r rfl
      have link := long_arc w prev (k*w+(r-1)) p (by omega) (by omega)
      have single := singleton_arc w r k p hr hw hp
      simp [tailKeys,blocks,probe,probeOK,walk,link,single]
      exact ⟨by omega,fun _ => vac⟩
  | succ n ih =>
    intro u k prev hu domain far
    let x := k*w+u
    let y := x + (if keep u then w else w-1)
    have loc : x≤y ∧ y≤x+w := by dsimp [y]; split <;> omega
    have next : y+w≤(k+4)*w := by rw [Nat.add_mul]; dsimp [x] at loc; omega
    have links := ih (u+1) (k+4) y (by omega) (by omega) next
    have splitTail : tailKeys w u k (n+1) keep test =
        x::y::tailKeys w (u+1) (k+4) n keep test := by
      simp only [tailKeys,blocks,List.cons_append,x,y]
      rw [show k+4*(n+1)=(k+4)+4*n by omega]
    rw [splitTail]
    have conn := long_arc w prev x p (by omega) (by dsimp [x];omega)
    have allowed : (classify w x y).accept p = true ↔ keep u=true ∨ p≠u :=
      slot_arc _ _ _ _ _ hu (by omega) hp
    refine ⟨⟨by dsimp [x];omega,loc.1,links.1⟩,?_⟩
    simp only [walk,conn,true_and,allowed,links.2]
    constructor
    · rintro ⟨here,rest,probe'⟩
      refine ⟨?_,probe'⟩
      intro q hq hqn pq
      by_cases same : q=u
      · rw [same]; exact here.resolve_right (by omega)
      · exact rest q (by omega) (by omega) pq
    · rintro ⟨keepAll,probe'⟩
      refine ⟨?_,?_,probe'⟩
      · by_cases atU : p=u
        · exact Or.inl (keepAll u (by omega) (by omega) atU)
        · exact Or.inr atU
      · intro q h1 h2 same; exact keepAll q (by omega) (by omega) same

def patternKeys (w d : Nat) (keep : Nat → Bool) :=
  0 :: d :: blocks w 1 3 keep d

theorem prefix_length (w d : Nat) (keep : Nat → Bool) :
    (patternKeys w d keep).length = 2+2*d := by
  have len (n u k : Nat) : (blocks w u k keep n).length = 2*n := by
    induction n generalizing u k with
    | zero => rfl
    | succ n ih => simp [blocks,ih]; omega
  simp [patternKeys,len]; omega

/-- Every subset of the anchor's d consecutive candidate phases is realized,
and the same final pair (for a chosen r) can ask for any one membership bit. -/
theorem realizes (w d p : Nat) (keep : Nat → Bool) (test : Option Nat)
    (hd : 0<d) (dw : d<w) (pw : p<w)
    (valid : ∀ r, test=some r → 0<r ∧ r≤d) :
    let xs := patternKeys w d keep ++ probe w (3+4*d) test
    xs.Pairwise (· ≤ ·) ∧
      (fits w 1 xs p=true ↔ (0<p ∧ p≤d ∧ keep p=true ∧ probeOK p test)) := by
  let rest := tailKeys w 1 3 d keep test
  have cert := tail_geometry w d keep p test pw (fun r h => ⟨(valid r h).1,by have := (valid r h).2; omega⟩)
    1 3 d (by omega) (by omega) (by omega)
  have ordered : (0::d::rest).Pairwise (· ≤ ·) :=
    walk_sorted 0 (d::rest) ⟨Nat.zero_le _,cert.1⟩
  change (0::d::rest).Pairwise (· ≤ ·) ∧ _
  refine ⟨ordered,?_⟩
  change fits w 1 (0::d::rest) p=true ↔ _
  rw [fits_spec,←all_windows_iff _ _ _ _ (by omega) pw ordered,←walk_pairs]
  have first : (classify w 0 d).accept p=true ↔ 0<p ∧ p≤d := by
    simp [classify,Arc.accept,show d≠0 by omega,show ¬w≤d by omega,dw];omega
  dsimp only [rest]
  simp only [walk,first,cert.2]
  constructor
  · rintro ⟨⟨a,b⟩,keepAll,ok⟩; exact ⟨a,b,keepAll p (by omega) (by omega) rfl,ok⟩
  · rintro ⟨a,b,l,ok⟩; exact ⟨⟨a,b⟩,fun _ _ _ eq => eq ▸ l,ok⟩

/-- A common suffix of just two keys reads any one selected bit. -/
theorem read_bit (w d r : Nat) (keep : Nat → Bool)
    (hd : 0<d) (dw : d<w) (hr : 0<r) (rd : r≤d) :
    let xs := patternKeys w d keep ++ probe w (3+4*d) (some r)
    count w 1 xs = (if keep r then 1 else 0) := by
  let xs := patternKeys w d keep ++ probe w (3+4*d) (some r)
  have valid : ∀ j, some r=some j → 0<j ∧ j≤d := by intro j e; cases e; exact ⟨hr,rd⟩
  have sorted := (realizes w d 0 keep (some r) hd dw (by omega) valid).1
  change count w 1 xs = _
  rw [count_exact w 1 xs (by omega) sorted]
  by_cases h : keep r=true
  · simp only [h,ite_true]
    have same : (List.range w).countP (fits w 1 xs) = (List.range w).countP (fun p => p==r) := by
      apply List.countP_congr
      intro p hp
      rw [(realizes w d p keep (some r) hd dw (List.mem_range.mp hp) valid).2]
      simp only [probeOK,beq_iff_eq]
      exact ⟨fun t => t.2.2.2,fun e => by subst p; exact ⟨hr,rd,h,rfl⟩⟩
    rw [same,← List.count_eq_countP,List.nodup_range.count]
    simp [List.mem_range,show r<w by omega]
  · simp only [h]
    apply List.countP_eq_zero.mpr
    intro p hp fit
    have t := ((realizes w d p keep (some r) hd dw (List.mem_range.mp hp) valid).2).mp fit
    exact h (t.2.2.2 ▸ t.2.2.1)

/-- Equal prefix states of any exact left-to-right counter must agree on every bit. -/
theorem states_separate {State : Type} (step : State → Nat → State) (initial : State)
    (output : State → Nat) (w d : Nat) (hd : 0<d) (dw : d<w)
    (correct : ∀ xs, xs.Pairwise (· ≤ ·) → (∀ x ∈ xs, x≤(3+4*d)*w+d) →
      output (xs.foldl step initial)=count w 1 xs)
    (s t : Nat → Bool)
    (eqState : (patternKeys w d s).foldl step initial = (patternKeys w d t).foldl step initial)
    (r : Nat) (hr : 0<r) (rd : r≤d) : s r=t r := by
  let tail := probe w (3+4*d) (some r)
  have answer (f : Nat → Bool) :
      output ((patternKeys w d f ++ tail).foldl step initial) = (if f r then 1 else 0) := by
    have valid : ∀ j, some r=some j → 0<j ∧ j≤d := by intro j e; cases e; exact ⟨hr,rd⟩
    have sorted := (realizes w d r f (some r) hd dw (by omega) valid).1
    have bounded : ∀ x ∈ patternKeys w d f ++ tail, x≤(3+4*d)*w+d := by
      intro x mem
      rcases List.mem_append.mp mem with early | late
      · have link := (List.pairwise_append.mp sorted).2.2 x early ((3+4*d)*w+r)
          (by simp [probe])
        omega
      · simp [tail,probe] at late
        omega
    exact (correct _ sorted bounded).trans
      (read_bit w d r f hd dw hr rd)
  have left := answer s
  have right := answer t
  rw [List.foldl_append,eqState] at left
  rw [List.foldl_append] at right
  have eq := left.symm.trans right
  cases hs : s r <;> cases ht : t r <;> simp_all

/-- The prefix-state encoding is injective on all 2^d Boolean vectors. -/
theorem vector_state_injective {State : Type} (step : State → Nat → State) (initial : State)
    (output : State → Nat) (w d : Nat) (hd : 0<d) (dw : d<w)
    (correct : ∀ xs, xs.Pairwise (· ≤ ·) → (∀ x ∈ xs, x≤(3+4*d)*w+d) →
      output (xs.foldl step initial)=count w 1 xs) :
    let extend := fun (f : Fin d → Bool) (r : Nat) =>
      if h : r-1<d then f ⟨r-1,h⟩ else false
    ∀ f g : Fin d → Bool,
      (patternKeys w d (extend f)).foldl step initial =
      (patternKeys w d (extend g)).foldl step initial → f=g := by
  intro extend f g equal
  funext i
  have h := states_separate step initial output w d hd dw correct (extend f) (extend g)
    equal (i.val+1) (by omega) (by omega)
  simpa [extend] using h

end AnchorPatterns

#print axioms AnchorPatterns.realizes
#print axioms AnchorPatterns.read_bit
#print axioms AnchorPatterns.vector_state_injective

/-! Fusing witness discovery with the ordinary interval intersection. Bounds are
half-open; a wrapping interval contributes a forbidden interval in the second pass. -/
namespace AnchorMask
open PhaseWindow
abbrev Edge := Nat × Nat

/-- Normalize the first residue after a left key before deciding whether a pair
wraps. In particular the residue after w-1 is zero. -/
def normalized (w : Nat) (e : Edge) : Arc :=
  let d := e.2-e.1
  if d=0 then .empty else if w≤d then .all else
    let l := next w e.1
    let h := e.2%w
    if l≤h then .inside l (h+1) else .outside (h+1) l

theorem normalized_exact (w p : Nat) (e : Edge) (hw : 0<w) (hp : p<w) :
    (normalized w e).accept p = (classify w e.1 e.2).accept p := by
  by_cases hz : e.2-e.1=0
  · simp [normalized,classify,hz,Arc.accept]
  by_cases hd : w≤e.2-e.1
  · simp [normalized,classify,hz,hd,Arc.accept]
  have ar : (normalized w e).accept p = circular (next w e.1) (e.2%w) p := by
    simp only [normalized,hz,hd,ite_false,circular]
    split <;> apply Bool.eq_iff_iff.mpr <;> simp [Arc.accept] <;> omega
  rw [ar]
  apply Bool.eq_iff_iff.mpr
  rw [← end_mod hw (by omega : 0<e.2-e.1) (by omega : e.2-e.1<w),
    circular_from_length (next_lt e.1 hw) (by omega) (by omega) hp, accept_offset hw hp]

structure Bounds where
  lo : Nat
  stop : Nat
  wrapped : Bool
  deriving Repr, DecidableEq

def Bounds.inside (s : Bounds) (p : Nat) : Prop := s.lo≤p ∧ p<s.stop
def Bounds.add (s : Bounds) : Arc → Bounds
  | .all => s
  | .empty => { s with stop := 0 }
  | .inside l h => { s with lo := max s.lo l, stop := min s.stop h }
  | .outside _ _ => { s with wrapped := true }

def ordinary : Arc → Nat → Bool
  | .outside _ _, _ => true
  | a, p => a.accept p
def wrapping : Arc → Nat → Bool
  | .outside l h, p => (Arc.outside l h).accept p
  | _, _ => true
def isWrap : Arc → Bool
  | .outside _ _ => true
  | _ => false

private theorem split_arc (a : Arc) (p : Nat) :
    a.accept p = true ↔ ordinary a p = true ∧ wrapping a p = true := by
  cases a <;> simp [ordinary,wrapping,Arc.accept]

theorem add_inside (s : Bounds) (a : Arc) (p : Nat) :
    (s.add a).inside p ↔ s.inside p ∧ ordinary a p = true := by
  cases a <;> simp [Bounds.add,Bounds.inside,ordinary,Arc.accept] <;> omega

def boundsFold (w : Nat) (s : Bounds) (es : List Edge) :=
  es.foldl (fun acc e => acc.add (normalized w e)) s

theorem fold_inside (w p : Nat) (s : Bounds) (es : List Edge) :
    (boundsFold w s es).inside p ↔ s.inside p ∧ ∀ e∈es, ordinary (normalized w e) p = true := by
  induction es generalizing s with
  | nil => simp [boundsFold]
  | cons e es ih =>
    change (boundsFold w (s.add (normalized w e)) es).inside p ↔ _
    rw [ih,add_inside]; simp [and_assoc]

theorem fold_flag (w : Nat) (s : Bounds) (es : List Edge) :
    (boundsFold w s es).wrapped = (s.wrapped || es.any (fun e => isWrap (normalized w e))) := by
  induction es generalizing s with
  | nil => simp [boundsFold]
  | cons e es ih =>
    change (boundsFold w (s.add (normalized w e)) es).wrapped = _
    rw [ih,List.any_cons]
    cases normalized w e <;> simp [Bounds.add,isWrap]

inductive Discovery where
  | reject
  | witness (edge : Edge)
  | fallback (bounds : Bounds)
  deriving Repr, DecidableEq

/-- On a wide universe, only broad constraints before the first witness enter
the ordinary-bound intersection. A later anchored pass rechecks the whole input. -/
def discover (w : Nat) (s : Bounds) : List Edge → Discovery
  | [] => .fallback s
  | e::es =>
    let d := e.2-e.1
    if d=0 then .reject else if w≤d then discover w s es else if d≤64 then .witness e else
      let t := s.add (normalized w e)
      if t.stop≤t.lo then .reject else discover w t es

def feasibleFrom (w p : Nat) (s : Bounds) (es : List Edge) : Prop :=
  s.inside p ∧ ∀ e∈es, (normalized w e).accept p = true

/-- A discovery rejection precludes every feasible phase. A discovered witness
belongs to the input and fits a word. An exhausted scan returns the exact
ordinary-intersection bounds and wrapping flag accumulated by the full first pass. -/
theorem discover_sound (w : Nat) (s : Bounds) (es : List Edge) :
    match discover w s es with
    | .reject => ∀ p, ¬feasibleFrom w p s es
    | .witness e => e∈es ∧ 0<e.2-e.1 ∧ e.2-e.1<w ∧ e.2-e.1≤64
    | .fallback t => t=boundsFold w s es := by
  induction es generalizing s with
  | nil => rfl
  | cons e es ih =>
    have step : ∀ p, feasibleFrom w p s (e::es) → feasibleFrom w p (s.add (normalized w e)) es := by
      intro p h
      exact ⟨(add_inside ..).mpr ⟨h.1, ((split_arc ..).mp (h.2 e (.head es))).1⟩,
        fun a ha => h.2 a (.tail _ ha)⟩
    have liftIt (t : Bounds) (eq : t=s.add (normalized w e)) :
        match discover w t es with
        | .reject => ∀ p, ¬feasibleFrom w p s (e::es)
        | .witness f => f∈e::es ∧ 0<f.2-f.1 ∧ f.2-f.1<w ∧ f.2-f.1≤64
        | .fallback u => u=boundsFold w s (e::es) := by
      have h := ih t
      cases hres : discover w t es with
      | reject =>
        rw [hres] at h; intro p hp; exact h p (eq ▸ step p hp)
      | witness f =>
        rw [hres] at h; exact ⟨.tail _ h.1,h.2⟩
      | fallback u =>
        rw [hres] at h; simpa [boundsFold,eq] using h
    by_cases hz : e.2-e.1=0
    · simp only [discover,hz,ite_true]
      intro p hp; have h := hp.2 e (.head es); simp [normalized,hz,Arc.accept] at h
    by_cases big : w≤e.2-e.1
    · simp only [discover,hz,big,ite_false,ite_true]
      apply liftIt s; simp [normalized,hz,big,Bounds.add]
    by_cases short : e.2-e.1≤64
    · simp only [discover,hz,big,short,ite_false,ite_true]
      exact ⟨.head _,by omega,by omega,trivial⟩
    by_cases empty : (s.add (normalized w e)).stop≤(s.add (normalized w e)).lo
    · simp only [discover,hz,big,short,empty,ite_false,ite_true]
      intro p hp; have h := (step p hp).1; unfold Bounds.inside at h; omega
    · simpa only [discover,hz,big,short,empty,ite_false] using liftIt _ rfl

/-- Second pass emits only wrapping holes that overlap the saved bounds. -/
def clippedHoles (w : Nat) (s : Bounds) : List Edge → List Interval
  | [] => []
  | e::es =>
    let rest := clippedHoles w s es
    match normalized w e with
    | .outside l h =>
      let a := max l s.lo
      let b := min h s.stop
      if a<b then (a,b)::rest else rest
    | _ => rest

theorem clippedHoles_exact (w p : Nat) (s : Bounds) (es : List Edge) (inside : s.inside p) :
    avoids (clippedHoles w s es) p = true ↔ ∀ e∈es, wrapping (normalized w e) p = true := by
  induction es with
  | nil => simp [clippedHoles,avoids]
  | cons e es ih =>
    simp only [List.forall_mem_cons,clippedHoles]
    cases hr : normalized w e with
    | all | empty | inside => simp [wrapping,ih]
    | outside l h =>
      unfold Bounds.inside at inside
      by_cases nonempty : max l s.lo < min h s.stop
      · simp only [nonempty,ite_true,avoids_cons,ih,wrapping,Arc.accept,decide_eq_true_eq]
        apply and_congr_left; intro _; omega
      · have noHit : ¬(l≤p ∧ p<h) := by omega
        simp only [nonempty,ite_false,ih,wrapping,Arc.accept,decide_eq_true_eq,noHit,not_false_eq_true,true_and]

def finishReused (w : Nat) (s : Bounds) (es : List Edge) : Nat :=
  if s.wrapped then countWindow w ⟨s.lo,s.stop,clippedHoles w s es⟩
  else min w s.stop - min w s.lo

private theorem finish_as_window (w : Nat) (s : Bounds) (es : List Edge) :
    finishReused w s es = countWindow w ⟨s.lo,s.stop,if s.wrapped then clippedHoles w s es else []⟩ := by
  cases flag : s.wrapped
  · simp [finishReused,flag,countWindow,uncovered,gaps]; omega
  · simp [finishReused,flag]

private theorem initialized_bounds (w p : Nat) (es : List Edge) (hp : p<w) :
    (boundsFold w ⟨0,w,false⟩ es).inside p ↔ ∀ e∈es, ordinary (normalized w e) p = true := by
  rw [fold_inside]; simp [Bounds.inside,hp]

/-- Reusing the fused first pass and rescanning only for clipped wrapping holes
produces the same answer as recomputing all ordinary and wrapping constraints. -/
theorem reused_exact (w : Nat) (es : List Edge) (hw : 0<w) :
    finishReused w (boundsFold w ⟨0,w,false⟩ es) es =
      countWindow w (gather w ⟨0,w,[]⟩ es) := by
  let s := boundsFold w ⟨0,w,false⟩ es
  rw [finish_as_window,countWindow_spec,countWindow_spec]
  apply List.countP_congr
  intro p hp
  have inw := List.mem_range.mp hp
  rw [gather_spec]
  change (decide (s.lo≤p ∧ p<s.stop) && avoids (if s.wrapped then clippedHoles w s es else []) p) = true ↔ _
  simp only [Bool.and_eq_true,decide_eq_true_eq]
  change (s.inside p ∧ _) ↔ _
  simp only [Window.accept,avoids,List.all_nil,Bool.and_true,decide_eq_true_eq,Nat.zero_le,true_and,inw]
  have bounds := initialized_bounds w p es inw
  change s.inside p ↔ _ at bounds
  have both (good : s.inside p) :
      avoids (if s.wrapped then clippedHoles w s es else []) p = true ↔
      ∀ e∈es, wrapping (normalized w e) p = true := by
    cases flag : s.wrapped
    · have no : es.any (fun e => isWrap (normalized w e)) = false := by
        simpa [s,fold_flag] using flag
      have noEach := List.any_eq_false.mp no
      simp only [Bool.false_eq_true,ite_false,avoids,List.all_nil,true_iff]
      intro e mem
      have h := noEach e mem
      cases eq : normalized w e <;> simp_all [isWrap,wrapping]
    · exact clippedHoles_exact w p s es good
  constructor
  · rintro ⟨inside,holes⟩ a b mem
    rw [←normalized_exact w p (a,b) hw inw]
    exact (split_arc ..).mpr ⟨bounds.mp inside (a,b) mem,(both inside).mp holes (a,b) mem⟩
  · intro all
    have every (e : Edge) (he : e∈es) := (split_arc (normalized w e) p).mp
      ((normalized_exact w p e hw inw) ▸ all e.1 e.2 he)
    have inside := bounds.mpr (fun e he => (every e he).1)
    exact ⟨inside,(both inside).mpr (fun e he => (every e he).2)⟩

/-- Fused wide-universe implementation. A found witness triggers the existing
word pass; the fallback consumes the bounds already computed by discovery. -/
def countFused (w c : Nat) (xs : List Nat) : Nat :=
  if xs.length≤c then w else if w≤64 then (clippedScan w 0 w (low w) (pairs c xs)).cpop.toNat else
    let es := pairs c xs
    match discover w ⟨0,w,false⟩ es with
    | .reject => 0
    | .witness e => (clippedScan w (next w e.1) (e.2-e.1) (low (e.2-e.1)) es).cpop.toNat
    | .fallback s => finishReused w s es

theorem countFused_exact (w c : Nat) (xs : List Nat) (hw : 0<w) (sorted : xs.Pairwise (· ≤ ·)) :
    countFused w c xs = (List.range w).countP (fits w c xs) := by
  by_cases small : xs.length≤c
  · simp only [countFused,small,ite_true]
    rw [←PhaseWindow.count_exact w c xs hw sorted, PhaseWindow.short_input w c xs small]
  by_cases narrow : w≤64
  · simp only [countFused,small,narrow,ite_false,ite_true]
    exact clipped_word_exact c xs hw (Nat.le_refl _) narrow sorted (fun _ hp _ => offset_lt hw hp)
  simp only [countFused,small,narrow,ite_false]
  have sound := discover_sound w ⟨0,w,false⟩ (pairs c xs)
  cases route : discover w ⟨0,w,false⟩ (pairs c xs) with
  | reject =>
    rw [route] at sound; symm; apply List.countP_eq_zero.mpr
    intro p hp valid
    have inw := List.mem_range.mp hp
    have all := (all_windows_iff xs w p c hw inw sorted).mpr ((fits_spec w c xs p).mp valid)
    exact sound p ⟨⟨Nat.zero_le _,inw⟩,fun e he => (normalized_exact w p e hw inw) ▸ all e.1 e.2 he⟩
  | witness e =>
    rw [route] at sound
    exact clipped_word_exact c xs (next_lt e.1 hw) (Nat.le_of_lt sound.2.2.1) sound.2.2.2 sorted
      (fun _ hp valid => witness_covers hw hp sorted sound.1 valid)
  | fallback s =>
    rw [route] at sound
    change finishReused w s (pairs c xs) = _
    rw [sound,reused_exact w _ hw]
    exact PhaseWindow.count_exact w c xs hw sorted

theorem countFused_eq_original (w c : Nat) (xs : List Nat) (hw : 0<w)
    (sorted : xs.Pairwise (· ≤ ·)) : countFused w c xs = count w c xs := by
  rw [countFused_exact w c xs hw sorted, count_exact w c xs hw sorted]

#guard discover 257 ⟨0,257,false⟩ [(0,65),(614,679),(1156,1157)] == .reject
#guard discover 257 ⟨0,257,false⟩ [(200,300)] == .fallback ⟨0,257,true⟩
#guard discover 257 ⟨0,257,false⟩ [(0,128),(700,709)] == .witness (700,709)

#guard countFused 257 1 [0,65,514+100,514+165,1156,1157] == 0
#guard countFused 257 1 [256,320] == 64
#guard countFused 257 1 [0,128] == 128
#guard countFused 257 1 [200,300] == 100
#guard countFused 64 1 [0,64] == 64
end AnchorMask

#print axioms AnchorMask.normalized_exact
#print axioms AnchorMask.discover_sound
#print axioms AnchorMask.clippedHoles_exact
#print axioms AnchorMask.reused_exact
#print axioms AnchorMask.countFused_exact
#print axioms AnchorMask.countFused_eq_original
