import Std

/-! Counts occurrences, including duplicate timestamps. Positive widths and integer
phases are used throughout. Bin 0 is the fictitious predecessor of the first aligned bin. -/
namespace RankRasterProfile

def aligned (w x : Nat) : Nat := x/w+1
def bucket (w p x : Nat) : Nat := x/w + (if p ≤ x%w then 1 else 0)
def occ (label : Nat → Nat) (xs : List Nat) (b : Nat) := (xs.map label).count b
theorem bucket_floor {w p : Nat} (hw : 0<w) (hp : p<w) (x : Nat) :
    (bucket w p x : Int) = ((x:Int)-p)/(w:Int)+1 := by
  have pos : (0:Int)<w := by omega
  have rem := Nat.mod_lt x hw
  have h := Nat.mod_add_div' x w
  have hI : ((x%w:Nat):Int)+((x/w:Nat):Int)*w=x := congrArg Int.ofNat h
  let q : Int := (x/w:Nat)
  have low : (0:Int)≤(x%w:Nat) := by omega
  change ((x%w:Nat):Int)+q*w=x at hI
  have repr : (x:Int)-p = (((x%w:Nat):Int)-p)+q*w := by omega
  rw [repr,Int.add_mul_ediv_right _ _ (by omega)]
  by_cases hh : p≤x%w
  · have val : (((x%w:Nat):Int)-p)/(w:Int)=0 :=
      Int.ediv_eq_zero_of_lt (by omega) (by omega)
    simp only [bucket,ite_eq_left hh,Int.natCast_add,Int.natCast_one,val,Int.zero_add]; rfl
  · have nneg := (Int.le_ediv_iff_mul_le pos).mpr
        (show (-1:Int)*(w:Int) ≤ ((x%w:Nat):Int)-p by simp; omega)
    have nzero := (Int.ediv_lt_iff_lt_mul pos).mpr
      (show ((x%w:Nat):Int)-p < 0*(w:Int) by simp; omega)
    have one : (((x%w:Nat):Int)-p)/(w:Int)= -1 := by omega
    simp only [bucket,ite_eq_right hh,Nat.add_zero,one]
    change q= -1+q+1; omega

def keys (w : Nat) (xs : List Nat) : List Nat :=
  xs.flatMap (fun x => [aligned w x-1, aligned w x])
def supremum (f : Nat → Nat) (is : List Nat) : Nat := (is.map f).foldr max 0

theorem sup_le (f : Nat → Nat) (is : List Nat) (v : Nat) :
    supremum f is ≤ v ↔ ∀ i ∈ is, f i ≤ v := by
  induction is with
  | nil => simp [supremum]
  | cons x xs ih =>
    change max (f x) (supremum f xs) ≤ v ↔ _
    simp [Nat.max_le,ih]

def peak (w p : Nat) (xs : List Nat) := supremum (occ (bucket w p) xs) (keys w xs)

theorem peak_le_iff (w p : Nat) (xs : List Nat) (v : Nat) :
    peak w p xs ≤ v ↔ ∀ j, occ (bucket w p) xs j ≤ v := by
  rw [peak,sup_le]
  constructor
  · intro h j
    by_cases yes : j ∈ keys w xs
    · exact h j yes
    · have absent : j ∉ xs.map (bucket w p) := by
        rintro mem
        obtain ⟨x,hx,rfl⟩ := List.mem_map.mp mem
        apply yes
        apply List.mem_flatMap.mpr
        refine ⟨x,hx,?_⟩
        by_cases hp : p≤x%w <;> simp [aligned,bucket,hp]
      simp [occ,List.count_eq_zero_of_not_mem absent]
  · exact fun h j _ => h j

/-- Strict rank at a signed integer boundary. Keeping the boundary signed
automatically includes the partial bin before the origin. -/
def rank (xs : List Nat) (t : Int) := xs.countP (fun (x : Nat) => decide ((x:Int)<t))
def boundary (w p j : Nat) : Int := p+((j:Int)-1)*w

theorem bucket_interval {w p : Nat} (hw : 0<w) (hp : p<w) (x j : Nat) :
    bucket w p x=j ↔ boundary w p j ≤ x ∧ (x:Int)<boundary w p j+w := by
  have pos : (0:Int)<w := by omega
  have floor := bucket_floor hw hp x
  have lower := Int.le_ediv_iff_mul_le (a:=(j:Int)-1) (b:=(x:Int)-p) pos
  have upper := Int.ediv_lt_iff_lt_mul (a:=(x:Int)-p) (b:=(j:Int)) pos
  simp only [boundary,Int.sub_mul,Int.one_mul]
  simp only [Int.sub_mul,Int.one_mul] at lower
  omega

/-- Adjacent rank differences give the complete occupancy, including ties on
either boundary. The proof works for every finite list, in any order. -/
theorem adjacent_rank {w p : Nat} (hw : 0<w) (hp : p<w) (xs : List Nat) (j : Nat) :
    rank xs (boundary w p j) + occ (bucket w p) xs j = rank xs (boundary w p j+w) := by
  induction xs with
  | nil => simp [rank,occ]
  | cons x xs ih =>
    have eq := bucket_interval hw hp x j
    have order : boundary w p j < boundary w p j + w := by omega
    by_cases lo : (x:Int)<boundary w p j
    · have hi : (x:Int)<boundary w p j+w := by omega
      have miss : bucket w p x ≠ j := fun h => by have z:=eq.mp h; omega
      simp [rank,occ,lo,hi,miss] at ih ⊢
      omega
    · by_cases hi : (x:Int)<boundary w p j+w
      · have yes : bucket w p x=j := eq.mpr ⟨by omega,hi⟩
        simp [rank,occ,lo,hi,yes] at ih ⊢
        omega
      · have miss : bucket w p x ≠ j := fun h => by have z:=eq.mp h; omega
        simpa [rank,occ,lo,hi,miss] using ih

def rasterPeak (w p : Nat) (xs : List Nat) :=
  supremum (fun j => rank xs (boundary w p j+w) - rank xs (boundary w p j)) (keys w xs)

theorem raster_exact {w p : Nat} (hw : 0<w) (hp : p<w) (xs : List Nat) :
    rasterPeak w p xs = peak w p xs := by
  have eq : (fun j => rank xs (boundary w p j+w)-rank xs (boundary w p j)) =
      occ (bucket w p) xs := by
    funext j
    have h := adjacent_rank hw hp xs j
    omega
  simp [rasterPeak,peak,eq]

theorem histogram_exact {w : Nat} (hw : 0<w) (xs : List Nat) (m : Nat) :
    (List.range w).countP (fun p => decide (rasterPeak w p xs=m)) =
    (List.range w).countP (fun p => decide (peak w p xs=m)) := by
  apply List.countP_congr
  intro p hp
  simp [raster_exact hw (List.mem_range.mp hp)]

/-- Last write to an occupied coordinate and zero at an empty coordinate.
Indices are one-based, leaving zero as the empty sentinel. -/
def lastWrite (start : Nat) : List Nat → Nat → Nat
  | [], _ => 0
  | x::xs, tick =>
    let result := lastWrite (start+1) xs tick
    if result=0 then (if tick=x+1 then start+1 else 0) else result

/-- All writes that reach the same tick are ordered by rank, so retained last
write equals their maximum. Both sides account for every repeated key. -/
theorem lastWrite_le_iff (start : Nat) (xs : List Nat) (tick m : Nat) :
    lastWrite start xs tick ≤ m ↔
      ∀ (i : Nat) (h : i<xs.length), tick=xs[i]+1 → start+i+1≤m := by
  induction xs generalizing start with
  | nil => simp [lastWrite]
  | cons x xs ih =>
    have shift := ih (start+1)
    have pos (q : Nat) (xs : List Nat) (tick : Nat) :
        lastWrite q xs tick=0 ∨ q<lastWrite q xs tick := by
      clear shift ih
      induction xs generalizing q with
      | nil => simp [lastWrite]
      | cons y ys ind =>
        obtain hz|hp := ind (q+1)
        · rw [lastWrite,ite_eq_left hz]
          by_cases ht : tick=y+1 <;> simp [ht]
        · have nz : lastWrite (q+1) ys tick ≠ 0 := by omega
          simp [lastWrite,nz];omega
    constructor
    · intro up i hi hit
      cases i with
      | zero =>
        have eq : tick=x+1 := by simpa using hit
        cases pos (start+1) xs tick with
        | inl z => rw [lastWrite,ite_eq_left z,ite_eq_left eq] at up; simpa using up
        | inr h =>
          have nz : lastWrite (start+1) xs tick ≠ 0 := by omega
          simp [lastWrite,nz] at up
          omega
      | succ i =>
        have hj : i<xs.length := by simpa using hi
        have alloc : lastWrite (start+1) xs tick ≤ m := by
          by_cases z : lastWrite (start+1) xs tick=0
          · omega
          · simpa [lastWrite,z] using up
        have k := shift.mp alloc i hj (by simpa using hit)
        omega
    · intro all
      have previous : lastWrite (start+1) xs tick ≤ m := by
        apply shift.mpr
        intro i hi hit
        have q := all (i+1) (by simpa using hi) (by simpa using hit)
        omega
      by_cases z : lastWrite (start+1) xs tick=0
      · by_cases hx : tick=x+1
        · have q := all 0 (by simp) (by simpa using hx)
          rw [lastWrite,ite_eq_left z,ite_eq_left hx]; simpa using q
        · simp [lastWrite,z,hx]
      · simpa [lastWrite,z] using previous

/-- Inclusive prefix maximum of the last-write array, through site t. -/
def forwardMax (xs : List Nat) (t : Nat) :=
  supremum (lastWrite 0 xs) (List.range (t+1))

theorem forwardMax_le_iff (xs : List Nat) (t m : Nat) :
    forwardMax xs t ≤ m ↔ ∀ (i : Nat) (h : i<xs.length), xs[i]<t → i+1≤m := by
  rw [forwardMax,sup_le]
  constructor
  · intro up i hi hx
    have mem : xs[i]+1 ∈ List.range (t+1) := List.mem_range.mpr (by omega)
    simpa using (lastWrite_le_iff 0 xs (xs[i]+1) m).mp (up _ mem) i hi rfl
  · intro up tick ht
    apply (lastWrite_le_iff 0 xs tick m).mpr
    intro i hi eq
    have h := List.mem_range.mp ht
    simpa using up i hi (by omega)

theorem sorted_rank_le_iff (xs : List Nat) (sorted : xs.Pairwise (·≤·)) (t m : Nat) :
    rank xs t ≤ m ↔ ∀ (i : Nat) (h : i<xs.length), xs[i]<t → i+1≤m := by
  induction xs generalizing m with
  | nil => simp [rank]
  | cons x xs ih =>
    have tail := List.pairwise_cons.mp sorted
    by_cases xlt : x<t
    · have xp : (x:Int)<(t:Int) := by omega
      by_cases zm : m=0
      · subst m
        have e : rank (x::xs) t = rank xs t+1 := by simp [rank,xlt]
        constructor
        · intro z; omega
        · intro z; have bad := z 0 (by simp) (by simpa using xlt); omega
      · have smaller := ih tail.2 (m-1)
        have e : rank (x::xs) t = rank xs t+1 := by simp [rank,xlt]
        constructor
        · intro h i hi hxi
          cases i with
          | zero => omega
          | succ i =>
            have z := smaller.mp (by omega) i (by simpa using hi) (by simpa using hxi)
            omega
        · intro h
          have tailBound : rank xs t≤m-1 := by
            apply smaller.mpr
            intro i hi hx
            have z:=h (i+1) (by simpa using hi) (by simpa using hx)
            omega
          omega
    · have none : ∀ y ∈ x::xs, ¬ (y:Int)<(t:Int) := by
        intro y hy
        rcases List.mem_cons.mp hy with rfl|hy
        · omega
        · have le := tail.1 y hy
          omega
      have r : rank (x::xs) t=0 := List.countP_eq_zero.mpr (by
        intro y hy
        simpa using none y hy)
      constructor
      · intro _ i hi hx
        have no := none _ (List.getElem_mem hi)
        omega
      · intro _;omega

/-- The indexed scatter followed by carry reconstructs the strict prefix
rank exactly at every integer site, provided inputs are sorted. -/
theorem overwrite_forward_exact (xs : List Nat) (hs : xs.Pairwise (·≤·)) (t : Nat) :
    forwardMax xs t=rank xs t := by
  apply Nat.le_antisymm
  · exact (forwardMax_le_iff xs t _).mpr ((sorted_rank_le_iff xs hs t _).mp (Nat.le_refl _))
  · exact (sorted_rank_le_iff xs hs t _).mpr ((forwardMax_le_iff xs t _).mp (Nat.le_refl _))

/-- A finite raster starts at tick zero and ends at an entire width row
strictly beyond the last key. These are the only cells required. -/
theorem finite_rows_exact {w p rows : Nat} (hw : 0<w) (hp : p<w)
    (xs : List Nat) (cover : ∀ x∈xs, x<rows*w) :
    supremum (fun j => rank xs (boundary w p j+w)-rank xs (boundary w p j))
      (List.range (rows+1)) = peak w p xs := by
  have eq (j : Nat) :
      rank xs (boundary w p j+w)-rank xs (boundary w p j)=occ (bucket w p) xs j := by
    have h:=adjacent_rank hw hp xs j;omega
  have outside (j : Nat) (h : rows<j) : occ (bucket w p) xs j=0 := by
    apply List.count_eq_zero_of_not_mem
    intro mem
    obtain ⟨x,hx,val⟩ := List.mem_map.mp mem
    have lo := ((bucket_interval hw hp x j).mp val).1
    have m : (rows:Int)*w ≤ ((j:Int)-1)*w :=
      Int.mul_le_mul_of_nonneg_right (by omega) (by omega)
    have right : (x:Int)<(rows:Int)*w := by exact_mod_cast cover x hx
    unfold boundary at lo
    omega
  apply Nat.le_antisymm
  · apply (sup_le _ _ _).mpr
    intro j _
    rw [eq]
    exact (peak_le_iff w p xs _).mp (Nat.le_refl _) j
  · apply (peak_le_iff w p xs _).mpr
    intro j
    by_cases hj : j<rows+1
    · rw [←eq]
      exact (sup_le (fun j => rank xs (boundary w p j+w)-rank xs (boundary w p j)) _ _).mp (Nat.le_refl _) j (List.mem_range.mpr hj)
    · rw [outside j (by omega)]
      omega

theorem edge_ranks {w p rows : Nat} (hp : p<w) (xs : List Nat)
    (cover : ∀ x∈xs, x<rows*w) :
    rank xs (boundary w p 0)=0 ∧ rank xs (p+(rows:Int)*w)=xs.length := by
  constructor
  · apply List.countP_eq_zero.mpr
    intro x _
    simp [boundary]
    omega
  · induction xs with
    | nil => simp [rank]
    | cons x xs ih =>
      have mem := cover x (by simp)
      have bound : (x:Int)<(rows:Int)*w := by exact_mod_cast mem
      have cond : (x:Int)<p+(rows:Int)*w := by omega
      have sub := ih (fun y hy => cover y (by simp [hy]))
      simp [rank,cond] at sub ⊢
      omega

/-- Carrying a prefix maximum across a block with increasing positive written
ranks changes no entries when the incoming carry is at most its entries. -/
def carryBlock (prev : Nat) : List Nat → List Nat
  | [] => []
  | x::xs => let next := max prev x; next :: carryBlock next xs

theorem skip_complete_block (prev : Nat) (ranks : List Nat)
    (h : ranks.Pairwise (·≤·)) (bounded : ∀ x∈ranks, prev≤x) :
    carryBlock prev ranks=ranks := by
  induction ranks generalizing prev with
  | nil => rfl
  | cons x xs ih =>
    have tail := List.pairwise_cons.mp h
    have ok := bounded x (by simp)
    simp [carryBlock,Nat.max_eq_right ok,ih x tail.2 tail.1]

/-- Moving every timestamp and both edges by the same signed displacement
preserves each rank, including for negative relative boundaries. -/
theorem rank_translation (xs : List Nat) (offset : Nat) (t : Int) :
    rank (xs.map (·+offset)) (t+offset) = rank xs t := by
  induction xs with
  | nil => simp [rank]
  | cons x xs ih =>
    have e : ((x+offset : Nat):Int)<t+offset ↔ (x:Int)<t := by omega
    simp only [List.map_cons,rank,List.countP_cons,e] at ih ⊢
    rw [ih]

/-- Occupied sites already equal the true cumulative rank. This is why a
block confirmed free of zero sites needs no carry propagation. -/
theorem occupied_site_exact (xs : List Nat) (hs : xs.Pairwise (·≤·)) (tick : Nat)
    (written : lastWrite 0 xs tick ≠ 0) : lastWrite 0 xs tick = rank xs tick := by
  rw [←overwrite_forward_exact xs hs tick]
  apply Nat.le_antisymm
  · exact (sup_le (lastWrite 0 xs) _ _).mp (Nat.le_refl _) tick
      (List.mem_range.mpr (by omega))
  · have existsKey : ∃ (i : Nat) (h : i<xs.length), tick=xs[i]+1 := by
      apply Classical.byContradiction
      intro absent
      apply written
      apply Nat.le_zero.mp
      apply (lastWrite_le_iff 0 xs tick 0).mpr
      intro i h hit
      exact False.elim (absent ⟨i,h,hit⟩)
    obtain ⟨i,hi,eq⟩ := existsKey
    have upper := (lastWrite_le_iff 0 xs tick _).mp (Nat.le_refl _)
    apply (forwardMax_le_iff _ _ _).mpr
    intro k hk earlier
    by_cases before : k≤i
    · have q:=upper i hi eq;omega
    · have ord := hs.rel_getElem_of_lt hi hk (by omega)
      have q := upper k hk (by omega)
      omega

/-- Signed edge indices below the first timestamp use the implicit zero row. -/
def rasterRank (xs : List Nat) (t : Int) :=
  if t<0 then 0 else forwardMax xs t.toNat

theorem raster_rank_exact (xs : List Nat) (hs : xs.Pairwise (·≤·)) (t : Int) :
    rasterRank xs t=rank xs t := by
  by_cases neg : t<0
  · rw [rasterRank,ite_eq_left neg]
    symm
    apply List.countP_eq_zero.mpr
    intro x _
    have no : ¬(x:Int)<t := by omega
    simpa using no
  · have eq : (t.toNat:Int)=t := by omega
    simp [rasterRank,neg,overwrite_forward_exact xs hs,eq]

/-- End-to-end mathematical scatter, carry, adjacent-row difference and
maximum on any finite covering rectangle. -/
theorem raster_pipeline {w p rows : Nat} (hw : 0<w) (hp : p<w)
    (xs : List Nat) (hs : xs.Pairwise (·≤·)) (cover : ∀ x∈xs, x<rows*w) :
    supremum (fun j => rasterRank xs (boundary w p j+w)-rasterRank xs (boundary w p j))
      (List.range (rows+1)) = peak w p xs := by
  simpa only [raster_rank_exact xs hs] using finite_rows_exact hw hp xs cover

/-- Translating the timestamps rotates the phase axis. Bucket labels gain
the common integer shift, so their maximum occupancy is unaffected. -/
theorem bucket_rotation {w p : Nat} (hw : 0<w) (hp : p<w) (x s : Nat) :
    bucket w ((p+s)%w) (x+s)=bucket w p x+(p+s)/w := by
  have b := bucket_floor hw (Nat.mod_lt (p+s) hw) (x+s)
  have a := bucket_floor hw hp x
  have split := Nat.mod_add_div' (p+s) w
  have rep : (((p+s)%w:Nat):Int)+(((p+s)/w:Nat):Int)*w=(p+s:Nat) := congrArg Int.ofNat split
  have transform : ((x+s:Nat):Int)-(((p+s)%w:Nat):Int)=((x:Int)-p)+(((p+s)/w:Nat):Int)*w := by omega
  rw [transform,Int.add_mul_ediv_right _ _ (by omega)] at b
  omega

theorem occ_rotation {w p : Nat} (hw : 0<w) (hp : p<w) (xs : List Nat) (s j : Nat) :
    occ (bucket w ((p+s)%w)) (xs.map (·+s)) (j+(p+s)/w) = occ (bucket w p) xs j := by
  induction xs with
  | nil => simp [occ]
  | cons x xs ih =>
    simp only [occ,List.map_cons,List.count_cons,bucket_rotation hw hp,beq_iff_eq,Nat.add_left_inj] at ih ⊢
    rw [ih]

theorem peak_rotation {w p : Nat} (hw : 0<w) (hp : p<w) (xs : List Nat) (s : Nat) :
    peak w ((p+s)%w) (xs.map (·+s)) = peak w p xs := by
  apply Nat.le_antisymm
  · apply (peak_le_iff ..).mpr
    intro j
    by_cases low : j<(p+s)/w
    · have absent : j ∉ (xs.map (·+s)).map (bucket w ((p+s)%w)) := by
        intro mem
        obtain ⟨_,hh,rfl⟩ := List.mem_map.mp mem
        obtain ⟨x,_,rfl⟩ := List.mem_map.mp hh
        rw [bucket_rotation hw hp] at low
        omega
      rw [occ,List.count_eq_zero_of_not_mem absent]; omega
    · have id : j=(j-(p+s)/w)+(p+s)/w := by omega
      rw [id,occ_rotation hw hp]
      exact (peak_le_iff w p xs _).mp (Nat.le_refl _) _
  · apply (peak_le_iff ..).mpr
    intro j
    rw [←occ_rotation hw hp xs s j]
    exact (peak_le_iff _ _ _ _).mp (Nat.le_refl _) _

/-- Rotating a complete sweep of the phases preserves every histogram cell. -/
theorem phase_rotation_count {w : Nat} (hw : 0<w) (f : Nat → Bool) (s : Nat) :
    (List.range w).countP (fun p => f ((p+s)%w)) = (List.range w).countP f := by
  have one (g : Nat → Bool) :
      (List.range w).countP (fun p => g ((p+1)%w)) = (List.range w).countP g := by
    cases w with
    | zero => omega
    | succ n =>
      have e : (List.range n).countP (fun p => g ((p+1)%(n+1))) =
          (List.range n).countP (fun p => g (p+1)) := by
        apply List.countP_congr
        intro p hp
        have h := List.mem_range.mp hp
        rw [Nat.mod_eq_of_lt (by omega)]
      calc
        _ = (List.range n).countP (fun p => g (p+1)) + (if g 0 then 1 else 0) := by
          rw [List.range_succ,List.countP_append,e]
          simp
        _ = (List.range (n+1)).countP g := by
          rw [List.range_succ_eq_map (n:=n),List.countP_cons,List.countP_map]
          rfl
  induction s with
  | zero =>
    apply List.countP_congr
    intro p hp
    simp [Nat.mod_eq_of_lt (List.mem_range.mp hp)]
  | succ s ih =>
    rw [←ih]
    have r := one (fun k => f ((k+s)%w))
    simpa [Nat.mod_add_mod,Nat.add_assoc,Nat.add_comm 1 s] using r

theorem histogram_translation {w : Nat} (hw : 0<w) (xs : List Nat) (s m : Nat) :
    (List.range w).countP (fun p => decide (peak w p (xs.map (·+s))=m)) =
    (List.range w).countP (fun p => decide (peak w p xs=m)) := by
  rw [←phase_rotation_count hw (fun p => decide (peak w p (xs.map (·+s))=m)) s]
  apply List.countP_congr
  intro p hp
  simp [peak_rotation hw (List.mem_range.mp hp)]

/-- The native allocation rounds span + 2 up to a whole row. The last key is
written at relative position span + 1 because rank sites use a strict prefix. -/
def allocatedRows (span width : Nat) := (span + 1) / width + 1

/-- Agreement with the quotient/remainder definition of unsigned ceil division.
The word implementation first checks that the padded span and product fit. -/
theorem allocated_rows_div_ceil (span w : Nat) :
    allocatedRows span w = (span + 2) / w + (if (span + 2) % w = 0 then 0 else 1) := by
  change (span + 1) / w + 1 = ((span + 1) + 1) / w +
    (if ((span + 1) + 1) % w = 0 then 0 else 1)
  by_cases h : ((span + 1) + 1) % w = 0
  · rw [Nat.succ_div_of_mod_eq_zero h]
    simp [h]
  · rw [Nat.succ_div_of_not_dvd (mt Nat.mod_eq_zero_of_dvd h)]
    simp [h]

/-- This row count is minimal and leaves room for the largest scatter index. -/
theorem allocated_rows_minimal {span w : Nat} (hw : 0 < w) :
    (allocatedRows span w - 1) * w ≤ span + 1 ∧
      span + 1 < allocatedRows span w * w := by
  have eq := Nat.mod_add_div' (span + 1) w
  have remLt := Nat.mod_lt (span + 1) hw
  simp only [allocatedRows, Nat.add_sub_cancel, Nat.add_mul, Nat.one_mul]
  omega

/-- The checked layout caps the native allocation at four million cells.
On sorted u64 keys the native subtraction and increment therefore agree with
the mathematical scatter address, even when the timestamps are near u64::MAX. -/
theorem native_scatter_index {base x last : UInt64} {w : Nat}
    (hw : 0 < w) (lo : base ≤ x) (hi : x ≤ last)
    (cap : allocatedRows (last.toNat - base.toNat) w * w ≤ 4000000) :
    ((x - base) + 1).toNat = x.toNat - base.toNat + 1 ∧
    ((x - base) + 1).toNat < allocatedRows (last.toNat - base.toNat) w * w := by
  have xLe : x.toNat ≤ last.toNat := UInt64.le_iff_toNat_le.mp hi
  have addr : x.toNat - base.toNat + 1 < allocatedRows (last.toNat - base.toNat) w * w := by
    have cover := (allocated_rows_minimal (span := last.toNat - base.toNat) hw).2
    omega
  have small : x.toNat - base.toNat + 1 < 2^64 := by omega
  have word : ((x - base) + 1).toNat = x.toNat - base.toNat + 1 := by
    rw [UInt64.toNat_add, UInt64.toNat_sub_of_le _ _ lo]
    simpa only [UInt64.toNat_one] using Nat.mod_eq_of_lt small
  exact ⟨word, word ▸ addr⟩

/-- Rounding this exact layout to a power of two permits the Rust kernel's
masked write. The mask cannot alias two valid scatter sites. -/
theorem native_mask_identity {base x last : UInt64} {w k : Nat}
    (hw : 0 < w) (lo : base ≤ x) (hi : x ≤ last)
    (cap : allocatedRows (last.toNat - base.toNat) w * w ≤ 4000000)
    (padded : allocatedRows (last.toNat - base.toNat) w * w ≤ 2^k) :
    (((x - base) + 1).toNat &&& (2^k - 1)) = x.toNat - base.toNat + 1 := by
  have safe := native_scatter_index hw lo hi cap
  rw [Nat.and_two_pow_sub_one_of_lt_two_pow (Nat.lt_of_lt_of_le safe.2 padded), safe.1]

/-- The size computed by the implementation discharges the cover premise of the
earlier full scatter/carry theorem for sorted, normalized timestamps. -/
theorem allocated_raster_pipeline {w p span : Nat} (hw : 0 < w) (hp : p < w)
    (xs : List Nat) (hs : xs.Pairwise (· ≤ ·)) (last : ∀ x ∈ xs, x ≤ span) :
    supremum (fun j => rasterRank xs (boundary w p j + w) - rasterRank xs (boundary w p j))
      (List.range (allocatedRows span w + 1)) = peak w p xs := by
  apply raster_pipeline hw hp xs hs
  intro x hx
  have cover := (allocated_rows_minimal (span := span) hw).2
  have bound := last x hx
  omega

/-- Rounding span + 1 instead would place the maximum key at the first invalid index. -/
example : ((0xFFFFFFFFFFFFFFFF : UInt64) - 0xFFFFFFFFFFFFFFFC + 1).toNat = 4 ∧
    allocatedRows 3 4 * 4 = 8 := by decide

end RankRasterProfile

#print axioms RankRasterProfile.bucket_interval
#print axioms RankRasterProfile.adjacent_rank
#print axioms RankRasterProfile.raster_exact
#print axioms RankRasterProfile.histogram_exact

#print axioms RankRasterProfile.overwrite_forward_exact

#print axioms RankRasterProfile.finite_rows_exact
#print axioms RankRasterProfile.edge_ranks

#print axioms RankRasterProfile.skip_complete_block
#print axioms RankRasterProfile.rank_translation

#print axioms RankRasterProfile.occupied_site_exact
#print axioms RankRasterProfile.raster_pipeline

#print axioms RankRasterProfile.peak_rotation

#print axioms RankRasterProfile.histogram_translation

#print axioms RankRasterProfile.allocated_rows_minimal
#print axioms RankRasterProfile.native_scatter_index
#print axioms RankRasterProfile.native_mask_identity
#print axioms RankRasterProfile.allocated_raster_pipeline

#print axioms RankRasterProfile.allocated_rows_div_ceil
