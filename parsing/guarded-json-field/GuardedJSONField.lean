import Std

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

private def checkMasks (x high target low bump flag : BitVec n) :=
  ((x &&& high) == target) && ((((x &&& low) + bump) &&& flag) == 0)

/-- Concatenation distributes over addition when the low byte and high word each fit. -/
private theorem add_lane (x y : BitVec w) (a b : BitVec 8)
    (hh : x.toNat + y.toNat < 2^w) (hl : a.toNat + b.toNat < 256) :
    (x ++ a) + (y ++ b) = (x + y) ++ (a + b) := by
  apply BitVec.toNat_inj.mp
  have hw : (x ++ a).toNat + (y ++ b).toNat < 2^(w+8) := by
    simp only [BitVec.toNat_append_eq_mul_add, Nat.pow_add]
    omega
  rw [BitVec.toNat_add_of_lt hw, BitVec.toNat_append_eq_mul_add,
    BitVec.toNat_append_eq_mul_add, BitVec.toNat_append_eq_mul_add,
    BitVec.toNat_add_of_lt hh, BitVec.toNat_add_of_lt hl]
  omega

private theorem append_beq (x y : BitVec w) (a b : BitVec 8) :
    ((x ++ a) == (y ++ b)) = ((x == y) && (a == b)) := by
  apply Bool.eq_iff_iff.mpr
  simp only [beq_iff_eq, Bool.and_eq_true]
  constructor
  · intro h
    exact ⟨by simpa only [BitVec.extractLsb'_append_eq_left] using congrArg (BitVec.extractLsb' 8 w) h,
           by simpa only [BitVec.extractLsb'_append_eq_right] using congrArg (BitVec.extractLsb' 0 8) h⟩
  · rintro ⟨rfl, rfl⟩
    rfl

/-- Lean checks the 256 one-byte cases by kernel reduction. -/
private theorem byte_exact : ∀ b : BitVec 8,
    checkMasks b 0xf0 0x30 0x0f 6 0x10 = asciiDigit b := by decide

/-- Separate one low byte. Its masked value plus six is at most 21. -/
private theorem peel (x : BitVec w) (b : BitVec 8) (high target low bump flag : BitVec w)
    (h : low.toNat + bump.toNat < 2^w) :
    checkMasks (x ++ b) (high ++ 0xf0#8) (target ++ 0x30#8) (low ++ 0x0f#8)
        (bump ++ 6#8) (flag ++ 0x10#8) = (checkMasks x high target low bump flag && asciiDigit b) := by
  have top : (x &&& low).toNat + bump.toNat < 2^w := by
    rw [BitVec.toNat_and]
    have := Nat.and_le_right (n := x.toNat) (m := low.toNat)
    omega
  have bot : (b &&& 0x0f#8).toNat + (6#8).toNat < 256 := by
    rw [BitVec.toNat_and]
    have := Nat.and_le_right (n := b.toNat) (m := (0x0f#8).toNat)
    change b.toNat &&& 15 ≤ 15 at this
    change (b.toNat &&& 15) + 6 < 256
    omega
  rw [← byte_exact]
  unfold checkMasks
  simp only [BitVec.and_append]
  rw [add_lane _ _ _ _ top bot, BitVec.and_append]
  rw [show (0 : BitVec (w+8)) = (0#w ++ 0#8) by simp]
  simp only [append_beq]
  ac_rfl

private def repeatByte (b : BitVec 8) : (n : Nat) → BitVec (8*n)
  | 0 => 0#0
  | n + 1 => repeatByte b n ++ b

private def packBytes : (xs : List (BitVec 8)) → BitVec (8*xs.length)
  | [] => 0#0
  | x :: xs => packBytes xs ++ x

private theorem mask_room (n : Nat) :
    (repeatByte 0x0f n).toNat + (repeatByte 6 n).toNat < 2 ^ (8*n) := by
  induction n with
  | zero => decide
  | succ n ih =>
    change (repeatByte 15 n ++ 15#8).toNat + (repeatByte 6 n ++ 6#8).toNat < 2^(8*n+8)
    rw [BitVec.toNat_append_eq_mul_add, BitVec.toNat_append_eq_mul_add, Nat.pow_add]
    change _ * 256 + 15 + (_ * 256 + 6) < _ * 256
    omega

private theorem masks_exact (xs : List (BitVec 8)) :
    checkMasks (packBytes xs) (repeatByte 0xf0 xs.length) (repeatByte 0x30 xs.length)
      (repeatByte 0x0f xs.length) (repeatByte 6 xs.length) (repeatByte 0x10 xs.length) =
      xs.all asciiDigit := by
  induction xs with
  | nil => decide
  | cons b xs ih =>
    simp only [List.length_cons, packBytes, repeatByte, List.all_cons]
    exact (peel _ _ _ _ _ _ _ (mask_room xs.length)).trans (by rw [ih, Bool.and_comm])

theorem packed_exact (w : BitVec 64) : packed w = (
    asciiDigit (w.extractLsb' 0 8) && asciiDigit (w.extractLsb' 8 8) &&
    asciiDigit (w.extractLsb' 16 8) && asciiDigit (w.extractLsb' 24 8) &&
    asciiDigit (w.extractLsb' 32 8) && asciiDigit (w.extractLsb' 40 8) &&
    asciiDigit (w.extractLsb' 48 8) && asciiDigit (w.extractLsb' 56 8)) := by
  let bytes := [w.extractLsb' 0 8, w.extractLsb' 8 8, w.extractLsb' 16 8, w.extractLsb' 24 8,
                w.extractLsb' 32 8, w.extractLsb' 40 8, w.extractLsb' 48 8, w.extractLsb' 56 8]
  -- Reassemble the original word from adjacent, least-significant-first slices.
  have reassemble : packBytes bytes = w := by
    simp only [bytes, packBytes]
    rw [BitVec.zero_width_append]
    change (((((((w.extractLsb' 56 8 ++ w.extractLsb' 48 8) ++ w.extractLsb' 40 8)
      ++ w.extractLsb' 32 8) ++ w.extractLsb' 24 8) ++ w.extractLsb' 16 8)
      ++ w.extractLsb' 8 8) ++ w.extractLsb' 0 8) = w
    repeat rw [BitVec.extractLsb'_append_extractLsb'_eq_extractLsb' (by decide)]
    exact BitVec.extractLsb'_eq_self
  calc
    packed w = packed (packBytes bytes) := congrArg packed reassemble.symm
    _ = bytes.all asciiDigit := by
      have h := masks_exact bytes
      change checkMasks _ (repeatByte 0xf0 8) (repeatByte 0x30 8) (repeatByte 0x0f 8)
        (repeatByte 6 8) (repeatByte 0x10 8) = _ at h
      rw [show repeatByte 0xf0 8 = 0xf0f0f0f0f0f0f0f0 from by decide,
          show repeatByte 0x30 8 = 0x3030303030303030 from by decide,
          show repeatByte 0x0f 8 = 0x0f0f0f0f0f0f0f0f from by decide,
          show repeatByte 6 8 = 0x0606060606060606 from by decide,
          show repeatByte 0x10 8 = 0x1010101010101010 from by decide] at h
      exact h
    _ = _ := by simp [bytes, Bool.and_assoc]

/-- A high-nibble-only predicate also accepts a colon, one above ASCII '9'. -/
theorem digit_mask_witness :
    let w : BitVec 64 := 0x303030303030303a
    (w &&& 0xf0f0f0f0f0f0f0f0) = 0x3030303030303030 ∧ packed w = false := by
  decide

abbrev Byte := BitVec 8
abbrev Block := Fin 4 → Fin 16 → Byte

private def eqLF (b : Byte) : Byte := if b = 10 then 255 else 0

/-- One lane after four 16-byte comparisons and three bitwise OR operations. -/
private def lane (b : Block) (j : Fin 16) : Byte :=
  (eqLF (b 0 j) ||| eqLF (b 1 j)) ||| (eqLF (b 2 j) ||| eqLF (b 3 j))

private theorem lane_nonzero (b : Block) (j : Fin 16) :
    (lane b j).toNat ≠ 0 ↔ ∃ q : Fin 4, b q j = 10 := by
  have cases4 : (∃ q : Fin 4, b q j = 10) ↔
      b 0 j = 10 ∨ b 1 j = 10 ∨ b 2 j = 10 ∨ b 3 j = 10 := by
    constructor
    · rintro ⟨q, h⟩
      have : q = 0 ∨ q = 1 ∨ q = 2 ∨ q = 3 := by omega
      rcases this with rfl | rfl | rfl | rfl <;> simp [h]
    · rintro (h | h | h | h)
      · exact ⟨0,h⟩
      · exact ⟨1,h⟩
      · exact ⟨2,h⟩
      · exact ⟨3,h⟩
  rw [cases4]
  by_cases a : b 0 j = 10#8 <;> by_cases c : b 1 j = 10#8 <;>
    by_cases d : b 2 j = 10#8 <;> by_cases e : b 3 j = 10#8 <;>
      simp [lane, eqLF, a, c, d, e]

/-- Unsigned horizontal maximum of the sixteen combined masks. -/
def blockHasLF (b : Block) : Bool :=
  ((List.finRange 16).map fun j => (lane b j).toNat).foldr max 0 != 0

def blockBytes (b : Block) : List Byte :=
  (List.finRange 4).flatMap fun q => (List.finRange 16).map (b q)

private theorem maximum_nonzero (xs : List Nat) :
    xs.foldr max 0 ≠ 0 ↔ ∃ x ∈ xs, x ≠ 0 := by
  induction xs with
  | nil => simp
  | cons a xs ih =>
    simp only [List.foldr_cons, List.mem_cons]
    by_cases h : a = 0 <;> simp_all

theorem block_has_lf_exact (b : Block) : blockHasLF b = true ↔ (10 : Byte) ∈ blockBytes b := by
  simp only [blockHasLF, bne_iff_ne, maximum_nonzero, List.mem_map, List.mem_finRange,
    true_and, blockBytes, List.mem_flatMap]
  constructor
  · rintro ⟨_, ⟨j,rfl⟩, h⟩
    obtain ⟨q, hq⟩ := (lane_nonzero b j).mp h
    exact ⟨q,j,hq⟩
  · rintro ⟨q,j,h⟩
    exact ⟨_, ⟨j,rfl⟩, (lane_nonzero b j).mpr ⟨q,h⟩⟩

def lfOffsets : Nat → List Byte → List Nat
  | _, [] => []
  | p, c :: cs => if c = 10 then p :: lfOffsets (p+1) cs else lfOffsets (p+1) cs

private theorem lf_append (p : Nat) (s t : List Byte) :
    lfOffsets p (s ++ t) = lfOffsets p s ++ lfOffsets (p+s.length) t := by
  induction s generalizing p with
  | nil => simp [lfOffsets]
  | cons c s ih => by_cases h : c = 10#8 <;> simp [lfOffsets, h, ih, Nat.add_assoc, Nat.add_comm]

private theorem no_lf_offsets (p : Nat) (s : List Byte) (h : (10 : Byte) ∉ s) :
    lfOffsets p s = [] := by
  induction s generalizing p with
  | nil => rfl
  | cons c s ih => simp_all [lfOffsets, eq_comm]

/-- Skip a whole block only when its combined mask is zero. Search the tail unconditionally. -/
def blockOffsets (p : Nat) : List Block → List Byte → List Nat
  | [], tail => lfOffsets p tail
  | b :: bs, tail =>
    (if blockHasLF b then lfOffsets p (blockBytes b) else []) ++ blockOffsets (p+64) bs tail

theorem block_offsets_exact (bs : List Block) (tail : List Byte) (p : Nat) :
    blockOffsets p bs tail = lfOffsets p (bs.flatMap blockBytes ++ tail) := by
  induction bs generalizing p with
  | nil => rfl
  | cons b bs ih =>
    have size : (blockBytes b).length = 64 := by
      simp [blockBytes, List.length_flatMap]
      decide
    simp only [blockOffsets, List.flatMap_cons, List.append_assoc]
    rw [lf_append, size, ih]
    by_cases has : blockHasLF b = true
    · simp [has]
    · simp [has, no_lf_offsets p _ (fun hz => has ((block_has_lf_exact b).mpr hz))]

/-- Each pair describes the half-open record preceding a newline, plus any unterminated final record. -/
def recordSpans (endPos start : Nat) : List Nat → List (Nat × Nat)
  | [] => if start < endPos then [(start,endPos)] else []
  | lf :: next => (start,lf) :: recordSpans endPos (lf+1) next

theorem exact_record_spans (bs : List Block) (tail : List Byte) :
    let data := bs.flatMap blockBytes ++ tail
    recordSpans data.length 0 (blockOffsets 0 bs tail) =
      recordSpans data.length 0 (lfOffsets 0 data) := by
  simp [block_offsets_exact]

/-- Every 16-byte load in a complete 64-byte block lies in the original buffer. -/
theorem vector_load_in_bounds (p n : Nat) (h : 64 ≤ n - p) (q : Fin 4) (j : Fin 16) :
    p + 16*q.val + j.val < n := by omega

/-- The closing quote at offset 64 is probed; a longer value takes the exact fallback. -/
theorem value_probe_in_bounds (n i : Nat) (lo : 28 ≤ i) (hi : i < min n (28+64+1)) :
    i < n ∧ i - 28 ≤ 64 := by omega

/-- Dropping the fourth vector would lose the LF in the very last byte. -/
theorem fourth_vector_witness :
    let b : Block := fun q j => if q = 3 ∧ j = 15 then 10 else 65
    blockHasLF b = true ∧
      (List.finRange 16).all (fun j => eqLF (b 0 j) ||| eqLF (b 1 j) ||| eqLF (b 2 j) == 0) = true := by
  decide

/-- The complete following literal starts with a quote. This models its first byte at either width. -/
def dualDelimiter (at17 at18 : Byte) : Option Nat :=
  if at17 = 34 then some 17 else if asciiDigit at17 && at18 == 34 then some 18 else none

theorem dual_delimiter_exact : ∀ at17 at18 : Byte,
    (dualDelimiter at17 at18 = some 17 ↔ at17 = 34) ∧
    (dualDelimiter at17 at18 = some 18 ↔ asciiDigit at17 = true ∧ at18 = 34) := by
  intro at17 at18
  have quote_not_digit : asciiDigit 34#8 = false := by decide
  by_cases h : at17 = 34#8
  · subst at17
    simp [dualDelimiter, quote_not_digit]
  · by_cases q : at18 = 34#8 <;> by_cases digit : asciiDigit at17 = true <;>
      simp_all [dualDelimiter]

/-- Checking all ten literal bytes is safe after the matching ten- or eleven-digit size gate. -/
theorem dual_literal_in_bounds (width n : Nat) (hw : width = 10 ∨ width = 11)
    (enough : 7 + width + 10 ≤ n) (j : Fin 10) :
    17 < n ∧ 7 + width + j.val < n := by omega

end GuardedJSONField

#print axioms GuardedJSONField.prefix_decides
#print axioms GuardedJSONField.exact_count
#print axioms GuardedJSONField.packed_exact
#print axioms GuardedJSONField.digit_mask_witness
#print axioms GuardedJSONField.block_has_lf_exact
#print axioms GuardedJSONField.block_offsets_exact
#print axioms GuardedJSONField.exact_record_spans
#print axioms GuardedJSONField.vector_load_in_bounds
#print axioms GuardedJSONField.value_probe_in_bounds
#print axioms GuardedJSONField.fourth_vector_witness
#print axioms GuardedJSONField.dual_delimiter_exact
#print axioms GuardedJSONField.dual_literal_in_bounds
