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


/-! The preceding PhaseWindow namespace reproduces the project's verified interval-union,
residue, and occupancy lemmas from PhaseWindowCounter.lean. The following namespace
implements and proves the cadence transformation. Signed lift coordinates may be negative. -/
namespace CadenceFold

def bin (w p z : Int) : Int := (z-p)/w

theorem bin_mono {w p a b : Int} (hw : 0<w) (hab : a≤b) : bin w p a ≤ bin w p b :=
  Int.ediv_le_ediv hw (by omega)

theorem boundary_iff {w p a b : Int} (hw : 0<w) :
    bin w p a < bin w p b ↔ ∃ t : Int, a < p + t*w ∧ p + t*w ≤ b := by
  constructor
  · intro h
    let t := bin w p a + 1
    refine ⟨t, ?_, ?_⟩
    · have lt : (a-p)/w < t := by dsimp [t,bin]; omega
      have := (Int.ediv_lt_iff_lt_mul hw).mp lt; omega
    · have le : t ≤ (b-p)/w := by dsimp [t]; change bin w p a+1 ≤ bin w p b; omega
      have := (Int.le_ediv_iff_mul_le hw).mp le; omega
  · rintro ⟨t,lo,hi⟩
    have a' := (Int.ediv_lt_iff_lt_mul hw).mpr (show a-p < t*w by omega)
    have b' := (Int.le_ediv_iff_mul_le hw).mpr (show t*w ≤ b-p by omega)
    unfold bin; omega

theorem bin_translate {w p x k : Int} (hw : 0<w) : bin w p (x+k*w) = bin w p x+k := by
  unfold bin
  rw [show x+k*w-p = x-p + k*w by omega, Int.add_mul_ediv_right _ _ (by omega)]

theorem bin_lift {w p x : Int} (k : Nat) (hw : 0<w) :
    bin w p (x-(k:Int)*w) = bin w p x - k := by
  simpa [Int.neg_mul,Int.sub_eq_add_neg] using (bin_translate (x:=x) (p:=p) (k:=-(k:Int)) hw)

theorem step_iff {w p x y : Int} (k : Nat) (hw : 0<w) :
    bin w p x < bin w p y ↔ bin w p (x-k*w) ≤ bin w p (y-((k+1:Nat):Int)*w) := by
  rw [bin_lift k hw,bin_lift (k+1) hw]; push_cast; omega

theorem drawdown_rejects {w p lo hi : Int} (hw : 0<w) (h : w ≤ hi-lo) :
    bin w p lo < bin w p hi := by
  have mono := bin_mono (p:=p) hw (show lo+1*w ≤ hi by simpa using (show lo+w≤hi by omega))
  rw [bin_translate hw] at mono; omega

abbrev Span := Int × Int

/-- Close the current nonincreasing run. Constant runs impose no constraint. -/
def closeRun (top bottom : Int) : List Span :=
  if bottom < top then [(bottom,top)] else []

/-- Emit a single half-open forbidden arc per nonconstant maximal descending run. -/
def runsFrom (top last : Int) : List Int → List Span
  | [] => closeRun top last
  | y::ys => if y≤last then runsFrom top y ys
             else closeRun top last ++ runsFrom y y ys

def runs : List Int → List Span
  | [] => []
  | x::xs => runsFrom x x xs

def safe (w p : Int) (s : Span) : Bool := decide (bin w p s.2 ≤ bin w p s.1)

def adjacentFrom (w p x : Int) : List Int → Bool
  | [] => true
  | y::ys => decide (bin w p x ≤ bin w p y) && adjacentFrom w p y ys

def adjacent (w p : Int) : List Int → Bool
  | [] => true
  | x::xs => adjacentFrom w p x xs

private theorem close_ok {w p top last : Int} (hw : 0<w) :
    (closeRun top last).all (safe w p) = true ↔ bin w p top ≤ bin w p last := by
  by_cases h : last<top
  · simp [closeRun,h,safe]
  · simp [closeRun,h,bin_mono (p:=p) hw (show top≤last by omega)]

theorem runsFrom_exact {w p : Int} (hw : 0<w) (xs : List Int) (top last : Int) (hdesc : last ≤ top) :
    (runsFrom top last xs).all (safe w p) = true ↔
      bin w p top ≤ bin w p last ∧ adjacentFrom w p last xs = true := by
  induction xs generalizing top last with
  | nil => simpa [runsFrom,adjacentFrom] using (close_ok (p:=p) (top:=top) (last:=last) hw)
  | cons y ys ih =>
    by_cases desc : y≤last
    · have mono := bin_mono (p:=p) hw desc
      have topmono := bin_mono (p:=p) hw hdesc
      simp only [runsFrom,ite_eq_left desc,ih _ _ (Int.le_trans desc hdesc),adjacentFrom,Bool.and_eq_true,decide_eq_true_eq]
      exact ⟨fun ⟨h,a⟩ => ⟨by omega,by omega,a⟩, fun ⟨h,j,a⟩ => ⟨by omega,a⟩⟩
    · have mono := bin_mono (p:=p) hw (Int.le_of_lt (Int.lt_of_not_ge desc))
      simp [runsFrom,desc,close_ok hw,ih y y (Int.le_refl _),adjacentFrom,mono]

theorem runs_exact {w p : Int} (hw : 0<w) (zs : List Int) :
    (runs zs).all (safe w p) = true ↔ adjacent w p zs = true := by
  cases zs with
  | nil => simp [runs,adjacent]
  | cons x xs => simpa [runs,adjacent] using runsFrom_exact (p:=p) hw xs x x (Int.le_refl _)

theorem safe_iff_boundary {w p : Int} (hw : 0<w) (s : Span) :
    safe w p s = true ↔ ¬∃ t:Int, s.1 < p+t*w ∧ p+t*w ≤ s.2 := by
  rw [← boundary_iff hw]; simp [safe]

/-- Number of actual indices r+k*c below n in lane r. -/
def laneLen (n c r : Nat) : Nat := if r<n then (n-1-r)/c+1 else 0

theorem laneLen_iff {n c r k : Nat} (hc : 0<c) :
    k < laneLen n c r ↔ r+k*c < n := by
  by_cases hr : r<n
  · simp only [laneLen,ite_eq_left hr,Nat.lt_succ_iff]
    rw [Nat.le_div_iff_mul_le hc]; omega
  · simp [laneLen,hr]; omega

def lane (w : Int) (c r n : Nat) (x : Nat → Int) : List Int :=
  (List.range (laneLen n c r)).map (fun k => x (r+k*c) - (k:Int)*w)

private theorem adjacent_local (w p : Int) (zs : List Int) :
    adjacent w p zs = true ↔
      ∀ i (hi : i+1 < zs.length), bin w p zs[i] ≤ bin w p zs[i+1] := by
  induction zs with
  | nil => simp [adjacent]
  | cons x xs ih =>
    cases xs with
    | nil => simp [adjacent,adjacentFrom]
    | cons y ys =>
      change (decide (bin w p x ≤ bin w p y) && adjacent w p (y::ys)) = true ↔ _
      rw [Bool.and_eq_true,decide_eq_true_eq,ih]
      constructor
      · rintro ⟨xy,tail⟩ i hi
        cases i with
        | zero => exact xy
        | succ j => exact tail j (by simpa using hi)
      · intro h
        exact ⟨h 0 (by simp), fun j hj => h (j+1) (by simpa using hj)⟩

/-- The conjunction of all folded chains is exactly the strict c-step test on the original indices. -/
theorem all_lanes_exact {w p : Int} (hw : 0<w) {n c : Nat} (hc : 0<c) (x : Nat → Int) :
    ((List.range c).all (fun r => (runs (lane w c r n x)).all (safe w p))) = true ↔
      ∀ i, i+c < n → bin w p (x i) < bin w p (x (i+c)) := by
  simp only [List.all_eq_true,List.mem_range,runs_exact hw,adjacent_local,
    lane,List.length_map,List.length_range,List.getElem_map,List.getElem_range]
  constructor
  · intro h i hi
    let r := i%c
    let k := i/c
    have hri : r+k*c = i := Nat.mod_add_div' i c
    have hj : r+(k+1)*c = i+c := by rw [Nat.add_mul,Nat.one_mul]; omega
    have e := h r (Nat.mod_lt i hc) k ((laneLen_iff hc).mpr (by omega))
    rw [hri,hj] at e
    exact (step_iff k hw).mpr e
  · intro h r _hr k hk
    have hj : r+(k+1)*c = r+k*c+c := by rw [Nat.add_mul,Nat.one_mul]; omega
    have hi := (laneLen_iff hc).mp hk
    rw [hj] at hi ⊢
    exact (step_iff k hw).mp (h (r+k*c) hi)

end CadenceFold

namespace CadenceFold

/-- Signed floor bins and the original phase-boundary convention agree exactly on natural keys. -/
theorem natural_arc {w p x y : Nat} (hw : 0<w) (hp : p<w) :
    (PhaseWindow.classify w x y).accept p = true ↔ bin w p x < bin w p y := by
  rw [PhaseWindow.hits_iff _ _ _ _ hw hp, boundary_iff (by omega)]
  constructor
  · rintro ⟨z,l,r,hm⟩
    have eq := Nat.mod_add_div' z w
    rw [hm] at eq
    have eqI := congrArg Int.ofNat eq
    change (p:Int) + (z/w:Nat)*(w:Int) = z at eqI
    exact ⟨(z/w:Nat),by omega,by omega⟩
  · rintro ⟨k,l,r⟩
    let z : Int := p+k*w
    have nonneg : 0 ≤ z := by dsimp [z]; omega
    have back : (z.toNat:Int) = z := Int.toNat_of_nonneg nonneg
    have eq : z % (w:Int) = p := by
      dsimp [z]; rw [Int.add_mul_emod_self_right, Int.emod_eq_of_lt (by omega) (by omega)]
    have cast : ((z.toNat%w:Nat):Int) = p := by change (z.toNat:Int)%(w:Int)=p; rw [back,eq]
    exact ⟨z.toNat,by dsimp [z] at back; omega,by dsimp [z] at back; omega,by omega⟩

def keyAt (xs : List Nat) (i : Nat) : Int := (xs[i]?.getD 0 : Nat)

theorem original_iff {w p c : Nat} (hw : 0<w) (hp : p<w)
    (xs : List Nat) (hs : xs.Pairwise (· ≤ ·)) :
    PhaseWindow.fits w c xs p = true ↔
      ∀ i, i+c < xs.length → bin w p (keyAt xs i) < bin w p (keyAt xs (i+c)) := by
  rw [PhaseWindow.fits_spec,← PhaseWindow.all_windows_iff _ _ _ _ hw hp hs]
  constructor
  · intro good i hi
    have hi' : i<xs.length := by omega
    have hit := good xs[i] xs[i+c] ((PhaseWindow.pairs_iff _ _ _ _).mpr
      ⟨i,List.getElem?_eq_getElem hi',List.getElem?_eq_getElem hi⟩)
    simpa [keyAt,List.getElem?_eq_getElem hi',List.getElem?_eq_getElem hi] using (natural_arc hw hp).mp hit
  · intro good a b hab
    obtain ⟨i,ha,hb⟩ := (PhaseWindow.pairs_iff _ _ _ _).mp hab
    have hi := (List.getElem?_eq_some_iff.mp hb).1
    simpa [keyAt,ha,hb] using (natural_arc (x:=a) (y:=b) hw hp).mpr
      (by simpa [keyAt,ha,hb] using good i hi)

/-- One contiguous signed descent projects either to a full period or to a circular interval. -/
def arc (w : Nat) (s : Span) : PhaseWindow.Arc :=
  let start := (s.1 % (w:Int)).toNat
  PhaseWindow.classify w start (start + (s.2-s.1).toNat)

theorem arc_exact {w p : Nat} (hw : 0<w) (hp : p<w) (s : Span) :
    (arc w s).accept p = true ↔ bin w p s.1 < bin w p s.2 := by
  rw [arc,natural_arc hw hp]
  have pos : 0<(w:Int) := by omega
  have hmod := Int.emod_nonneg s.1 (b:=(w:Int)) (by omega)
  have repr := Int.emod_add_ediv_mul s.1 (w:Int)
  have castlo := Int.toNat_of_nonneg hmod
  by_cases h : s.1≤s.2
  · have d := Int.toNat_of_nonneg (show 0≤s.2-s.1 by omega)
    rw [Int.natCast_add,castlo,d]
    have a := bin_translate (p:=(p:Int)) (x:=s.1%(w:Int)) (k:=s.1/(w:Int)) pos
    have b := bin_translate (p:=(p:Int)) (x:=s.1%(w:Int)+(s.2-s.1)) (k:=s.1/(w:Int)) pos
    rw [repr] at a
    rw [show s.1%(w:Int)+(s.2-s.1)+s.1/(w:Int)*(w:Int)=s.2 by omega] at b
    omega
  · have d : (s.2-s.1).toNat=0 := by omega
    have rev := bin_mono (p:=(p:Int)) pos (show s.2≤s.1 by omega)
    simp [d]; omega

/-- Half-open exclusions on [0,w), consumed directly by the prior verified interval-union sweep. -/
def holes (w : Nat) : PhaseWindow.Arc → List PhaseWindow.Interval
  | .all => [(0,w)]
  | .empty => []
  | .inside l r => [(l,r)]
  | .outside l r => [(0,l),(r,w)]

theorem holes_exact (w p : Nat) (hp : p<w) (a : PhaseWindow.Arc) :
    PhaseWindow.avoids (holes w a) p = true ↔ a.accept p = false := by
  cases a <;> simp [holes,PhaseWindow.avoids,PhaseWindow.Arc.accept,hp] <;> omega

def foldedSpans (w c : Nat) (xs : List Nat) : List Span :=
  (List.range (min c xs.length)).flatMap (fun r => runs (lane w c r xs.length (keyAt xs)))

private theorem folded_exact {w c p : Nat} (hw : 0<w) (hc : 0<c) (hp : p<w)
    (xs : List Nat) (hs : xs.Pairwise (· ≤ ·)) :
    (foldedSpans w c xs).all (safe w p) = true ↔ PhaseWindow.fits w c xs p = true := by
  rw [original_iff hw hp xs hs,← all_lanes_exact (by omega) hc]
  simp only [foldedSpans,List.all_eq_true,List.mem_flatMap,List.mem_range]
  constructor
  · intro h r hr z hz
    by_cases short : r < xs.length
    · exact h _ ⟨r,by omega,hz⟩
    · simp [lane,laneLen,short,runs] at hz
  · rintro h z ⟨r,hr,hz⟩
    exact h r (by omega) z hz

/-- Project and union folded exclusions without enumerating the w offsets. -/
def sweep (w : Nat) (spans : List Span) : Nat :=
  let excluded := spans.flatMap (fun s => holes w (arc w s))
  PhaseWindow.uncovered 0 w excluded

theorem sweep_exact {w : Nat} (hw : 0<w) (spans : List Span) :
    sweep w spans = (List.range w).countP (fun p : Nat => spans.all (safe w p)) := by
  rw [sweep,PhaseWindow.uncovered_spec]
  have e : PhaseWindow.interval 0 w = List.range w := by simp [PhaseWindow.interval,List.range_eq_range']
  rw [e]
  apply List.countP_congr
  intro p hp
  have bound := List.mem_range.mp hp
  simp only [PhaseWindow.avoids,List.all_eq_true,List.mem_flatMap,decide_eq_true_eq]
  constructor
  · intro h s mem
    have ha : PhaseWindow.avoids (holes w (arc w s)) p = true := by
      apply List.all_eq_true.mpr
      intro t ht
      exact decide_eq_true (h t ⟨s,mem,ht⟩)
    have hn := (holes_exact _ _ bound _).mp ha
    have neg : ¬ (arc w s).accept p = true := by simp [hn]
    rw [arc_exact hw bound] at neg
    simp [safe]; omega
  · rintro h t ⟨s,mem,ht⟩
    have sk := h s mem
    have neg : ¬ (arc w s).accept p = true := by
      rw [arc_exact hw bound]; simpa [safe] using sk
    have ha := (holes_exact _ _ bound _).mpr (Bool.eq_false_iff.mpr neg)
    exact of_decide_eq_true ((List.all_eq_true.mp ha) t ht)

def count (w c : Nat) (xs : List Nat) : Nat := sweep w (foldedSpans w c xs)

theorem count_exact {w c : Nat} (hw : 0<w) (hc : 0<c) (xs : List Nat)
    (hs : xs.Pairwise (· ≤ ·)) :
    count w c xs = (List.range w).countP (PhaseWindow.fits w c xs) := by
  rw [count,sweep_exact hw]
  apply List.countP_congr
  intro p hp
  exact folded_exact hw hc (List.mem_range.mp hp) xs hs

theorem agrees_with_phase_window {w c : Nat} (hw : 0<w) (hc : 0<c) (xs : List Nat)
    (hs : xs.Pairwise (· ≤ ·)) : count w c xs = PhaseWindow.count w c xs := by
  rw [count_exact hw hc xs hs,PhaseWindow.count_exact _ _ _ hw hs]

end CadenceFold

namespace CadenceFold

/-- Group everything up to a new strict coordinate maximum. Only the least
visited point and that record maximum are required to represent this excursion. -/
def peakRunsFrom (top low : Int) : List Int → List Span
  | [] => closeRun top low
  | y::ys => if y ≤ top then peakRunsFrom top (min low y) ys
             else closeRun top low ++ peakRunsFrom y y ys

def peakRuns : List Int → List Span
  | [] => []
  | x::xs => peakRunsFrom x x xs

theorem peakRunsFrom_exact {w p : Int} (hw : 0<w) (xs : List Int) (top low last : Int)
    (hl : low≤last) (hh : last≤top) :
    (peakRunsFrom top low xs).all (safe w p) = true ↔
      bin w p top ≤ bin w p low ∧ adjacentFrom w p last xs = true := by
  induction xs generalizing top low last with
  | nil => simpa [peakRunsFrom,adjacentFrom] using (close_ok (p:=p) (top:=top) (last:=low) hw)
  | cons y ys ih =>
    have lowlast := bin_mono (p:=p) hw hl
    have lasttop := bin_mono (p:=p) hw hh
    by_cases inside : y≤top
    · have ytop := bin_mono (p:=p) hw inside
      have hmin : bin w p (min low y) = min (bin w p low) (bin w p y) := by
        by_cases q : low≤y
        · rw [Int.min_eq_left q,Int.min_eq_left (bin_mono hw q)]
        · have q' : y≤low := by omega
          rw [Int.min_eq_right q',Int.min_eq_right (bin_mono hw q')]
      simp only [peakRunsFrom,ite_eq_left inside,ih top (min low y) y (Int.min_le_right ..) inside,
        hmin,adjacentFrom,Bool.and_eq_true,decide_eq_true_eq]
      exact ⟨fun ⟨h,a⟩ => ⟨by omega,by omega,a⟩,fun ⟨h,j,a⟩ => ⟨by omega,a⟩⟩
    · have mono := bin_mono (p:=p) hw (show last≤y by omega)
      simp [peakRunsFrom,inside,close_ok hw,ih y y y (Int.le_refl _) (Int.le_refl _),adjacentFrom,mono]

theorem peakRuns_exact {w p : Int} (hw : 0<w) (zs : List Int) :
    (peakRuns zs).all (safe w p) = true ↔ adjacent w p zs = true := by
  cases zs with
  | nil => simp [peakRuns,adjacent]
  | cons z zs =>
    simpa [peakRuns,adjacent] using peakRunsFrom_exact (p:=p) hw zs z z z (Int.le_refl _) (Int.le_refl _)

def peakSpans (w c : Nat) (xs : List Nat) : List Span :=
  (List.range (min c xs.length)).flatMap (fun r => peakRuns (lane w c r xs.length (keyAt xs)))

theorem peakSpans_exact {w c p : Nat} (hw : 0<w) (hc : 0<c) (hp : p<w)
    (xs : List Nat) (hs : xs.Pairwise (· ≤ ·)) :
    (peakSpans w c xs).all (safe w p) = true ↔ PhaseWindow.fits w c xs p = true := by
  rw [← folded_exact hw hc hp xs hs]
  simp only [peakSpans,foldedSpans,List.all_flatMap,List.all_eq_true,peakRuns_exact (by omega : 0<(w:Int)),
    runs_exact (by omega : 0<(w:Int))]

def countPeaks (w c : Nat) (xs : List Nat) : Nat := sweep w (peakSpans w c xs)

theorem countPeaks_exact {w c : Nat} (hw : 0<w) (hc : 0<c) (xs : List Nat)
    (hs : xs.Pairwise (· ≤ ·)) :
    countPeaks w c xs = (List.range w).countP (PhaseWindow.fits w c xs) := by
  rw [countPeaks,sweep_exact hw]
  apply List.countP_congr
  intro p hp
  exact peakSpans_exact hw hc (List.mem_range.mp hp) xs hs

theorem peaks_agree_with_phase_window {w c : Nat} (hw : 0<w) (hc : 0<c) (xs : List Nat)
    (hs : xs.Pairwise (· ≤ ·)) : countPeaks w c xs = PhaseWindow.count w c xs := by
  rw [countPeaks_exact hw hc xs hs,PhaseWindow.count_exact _ _ _ hw hs]

/-- Each original c-index edge increases the integer bucket rank by at least one. -/
theorem distant_rank {x : Nat → Int} {w p : Int} {n c : Nat}
    (h : ∀ i, i+c<n → bin w p (x i) < bin w p (x (i+c))) (i k : Nat)
    (bound : i+k*c<n) : bin w p (x i) + k ≤ bin w p (x (i+k*c)) := by
  induction k with
  | zero => simp
  | succ k ih =>
    rw [Nat.succ_mul,← Nat.add_assoc] at bound ⊢
    have prev := ih (by omega)
    have step := h (i+k*c) bound
    push_cast; omega

/-- Endpoints alone can certify an impossible query. The intervening steps may
increase or decrease in the lifted frame. Every integer phase is ruled out. -/
theorem distant_certificate {w c : Nat} (hw : 0<w) (xs : List Nat)
    (hs : xs.Pairwise (· ≤ ·)) (i k : Nat) (bound : i+k*c < xs.length)
    (lag : (w:Int) ≤ (k:Int)*w - (keyAt xs (i+k*c)-keyAt xs i))
    (p : Nat) (hp : p<w) : PhaseWindow.fits w c xs p = false := by
  apply Bool.eq_false_iff.mpr
  intro good
  have le := distant_rank ((original_iff hw hp xs hs).mp good) i k bound
  have decline := drawdown_rejects (w:=(w:Int)) (p:=(p:Int))
    (lo:=keyAt xs (i+k*c)-(k:Int)*w) (hi:=keyAt xs i) (by omega) (by omega)
  rw [bin_lift k (by omega)] at decline
  omega

theorem countPeaks_zero_of_certificate {w c : Nat} (hw : 0<w) (hc : 0<c)
    (xs : List Nat) (hs : xs.Pairwise (· ≤ ·)) (i k : Nat) (bound : i+k*c < xs.length)
    (lag : (w:Int) ≤ (k:Int)*w - (keyAt xs (i+k*c)-keyAt xs i)) :
    countPeaks w c xs = 0 := by
  rw [countPeaks_exact hw hc xs hs]
  apply List.countP_eq_zero.mpr
  intro p hp
  simp [distant_certificate hw xs hs i k bound lag p (List.mem_range.mp hp)]

/-- Lindley's scalar recurrence, derived exactly from the running high watermark. -/
theorem lag_recurrence (peak current gap w : Int) :
    max peak (current+gap-w) - (current+gap-w) = max 0 ((peak-current)+w-gap) := by omega

end CadenceFold

namespace CadenceFold

theorem single_excursion (top low : Int) (zs : List Int) (atMost : ∀ z ∈ zs, z ≤ top) :
    peakRunsFrom top low zs = closeRun top (zs.foldl min low) := by
  induction zs generalizing low with
  | nil => rfl
  | cons y ys ih =>
    have inside := atMost y (by simp)
    simp only [peakRunsFrom,ite_eq_left inside,List.foldl_cons]
    exact ih _ (fun z hz => atMost z (by simp [hz]))

private theorem fold_min_le (zs : List Int) (top : Int) : zs.foldl min top ≤ top := by
  induction zs generalizing top with
  | nil => exact Int.le_refl _
  | cons y ys ih => exact Int.le_trans (ih _) (Int.min_le_left ..)

/-- One record peak and one minimum determine the entire excursion, including
any number of intermediate recoveries below or equal to the opening peak. -/
theorem excursion_iff_same_bin {w p : Int} (hw : 0<w) (top : Int) (zs : List Int)
    (atMost : ∀ z ∈ zs, z ≤ top) :
    adjacent w p (top::zs) = true ↔ bin w p (zs.foldl min top) = bin w p top := by
  rw [← peakRuns_exact hw,peakRuns,single_excursion _ _ _ atMost,close_ok hw]
  have mono := bin_mono (p:=p) hw (fold_min_le zs top)
  omega

/- A nonmonotone excursion and a record-height reset. -/
#guard peakRuns [20,15,19,13,20,23,21,22] == [(13,20),(21,23)]
#guard runs [20,15,19,13,20,23,21,22] == [(15,20),(13,19),(21,23)]
#guard countPeaks 4 1 [0,3,7] == 3
#guard countPeaks 1000000000000 2 [4,4,4] == 0
#guard countPeaks 19 3 [] == 19
#guard countPeaks 999 7 [0,2,3] == 999

end CadenceFold

namespace CadenceFold

def probe (w c : Nat) (xs : List Nat) (q : Nat × Nat) : Span :=
  (keyAt xs (q.1+q.2*c) - (q.2:Int)*w, keyAt xs q.1)

theorem probe_necessary {w c p : Nat} (hw : 0<w) (hp : p<w) (xs : List Nat)
    (hs : xs.Pairwise (· ≤ ·)) (q : Nat × Nat) (bound : q.1+q.2*c < xs.length)
    (feasible : PhaseWindow.fits w c xs p = true) : safe w p (probe w c xs q) = true := by
  have h := distant_rank ((original_iff hw hp xs hs).mp feasible) q.1 q.2 bound
  simp only [probe,safe,decide_eq_true_eq,bin_lift q.2 (by omega : 0<(w:Int))]
  omega

/-- Sparse endpoint constraints give an upper bound on the true answer. This
statement only requires the supplied probes to be legal, regardless of how
they were chosen, their overlaps, duplicates, or order. -/
theorem sampled_upper_bound {w c : Nat} (hw : 0<w) (xs : List Nat)
    (hs : xs.Pairwise (· ≤ ·)) (qs : List (Nat × Nat))
    (legal : ∀ q ∈ qs, q.1+q.2*c < xs.length) :
    PhaseWindow.count w c xs ≤ sweep w (qs.map (probe w c xs)) := by
  rw [PhaseWindow.count_exact w c xs hw hs,sweep_exact hw]
  apply List.countP_mono_left
  intro p hp valid
  apply List.all_eq_true.mpr
  rintro s h
  obtain ⟨q,mem,rfl⟩ := List.mem_map.mp h
  exact probe_necessary hw (List.mem_range.mp hp) xs hs q (legal _ mem) valid

theorem sampled_cover_rejects {w c : Nat} (hw : 0<w) (xs : List Nat)
    (hs : xs.Pairwise (· ≤ ·)) (qs : List (Nat × Nat))
    (legal : ∀ q ∈ qs, q.1+q.2*c < xs.length)
    (cover : sweep w (qs.map (probe w c xs)) = 0) : PhaseWindow.count w c xs = 0 := by
  have := sampled_upper_bound hw xs hs qs legal
  omega

private theorem complement_arcs {w a p : Nat} (ha : 0<a) (ha' : a<w) (hp : p<w) :
    ((PhaseWindow.classify w 0 a).accept p = true ↔ 0<p ∧ p≤a) ∧
    ((PhaseWindow.classify w (2*w+a) (3*w)).accept p = true ↔ p=0 ∨ a<p) := by
  have hw : 0<w := by omega
  have hi : 3*w-(2*w+a)=w-a := by omega
  simp only [PhaseWindow.classify_spec _ _ _ _ hw hp,PhaseWindow.distance,Nat.zero_mod,
    Nat.sub_zero,Nat.mul_add_mod_self_right,Nat.mod_eq_of_lt ha',hi]
  by_cases pz : 0 < p <;> by_cases ap : a < p <;> simp [pz,ap] <;> omega

/-- Two separated positive-length arcs can jointly rule out every phase.
The first chosen pair permits phase a, and the last permits phase 0. -/
theorem complementary_pair_certificate {w a : Nat} (ha : 0<a) (ha' : a<w) :
    PhaseWindow.count w 1 [0,a,2*w+a,3*w] = 0 ∧
    (PhaseWindow.classify w 0 a).accept a = true ∧
    (PhaseWindow.classify w (2*w+a) (3*w)).accept 0 = true := by
  have hw : 0<w := by omega
  have sorted : [0,a,2*w+a,3*w].Pairwise (· ≤ ·) := by simp; omega
  refine ⟨?_,(complement_arcs ha ha' ha').1.mpr ⟨ha,Nat.le_refl _⟩,
    (complement_arcs ha ha' hw).2.mpr (Or.inl rfl)⟩
  rw [PhaseWindow.count_exact _ _ _ hw sorted]
  apply List.countP_eq_zero.mpr
  intro p hp valid
  have hb := List.mem_range.mp hp
  have h := (PhaseWindow.all_windows_iff _ _ _ _ hw hb sorted).mpr
    ((PhaseWindow.fits_spec _ _ _ _).mp valid)
  have first := (complement_arcs ha ha' hb).1.mp (h 0 a (by simp [PhaseWindow.pairs]))
  have last := (complement_arcs ha ha' hb).2.mp (h (2*w+a) (3*w) (by simp [PhaseWindow.pairs]))
  omega

/-- No single choice of two actual observations in that parametric example
has full-width drawdown, including the longest-range pair. -/
theorem complementary_no_single_drawdown {w a : Nat} (ha : 0<a) (ha' : a<w)
    (i k : Nat) (bound : i+k < 4) :
    (k:Int)*w - (keyAt [0,a,2*w+a,3*w] (i+k)-keyAt [0,a,2*w+a,3*w] i) < w := by
  have hi : i=0 ∨ i=1 ∨ i=2 ∨ i=3 := by omega
  have hk : k=0 ∨ k=1 ∨ k=2 ∨ k=3 := by omega
  rcases hi with rfl | rfl | rfl | rfl <;> rcases hk with rfl | rfl | rfl | rfl <;>
    simp_all [keyAt] <;> omega

end CadenceFold

namespace CadenceFold

/-- Every phase in the residue arc of a sampled endpoint pair is impossible,
including when the arc covers just part of a period. -/
theorem sampled_arc_rejects {w c p : Nat} (hw : 0<w) (hp : p<w) (xs : List Nat)
    (hs : xs.Pairwise (· ≤ ·)) (q : Nat × Nat) (bound : q.1+q.2*c < xs.length)
    (bad : (arc w (probe w c xs q)).accept p = true) :
    PhaseWindow.fits w c xs p = false := by
  apply Bool.eq_false_iff.mpr
  intro ok
  have weak := probe_necessary hw hp xs hs q bound ok
  have strict := (arc_exact hw hp _).mp bad
  simp [safe] at weak
  omega

end CadenceFold

#print axioms CadenceFold.boundary_iff
#print axioms CadenceFold.step_iff
#print axioms CadenceFold.drawdown_rejects
#print axioms CadenceFold.runs_exact
#print axioms CadenceFold.safe_iff_boundary
#print axioms CadenceFold.all_lanes_exact
#print axioms CadenceFold.natural_arc
#print axioms CadenceFold.original_iff
#print axioms CadenceFold.arc_exact
#print axioms CadenceFold.holes_exact
#print axioms CadenceFold.sweep_exact
#print axioms CadenceFold.count_exact
#print axioms CadenceFold.agrees_with_phase_window
#print axioms CadenceFold.peakRunsFrom_exact
#print axioms CadenceFold.peakRuns_exact
#print axioms CadenceFold.peakSpans_exact
#print axioms CadenceFold.countPeaks_exact
#print axioms CadenceFold.peaks_agree_with_phase_window
#print axioms CadenceFold.distant_rank
#print axioms CadenceFold.distant_certificate
#print axioms CadenceFold.countPeaks_zero_of_certificate
#print axioms CadenceFold.lag_recurrence
#print axioms CadenceFold.single_excursion
#print axioms CadenceFold.excursion_iff_same_bin
#print axioms CadenceFold.probe_necessary
#print axioms CadenceFold.sampled_upper_bound
#print axioms CadenceFold.sampled_cover_rejects
#print axioms CadenceFold.complementary_pair_certificate
#print axioms CadenceFold.complementary_no_single_drawdown
#print axioms CadenceFold.sampled_arc_rejects
