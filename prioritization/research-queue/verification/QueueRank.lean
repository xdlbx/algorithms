import Std

/-! The queue uses ordinal estimates. These lemmas describe the ordering policy,
    independently of the empirical judgments that supply its inputs. -/
namespace ResearchQueue

structure Candidate where
  id : String
  reach : Nat
  depth : Nat
  likelihood : Nat
  effort : Nat
  deriving DecidableEq, Repr

def priority (reach depth likelihood : Nat) : Nat := max reach depth * likelihood

def Candidate.score (a : Candidate) : Nat := priority a.reach a.depth a.likelihood

theorem niche_parity (reach depth likelihood : Nat) :
    priority reach depth likelihood = priority depth reach likelihood := by
  simp only [priority, Nat.max_comm reach depth]

theorem priority_mono {r s d e p q : Nat} (hr : r ≤ s) (hd : d ≤ e) (hp : p ≤ q) :
    priority r d p ≤ priority s e q := by
  apply Nat.mul_le_mul _ hp
  exact Nat.max_le.mpr ⟨Nat.le_trans hr (Nat.le_max_left s e),
                        Nat.le_trans hd (Nat.le_max_right s e)⟩

/-- Lower effort, then higher likelihood, then the stable ASCII identifier. -/
def tieLe (a b : Candidate) : Prop :=
  a.effort < b.effort ∨ (a.effort = b.effort ∧
    (a.likelihood > b.likelihood ∨ (a.likelihood = b.likelihood ∧ a.id ≤ b.id)))

instance (a b : Candidate) : Decidable (tieLe a b) := by
  unfold tieLe
  infer_instance

def prefer (a b : Candidate) : Candidate :=
  if a.score > b.score then a
  else if a.score < b.score then b
  else if tieLe a b then a else b

theorem prefer_score (a b : Candidate) :
    (prefer a b).score = max a.score b.score := by
  by_cases hg : a.score > b.score
  · simp [prefer, hg, Nat.max_eq_left (Nat.le_of_lt hg)]
  by_cases hl : a.score < b.score
  · simp [prefer, hg, hl, Nat.max_eq_right (Nat.le_of_lt hl)]
  have eq : a.score = b.score := by omega
  simp only [prefer, hg, hl, ite_false]
  split <;> simp [eq]

theorem prefer_tie (a b : Candidate) (h : a.score = b.score) (t : tieLe a b) :
    prefer a b = a := by
  simp [prefer, h, t]

/-- The caller supplies only ready entries to this fold. -/
def bestReady : List Candidate → Option Candidate
  | [] => none
  | a :: rest => some (match bestReady rest with
    | none => a
    | some b => prefer a b)

theorem bestReady_score (xs : List Candidate) :
    ((bestReady xs).map Candidate.score).getD 0 =
      xs.foldr (fun a best => max a.score best) 0 := by
  induction xs with
  | nil => rfl
  | cons a rest ih =>
    cases h : bestReady rest with
    | none => simp [bestReady, h] at ih ⊢; simp [← ih]
    | some b => simp [bestReady, h, prefer_score] at ih ⊢; simp [← ih]

end ResearchQueue

#print axioms ResearchQueue.niche_parity
#print axioms ResearchQueue.priority_mono
#print axioms ResearchQueue.prefer_score
#print axioms ResearchQueue.prefer_tie
#print axioms ResearchQueue.bestReady_score
