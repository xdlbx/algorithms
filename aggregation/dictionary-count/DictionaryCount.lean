import Std

namespace DictionaryCount

/-- A missing physical index and a present index naming a null dictionary slot
    both decode to a missing logical value. Duplicate dictionary values are legal. -/
def readValue (dictionary : Nat → Option Int) (code : Option Nat) : Option Int :=
  code.bind dictionary

def hit (accepts : Int → Bool) (value : Option Int) : Nat :=
  match value with
  | none => 0
  | some v => if accepts v then 1 else 0

def lookup (marks : Nat → Bool) (code : Option Nat) : Nat :=
  match code with
  | none => 0
  | some k => if marks k then 1 else 0

def mark (accepts : Int → Bool) (dictionary : Nat → Option Int) (k : Nat) : Bool :=
  (dictionary k).any accepts

def count (f : α → Nat) (xs : List α) : Nat := (xs.map f).sum

theorem translate (a : Int → Bool) (d : Nat → Option Int) (k : Option Nat) :
    lookup (mark a d) k = hit a (readValue d k) := by
  cases k with
  | none => rfl
  | some k => cases h : d k <;> simp [lookup, mark, readValue, hit, h]

theorem encoded_count (a : Int → Bool) (d : Nat → Option Int) (xs : List (Option Nat)) :
    count (lookup (mark a d)) xs = count (fun k => hit a (readValue d k)) xs := by
  rw [show lookup (mark a d) = (fun k => hit a (readValue d k)) from funext (translate a d)]

theorem append_count (f : α → Nat) (xs ys : List α) :
    count f (xs ++ ys) = count f xs + count f ys := by
  simp [count, List.sum_append]

theorem bound (m : Nat → Bool) (xs : List (Option Nat)) :
    count (lookup m) xs ≤ xs.length := by
  induction xs with
  | nil => simp [count]
  | cons k xs ih =>
    have row_bound : lookup m k ≤ 1 := by
      cases k with
      | none => simp [lookup]
      | some k => simp [lookup]; split <;> decide
    change lookup m k + count (lookup m) xs ≤ _ + 1
    omega

theorem complement (m : Nat → Bool) (xs : List (Option Nat)) :
    count (lookup m) xs + count (lookup (fun k => !(m k))) xs =
      count (lookup (fun _ => true)) xs := by
  induction xs with
  | nil => rfl
  | cons k xs ih =>
    have h : lookup m k + lookup (fun t => !(m t)) k = lookup (fun _ => true) k := by
      cases k with
      | none => rfl
      | some k => cases h : m k <;> simp [lookup, h]
    change (lookup m k + count (lookup m) xs) +
      (lookup (fun k => !(m k)) k + count (lookup (fun k => !(m k))) xs) =
      lookup (fun _ => true) k + count (lookup (fun _ => true)) xs
    omega

theorem singleton_dispatch (marks : Nat → Bool) (key : Nat) (xs : List (Option Nat))
    (h : ∀ k, marks k = decide (k = key)) :
    count (lookup marks) xs = count (lookup (fun k => decide (k = key))) xs := by
  rw [show marks = (fun k => decide (k = key)) from funext h]

theorem reject_one (key : Nat) (xs : List (Option Nat)) :
    count (lookup (fun k => !(decide (k = key)))) xs =
      count (lookup (fun _ => true)) xs - count (lookup (fun k => decide (k = key))) xs := by
  have h := complement (fun k => decide (k = key)) xs
  omega

theorem fits_accumulator (m : Nat → Bool) (xs : List (Option Nat))
    (h : xs.length < 2^64) : count (lookup m) xs < 2^64 :=
  Nat.lt_of_le_of_lt (bound m xs) h

theorem narrow_lane (k : Nat) (h : k < 16) : (k % 65536) % 256 = k := by
  omega

theorem empty_dictionary_value (m : Int → Bool) (d : Nat → Option Int) (k : Nat)
    (h : d k = none) : lookup (mark m d) (some k) = 0 := by
  simp [lookup, mark, h]

/-- Physical values in validity-masked slots do not influence the result. -/
def physical (row : Bool × Nat) : Option Nat := if row.1 then some row.2 else none

theorem masked_payload (m : Nat → Bool) (a b : Nat) :
    lookup m (physical (false, a)) = lookup m (physical (false, b)) := rfl

/-- The smallest counterexample to subtracting rejected values from total length
    is one null row, no rejected nonnull row. -/
theorem length_complement_counterexample :
    count (lookup (fun k => !(decide (k = 1)))) [none] ≠
      [(none : Option Nat)].length - count (lookup (fun k => decide (k = 1))) [none] := by
  decide

/-- Unused dictionary slots cannot change a count. This also lets a
    constant predicate return a valid-row count without looking up any code. -/
theorem agreed_on_present (m n : Nat → Bool) (xs : List (Option Nat))
    (h : ∀ k, some k ∈ xs → m k = n k) :
    count (lookup m) xs = count (lookup n) xs := by
  induction xs with
  | nil => rfl
  | cons row xs ih =>
    have tail := ih (fun k hk => h k (List.mem_cons_of_mem _ hk))
    have head : lookup m row = lookup n row := by
      cases row with
      | none => rfl
      | some k => simp [lookup, h k (List.mem_cons_self)]
    change lookup m row + count (lookup m) xs = lookup n row + count (lookup n) xs
    rw [head, tail]

#print axioms agreed_on_present
#print axioms masked_payload
#print axioms length_complement_counterexample
#print axioms encoded_count
#print axioms append_count
#print axioms bound
#print axioms complement
#print axioms singleton_dispatch
#print axioms reject_one
#print axioms fits_accumulator
#print axioms narrow_lane
#print axioms empty_dictionary_value

end DictionaryCount
