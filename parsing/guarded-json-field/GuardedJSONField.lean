import Std.Tactic.BVDecide

namespace GuardedJSONField

/-- Decoded members retain their order. A nonstring JSON value is represented by none. -/
structure Member where
  key : String
  value : Option String
  deriving DecidableEq

def eventType : List Member → Option String
  | [] => none
  | m :: ms => if m.key = "type" then m.value else eventType ms

/-- Decoding the certified opening consumes the integer-id string and type field. -/
def certified (id value : String) (rest : List Member) : List Member :=
  ⟨"id", some id⟩ :: ⟨"type", some value⟩ :: rest

theorem prefix_decides (id value : String) (rest : List Member) :
    eventType (certified id value rest) = some value := by
  simp [certified, eventType]

/-- The input carries either a successfully recognized opening or a decoded fallback. -/
inductive Row where
  | recognized (id value : String) (rest : List Member)
  | fallback (members : List Member)

def members : Row → List Member
  | .recognized id value rest => certified id value rest
  | .fallback ms => ms

def score (q : String) : Row → Nat
  | .recognized _ value _ => if value = q then 1 else 0
  | .fallback ms => if eventType ms = some q then 1 else 0

theorem exact_row (q : String) (r : Row) :
    score q r = (if eventType (members r) = some q then 1 else 0) := by
  cases r with
  | recognized id value rest => simp [members, score, prefix_decides]
  | fallback ms => rfl

theorem exact_count (q : String) (rows : List Row) :
    (rows.map (score q)).sum =
      (rows.map (fun r => if eventType (members r) = some q then 1 else 0)).sum := by
  induction rows with
  | nil => rfl
  | cons row rs ih => simp [exact_row, ih]

/-- This matches the native fixed-width guard's masks, independent of endianness. -/
def packed (w : BitVec 64) : Bool :=
  ((w &&& 0xf0f0f0f0f0f0f0f0) == 0x3030303030303030) &&
  (((((w &&& 0x0f0f0f0f0f0f0f0f) + 0x0606060606060606) &&& 0x1010101010101010)) == 0)

def asciiDigit (b : BitVec 8) : Bool := (48 ≤ b) && (b ≤ 57)

theorem packed_exact (w : BitVec 64) : packed w = (
    asciiDigit (w.extractLsb' 0 8) && asciiDigit (w.extractLsb' 8 8) &&
    asciiDigit (w.extractLsb' 16 8) && asciiDigit (w.extractLsb' 24 8) &&
    asciiDigit (w.extractLsb' 32 8) && asciiDigit (w.extractLsb' 40 8) &&
    asciiDigit (w.extractLsb' 48 8) && asciiDigit (w.extractLsb' 56 8)) := by
  unfold packed asciiDigit
  bv_decide

end GuardedJSONField
