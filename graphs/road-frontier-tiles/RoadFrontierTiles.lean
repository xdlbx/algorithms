import Std

/-!
# Road Frontier Tiles

Vertices are natural numbers and adjacency lists may contain duplicates. A search round
expands exactly one frontier. The word model follows the C++ tile/word/bit address and
uses mathematical natural-number bit masks. The search proof applies to any enumerator
that returns exactly the members of its input.
-/
namespace RoadFrontierTiles

abbrev Vertex := Nat
abbrev Graph := Vertex → List Vertex

def tile (v : Vertex) := v / 256
def word (v : Vertex) := v % 256 / 64
def bit (v : Vertex) := v % 64
def vertex (t w b : Nat) := t * 256 + w * 64 + b

theorem address_exact (v : Vertex) :
    vertex (tile v) (word v) (bit v) = v ∧ word v < 4 ∧ bit v < 64 := by
  change v / 256 * 256 + (v % 256 / 64) * 64 + v % 64 = v ∧ v % 256 / 64 < 4 ∧ v % 64 < 64
  constructor
  · rw [Nat.mul_comm (v / 256), Nat.mul_comm (v % 256 / 64), Nat.add_assoc,
        ← Nat.mod_mod_of_dvd v (show 64 ∣ 256 by decide), Nat.div_add_mod, Nat.div_add_mod]
  · exact ⟨(Nat.div_lt_iff_lt_mul (by decide : 0 < 64)).mpr (Nat.mod_lt v (by decide : 0 < 256)),
      Nat.mod_lt v (by decide)⟩

/-- OR one membership bit into the addressed word for each enqueued vertex. -/
def maskWord (t w : Nat) : List Vertex → Nat
  | [] => 0
  | v :: vs =>
    let rest := maskWord t w vs
    if tile v = t ∧ word v = w then 2 ^ bit v ||| rest else rest

theorem testBit_mask (vs : List Vertex) (t w b : Nat) :
    (maskWord t w vs).testBit b = true ↔
      ∃ v ∈ vs, tile v = t ∧ word v = w ∧ bit v = b := by
  induction vs with
  | nil => simp [maskWord]
  | cons v vs ih =>
    by_cases h : tile v = t ∧ word v = w
    · simp only [maskWord, h, List.mem_cons]
      grind
    · simp only [maskWord, h, ite_false, ih, List.mem_cons]
      grind

theorem high_bits_clear (vs : List Vertex) (t w b : Nat) (hb : 64 ≤ b) :
    (maskWord t w vs).testBit b = false := by
  cases value : (maskWord t w vs).testBit b with
  | false => rfl
  | true =>
    obtain ⟨v, _, _, _, h⟩ := (testBit_mask vs t w b).mp value
    exact False.elim ((Nat.not_le_of_gt ((address_exact v).2.2)) (h ▸ hb))

theorem word64_exact (vs : List Vertex) (t w : Nat) :
    (UInt64.ofNat (maskWord t w vs)).toNat = maskWord t w vs := by
  rw [UInt64.toNat_ofNat', Nat.mod_eq_of_lt]
  exact Nat.lt_pow_two_of_testBit _ (fun b hb => high_bits_clear vs t w b hb)

/-- Scan the four words of each touched tile, in increasing bit order within a word. -/
def tiled (vs : List Vertex) : List Vertex :=
  (vs.map tile).eraseDups.flatMap fun t =>
    (List.range 4).flatMap fun w =>
      ((List.range 64).filter fun b => (maskWord t w vs).testBit b).map (vertex t w)

abbrev Covers (order : List Vertex → List Vertex) := ∀ vs v, v ∈ order vs ↔ v ∈ vs

theorem tiled_covers : Covers tiled := by
  intro vs v
  simp only [tiled, List.mem_flatMap, List.mem_eraseDups, List.mem_map, List.mem_range,
    List.mem_filter, testBit_mask]
  constructor
  · rintro ⟨t, _, w, _, b, ⟨_, u, hu, ht, hw, hb⟩, hv⟩
    have h := (address_exact u).1
    rw [ht, hw, hb, hv] at h
    exact h ▸ hu
  · intro hv
    exact ⟨tile v, ⟨v, hv, rfl⟩, word v, (address_exact v).2.1,
      bit v, ⟨(address_exact v).2.2, v, hv, rfl, rfl, rfl⟩, (address_exact v).1⟩

/-- Elements of the next frontier are newly encountered neighbors. A vertex reached
through multiple parents appears just once. -/
def fresh (adj : Graph) (parents seen : List Vertex) : List Vertex :=
  ((parents.flatMap adj).filter fun v => decide (v ∉ seen)).eraseDups

theorem mem_fresh (adj : Graph) (parents seen : List Vertex) (v : Vertex) :
    v ∈ fresh adj parents seen ↔ (∃ u ∈ parents, v ∈ adj u) ∧ v ∉ seen := by
  simp [fresh, List.mem_flatMap]

theorem permuting_frontier (adj : Graph) {as bs : List Vertex} (h : as.Perm bs)
    (seen : List Vertex) (v : Vertex) :
    v ∈ fresh adj as seen ↔ v ∈ fresh adj bs seen := by
  simp only [mem_fresh, h.mem_iff]

/-- Stream neighbors in any order, marking each accepted vertex seen immediately.
The result separates the newly accepted frontier from the updated seen collection. -/
def markStream : List Vertex → List Vertex → List Vertex × List Vertex
  | [], seen => ([], seen)
  | v :: vs, seen =>
    if v ∈ seen then markStream vs seen
    else
      let tail := markStream vs (v :: seen)
      (v :: tail.1, tail.2)

theorem markStream_exact (neighbors seen : List Vertex) :
    (∀ x, x ∈ (markStream neighbors seen).1 ↔ x ∈ neighbors ∧ x ∉ seen) ∧
    (∀ x, x ∈ (markStream neighbors seen).2 ↔ x ∈ seen ∨ x ∈ neighbors) ∧
    (markStream neighbors seen).1.Nodup := by
  induction neighbors generalizing seen with
  | nil => simp [markStream]
  | cons v vs ih =>
    by_cases old : v ∈ seen
    · obtain ⟨accepted, finalSeen, unique⟩ := ih seen
      simp only [markStream, old, ite_true]
      refine ⟨?_, ?_, unique⟩
      · intro x
        rw [accepted, List.mem_cons]
        by_cases e : x = v
        · subst x; simp [old]
        · simp [e]
      · intro x
        rw [finalSeen, List.mem_cons]
        by_cases e : x = v
        · subst x; simp [old]
        · simp [e]
    · obtain ⟨accepted, finalSeen, unique⟩ := ih (v :: seen)
      simp only [markStream, old, ite_false, List.mem_cons, List.nodup_cons]
      refine ⟨?_, ?_, ?_, unique⟩
      · intro x
        rw [accepted, List.mem_cons]
        by_cases e : x = v
        · subst x; simp [old]
        · simp [e]
      · intro x
        rw [finalSeen, List.mem_cons]
        grind only
      · rw [accepted]
        simp

theorem immediate_marks_refine (adj : Graph) (parents seen : List Vertex) (v : Vertex) :
    v ∈ (markStream (parents.flatMap adj) seen).1 ↔ v ∈ fresh adj parents seen := by
  rw [(markStream_exact _ _).1, mem_fresh, List.mem_flatMap]

structure State where
  frontier : List Vertex
  seen : List Vertex

def run (adj : Graph) (order : List Vertex → List Vertex) (root : Vertex) : Nat → State
  | 0 => ⟨[root], [root]⟩
  | k+1 =>
    let s := run adj order root k
    let front := fresh adj (order s.frontier) s.seen
    ⟨front, s.seen ++ front⟩

/-- Directed walks of exactly the given length, including the zero-edge walk. -/
inductive Walk (adj : Graph) (root : Vertex) : Nat → Vertex → Prop
  | nil : Walk adj root 0 root
  | edge {k u v} : Walk adj root k u → v ∈ adj u → Walk adj root (k+1) v

def Within (adj : Graph) (root : Vertex) (k : Nat) (v : Vertex) :=
  ∃ d, d ≤ k ∧ Walk adj root d v

def Shortest (adj : Graph) (root : Vertex) (k : Nat) (v : Vertex) :=
  Walk adj root k v ∧ ∀ d, d < k → ¬ Walk adj root d v

private theorem walk_zero {adj : Graph} {s v : Vertex} :
    Walk adj s 0 v ↔ v = s := by
  constructor
  · intro h; cases h; rfl
  · rintro rfl; exact .nil

private theorem walk_succ {adj : Graph} {s v : Vertex} {k : Nat} :
    Walk adj s (k+1) v ↔ ∃ u, Walk adj s k u ∧ v ∈ adj u := by
  constructor
  · intro h; cases h with | edge path last => exact ⟨_, path, last⟩
  · rintro ⟨_, path, last⟩; exact .edge path last

/-- The current frontier is precisely the shortest-distance layer and the seen list is
precisely the ball of radius k. No finite-graph or connectivity assumption is used. -/
theorem levels_exact (adj : Graph) (order : List Vertex → List Vertex) (covers : Covers order)
    (s : Vertex) (k : Nat) :
    (∀ v, v ∈ (run adj order s k).frontier ↔ Shortest adj s k v) ∧
    (∀ v, v ∈ (run adj order s k).seen ↔ Within adj s k v) := by
  induction k with
  | zero =>
    constructor
    · intro v; simp [run, Shortest, walk_zero]
    · intro v; simp [run, Within, walk_zero]
  | succ k ih =>
    obtain ⟨front_ih, seen_ih⟩ := ih
    let st := run adj order s k
    have layer : ∀ v, v ∈ fresh adj (order st.frontier) st.seen ↔ Shortest adj s (k+1) v := by
      intro v
      rw [mem_fresh]
      constructor
      · rintro ⟨⟨u, hu, edge⟩, fresh_v⟩
        have earlierWalk := ((front_ih u).mp ((covers st.frontier u).mp hu)).1
        refine ⟨Walk.edge earlierWalk edge, ?_⟩
        intro d before shorter
        exact fresh_v ((seen_ih v).mpr ⟨d, by omega, shorter⟩)
      · rintro ⟨path, minimal⟩
        obtain ⟨u, earlierWalk, edge⟩ := walk_succ.mp path
        have shortest_u : Shortest adj s k u := by
          refine ⟨earlierWalk, ?_⟩
          intro d smaller earlier
          exact minimal (d+1) (by omega) (.edge earlier edge)
        refine ⟨⟨u, (covers st.frontier u).mpr ((front_ih u).mpr shortest_u), edge⟩, ?_⟩
        intro seen_v
        obtain ⟨d, hd, old⟩ := (seen_ih v).mp seen_v
        exact minimal d (by omega) old
    refine ⟨layer, ?_⟩
    intro v
    change v ∈ st.seen ++ fresh adj (order st.frontier) st.seen ↔ _
    rw [List.mem_append, layer]
    constructor
    · rintro (old | new)
      · obtain ⟨d, hd, hp⟩ := (seen_ih v).mp old
        exact ⟨d, by omega, hp⟩
      · exact ⟨k+1, Nat.le_refl _, new.1⟩
    · rintro ⟨d, hd, hp⟩
      by_cases old : v ∈ st.seen
      · exact Or.inl old
      · right
        have eq : d = k+1 := by
          have not_le : ¬ d ≤ k := fun h => old ((seen_ih v).mpr ⟨d, h, hp⟩)
          omega
        subst d
        refine ⟨hp, ?_⟩
        intro j smaller earlier
        exact old ((seen_ih v).mpr ⟨j, by omega, earlier⟩)

/-- A decoded label after a bounded number of levels, using the C++ sentinel −1. -/
def label (adj : Graph) (order : List Vertex → List Vertex) (s : Vertex) : Nat → Vertex → Int
  | 0, v => if v = s then 0 else -1
  | k+1, v =>
    if v ∈ (run adj order s (k+1)).frontier then (k+1 : Nat) else label adj order s k v

private theorem shortest_unique {adj : Graph} {s v : Vertex} {a b : Nat}
    (ha : Shortest adj s a v) (hb : Shortest adj s b v) : a = b := by
  have ab : ¬ a < b := fun h => hb.2 a h ha.1
  have ba : ¬ b < a := fun h => ha.2 b h hb.1
  omega

theorem label_of_shortest (adj : Graph) (order : List Vertex → List Vertex) (h : Covers order)
    {s v : Vertex} {d k : Nat} (path : Shortest adj s d v) (budget : d ≤ k) :
    label adj order s k v = (d : Int) := by
  induction k with
  | zero =>
    have hd : d = 0 := by omega
    subst d
    have eq := walk_zero.mp path.1
    simp [label, eq]
  | succ k ih =>
    by_cases front : v ∈ (run adj order s (k+1)).frontier
    · have same := shortest_unique ((levels_exact adj order h s (k+1)).1 v |>.mp front) path
      simp [label, front, ← same]
    · have ne : d ≠ k+1 := fun eq => front (((levels_exact adj order h s (k+1)).1 v).mpr (eq ▸ path))
      simp [label, front, ih (by omega)]

theorem label_of_unseen (adj : Graph) (order : List Vertex → List Vertex) (h : Covers order)
    {s v : Vertex} {k : Nat} (absent : ¬ Within adj s k v) : label adj order s k v = -1 := by
  induction k with
  | zero =>
    have different : v ≠ s := fun eq => absent ⟨0, Nat.le_refl _, eq ▸ Walk.nil⟩
    simp [label, different]
  | succ k ih =>
    have noFront : v ∉ (run adj order s (k+1)).frontier := by
      intro discovered
      exact absent ⟨k+1, Nat.le_refl _, (((levels_exact adj order h s (k+1)).1 v).mp discovered).1⟩
    have noEarlier : ¬ Within adj s k v := by
      rintro ⟨j, hj, hp⟩
      exact absent ⟨j, by omega, hp⟩
    simp [label, noFront, ih noEarlier]

theorem tiled_labels_eq_ordinary (adj : Graph) (s v : Vertex) (k : Nat) :
    label adj tiled s k v = label adj id s k v := by
  induction k with
  | zero => rfl
  | succ k ih =>
    have same : v ∈ (run adj tiled s (k+1)).frontier ↔ v ∈ (run adj id s (k+1)).frontier :=
      ((levels_exact adj tiled tiled_covers s _).1 v).trans
        (((levels_exact adj id (by intro _ _; rfl) s _).1 v).symm)
    simp only [label, same, ih]

theorem unreachable_label (adj : Graph) (s v : Vertex) (k : Nat)
    (unreachable : ∀ d, ¬ Walk adj s d v) : label adj tiled s k v = -1 :=
  label_of_unseen adj tiled tiled_covers (fun ⟨d, _, path⟩ => unreachable d path)

theorem isolated_source (adj : Graph) {s v : Vertex} (isolated : adj s = [])
    (different : v ≠ s) (k : Nat) : label adj tiled s k v = -1 := by
  apply unreachable_label
  intro d walk
  have stays : ∀ {j u}, Walk adj s j u → u = s := by
    intro j u p
    induction p with
    | nil => rfl
    | edge _ last prev => simp [prev, isolated] at last
  exact different (stays walk)

private theorem covers_nil {order : List Vertex → List Vertex} (h : Covers order) :
    order [] = [] := by
  cases eq : order [] with
  | nil => rfl
  | cons v rest =>
    have impossible : v ∈ ([] : List Vertex) := (h [] v).mp (by simp [eq])
    simp at impossible

private theorem empty_snapshot (st : State) (done : st.frontier = []) :
    (⟨[], st.seen⟩ : State) = st := by
  cases st with | mk frontier seen => simp_all

/-- The stopping condition is a genuine fixed point. -/
theorem stable_after_empty (adj : Graph) (order : List Vertex → List Vertex) (h : Covers order)
    {s : Vertex} {k : Nat} (done : (run adj order s k).frontier = []) (extra : Nat) :
    run adj order s (k + extra) = run adj order s k := by
  induction extra with
  | zero => rfl
  | succ n ih =>
    let next (st : State) :=
      let front := fresh adj (order st.frontier) st.seen
      (⟨front, st.seen ++ front⟩ : State)
    change next (run adj order s (k + n)) = run adj order s k
    rw [ih]
    simpa [next, done, covers_nil h, fresh] using empty_snapshot _ done

theorem exhausted_iff_reachable (adj : Graph) (order : List Vertex → List Vertex) (h : Covers order)
    {s : Vertex} {k : Nat} (done : (run adj order s k).frontier = []) (v : Vertex) :
    v ∈ (run adj order s k).seen ↔ ∃ d, Walk adj s d v := by
  constructor
  · intro seen
    obtain ⟨d, _, path⟩ := ((levels_exact adj order h s k).2 v).mp seen
    exact ⟨d, path⟩
  · rintro ⟨d, path⟩
    have seen := ((levels_exact adj order h s (k+d)).2 v).mpr ⟨d, by omega, path⟩
    rwa [stable_after_empty adj order h done d] at seen

/-- After stopping, every shortest path length is reflected in the returned label. -/
theorem stopped_shortest_label (adj : Graph) {s v : Vertex} {k d : Nat}
    (done : (run adj tiled s k).frontier = []) (shortest : Shortest adj s d v) :
    label adj tiled s k v = (d : Int) := by
  have seen := (exhausted_iff_reachable adj tiled tiled_covers done v).mpr ⟨d, shortest.1⟩
  obtain ⟨j, bound, walk⟩ := ((levels_exact adj tiled tiled_covers s k).2 v).mp seen
  have minimal : ¬ j < d := fun smaller => shortest.2 j smaller walk
  exact label_of_shortest adj tiled tiled_covers shortest (by omega)

/-- Each prefix of a shortest path witnesses a distinct minimum distance. -/
private theorem shortest_witnesses {adj : Graph} {s v : Vertex} {d : Nat}
    (p : Shortest adj s d v) :
    ∃ xs : List Vertex, xs.length = d+1 ∧ xs.Nodup ∧
      ∀ u ∈ xs, ∃ j, j ≤ d ∧ Shortest adj s j u := by
  induction d generalizing v with
  | zero =>
    refine ⟨[v], rfl, by simp, ?_⟩
    intro u hu
    have eq : u = v := by simpa using hu
    exact ⟨0, Nat.le_refl _, eq ▸ p⟩
  | succ d ih =>
    obtain ⟨u, path, edge⟩ := walk_succ.mp p.1
    have prev : Shortest adj s d u :=
      ⟨path, fun j less old => p.2 (j+1) (by omega) (.edge old edge)⟩
    obtain ⟨xs, len, unique, witnesses⟩ := ih prev
    have absent : v ∉ xs := by
      intro mem
      obtain ⟨j, bound, prior⟩ := witnesses _ mem
      have eq := shortest_unique p prior
      omega
    refine ⟨v :: xs, by simp [len], List.nodup_cons.mpr ⟨absent, unique⟩, ?_⟩
    intro x member
    rcases List.mem_cons.mp member with same | earlier
    · exact ⟨d+1, Nat.le_refl _, same ▸ p⟩
    · obtain ⟨j, bound, shortest⟩ := witnesses _ earlier
      exact ⟨j, by omega, shortest⟩

/-- A finite adjacency-closed vertex domain of N entries has an empty frontier
by round N. The list may include unused/unreachable ID slots. -/
theorem finite_exhaustion (adj : Graph) (order : List Vertex → List Vertex) (h : Covers order)
    (domain : List Vertex) {s : Vertex} (root_in : s ∈ domain)
    (closed : ∀ u ∈ domain, ∀ v ∈ adj u, v ∈ domain) :
    (run adj order s domain.length).frontier = [] := by
  have contained : ∀ {d u}, Walk adj s d u → u ∈ domain := by
    intro d u path
    induction path with
    | nil => exact root_in
    | edge _ edge ih => exact closed _ ih _ edge
  cases eq : (run adj order s domain.length).frontier with
  | nil => rfl
  | cons v rest =>
    have mem : v ∈ (run adj order s domain.length).frontier := by simp [eq]
    have p := ((levels_exact adj order h s _).1 v).mp mem
    obtain ⟨xs, length, unique, witnesses⟩ := shortest_witnesses p
    have bound := unique.length_le_of_subset (l₂ := domain) (by
      intro x member
      obtain ⟨_, _, path, _⟩ := witnesses x member
      exact contained path)
    omega

/-- A dense result in the original ID order, with one signed label per slot. -/
def distances (adj : Graph) (order : List Vertex → List Vertex) (s n : Nat) : List Int :=
  (List.range n).map (label adj order s n)

theorem complete_vector_agrees (adj : Graph) (s n : Nat) :
    distances adj tiled s n = distances adj id s n := by
  unfold distances
  apply List.map_congr_left
  intro v _
  exact tiled_labels_eq_ordinary adj s v n

theorem shortest_entry (adj : Graph) {s v n d : Nat} (source_ok : s < n) (index_ok : v < n)
    (closed : ∀ u < n, ∀ x ∈ adj u, x < n) (p : Shortest adj s d v) :
    (distances adj tiled s n)[v]? = some (d : Int) := by
  have done := finite_exhaustion adj tiled tiled_covers (List.range n) (List.mem_range.mpr source_ok)
    (fun u hu x hx => List.mem_range.mpr (closed u (List.mem_range.mp hu) x hx))
  rw [List.length_range] at done
  simp [distances, List.getElem?_range index_ok, stopped_shortest_label adj done p]

theorem unreachable_entry (adj : Graph) {s v n : Nat} (index_ok : v < n)
    (no_walk : ∀ d, ¬ Walk adj s d v) : (distances adj tiled s n)[v]? = some (-1) := by
  simp [distances, List.getElem?_range index_ok, unreachable_label adj s v n no_walk]

private theorem shortest_of_within {adj : Graph} {s v : Vertex} (k : Nat)
    (reach : Within adj s k v) : ∃ d, Shortest adj s d v := by
  induction k with
  | zero =>
    obtain ⟨d, bound, path⟩ := reach
    have eq : d = 0 := by omega
    subst d
    exact ⟨0, path, fun j hj => by omega⟩
  | succ k ih =>
    by_cases old : Within adj s k v
    · exact ih old
    · obtain ⟨d, bound, path⟩ := reach
      have newer : ¬ d ≤ k := fun h => old ⟨d, h, path⟩
      have eq : d = k + 1 := by omega
      subst d
      exact ⟨k + 1, path, fun j hj p => old ⟨j, by omega, p⟩⟩

/-- Every valid slot records a minimum walk length if reachable, or −1 otherwise. -/
theorem all_slots_exact (adj : Graph) {s v n : Nat} (source_ok : s < n) (index_ok : v < n)
    (closed : ∀ u < n, ∀ x ∈ adj u, x < n) :
    (∃ d, Shortest adj s d v ∧ (distances adj tiled s n)[v]? = some (d : Int)) ∨
      ((∀ d, ¬ Walk adj s d v) ∧ (distances adj tiled s n)[v]? = some (-1)) := by
  by_cases can_reach : ∃ k, Walk adj s k v
  · obtain ⟨k, path⟩ := can_reach
    obtain ⟨d, shortest⟩ := shortest_of_within k ⟨k, Nat.le_refl _, path⟩
    exact Or.inl ⟨d, shortest, shortest_entry adj source_ok index_ok closed shortest⟩
  · have no_walk : ∀ d, ¬ Walk adj s d v := fun d h => can_reach ⟨d, h⟩
    exact Or.inr ⟨no_walk, unreachable_entry adj index_ok no_walk⟩

/-- Losing the touched tile containing the source on a one-edge graph loses its neighbor. -/
theorem dropped_tile_counterexample :
    let adj : Graph := fun u => if u = 0 then [256] else []
    label adj tiled 0 1 256 = 1 ∧ label adj (fun _ => []) 0 1 256 = -1 := by
  decide

#print axioms address_exact
#print axioms testBit_mask
#print axioms high_bits_clear
#print axioms word64_exact
#print axioms tiled_covers
#print axioms mem_fresh
#print axioms permuting_frontier
#print axioms markStream_exact
#print axioms immediate_marks_refine
#print axioms levels_exact
#print axioms label_of_shortest
#print axioms label_of_unseen
#print axioms tiled_labels_eq_ordinary
#print axioms unreachable_label
#print axioms isolated_source
#print axioms stable_after_empty
#print axioms exhausted_iff_reachable
#print axioms stopped_shortest_label
#print axioms finite_exhaustion
#print axioms complete_vector_agrees
#print axioms shortest_entry
#print axioms unreachable_entry
#print axioms all_slots_exact
#print axioms dropped_tile_counterexample

end RoadFrontierTiles
