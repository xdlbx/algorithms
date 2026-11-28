import Std

/-! Standalone verification. Checked with Lean 4.36.0. -/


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

#print axioms PhaseWindow.gaps_spec
#print axioms PhaseWindow.hits_iff
#print axioms PhaseWindow.capacity_iff
#print axioms PhaseWindow.count_exact
#print axioms PhaseWindow.short_input
