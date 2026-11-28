import Std

/-!
# Line Seek

The reference parser keeps LF in its line and preserves every other byte.
The scanner works directly on bytes. An index entry gives a decoded byte
offset and a line number. The span reader may cross any number of frames.
-/

namespace LineSeek

abbrev Bytes := List UInt8
private def lf : UInt8 := 10

private def prependByte (b : UInt8) : List Bytes → List Bytes
  | [] => [[b]]
  | row :: rows => (b :: row) :: rows

def lines : Bytes → List Bytes
  | [] => []
  | b :: bs =>
    if b = lf then [b] :: lines bs else prependByte b (lines bs)

theorem join_lines (raw : Bytes) : (lines raw).flatten = raw := by
  induction raw with
  | nil => rfl
  | cons b bs ih =>
    simp only [lines]
    split
    · simpa using congrArg (List.cons b) ih
    · cases h : lines bs <;> simp_all [prependByte]

/-- Discard complete lines by scanning for LF, clipping the requested number at EOF. -/
def skipRows (n : Nat) : Bytes → Bytes
  | [] => []
  | b :: bs =>
    match n with
    | 0 => b :: bs
    | k + 1 => skipRows (if b = lf then k else k + 1) bs

/-- Copy bytes through the final requested LF or EOF, whichever comes first. -/
def takeRows (n : Nat) : Bytes → Bytes
  | [] => []
  | b :: bs =>
    match n with
    | 0 => []
    | k + 1 => b :: takeRows (if b = lf then k else k + 1) bs

theorem lines_skip (raw : Bytes) (n : Nat) :
    lines (skipRows n raw) = (lines raw).drop n := by
  induction raw generalizing n with
  | nil => simp [skipRows, lines]
  | cons b bs ih =>
    cases n with
    | zero => simp [skipRows]
    | succ k =>
      by_cases e : b = lf
      · simp [lines, skipRows, e, ih]
      · cases h : lines bs <;> simp [lines, skipRows, e, ih, h, prependByte]

theorem takeRows_eq (raw : Bytes) (n : Nat) :
    takeRows n raw = ((lines raw).take n).flatten := by
  induction raw generalizing n with
  | nil => simp [takeRows, lines]
  | cons b bs ih =>
    cases n with
    | zero => simp [takeRows]
    | succ k =>
      by_cases e : b = lf
      · simp [lines, takeRows, e, ih]
      · cases h : lines bs <;> simp [lines, takeRows, e, ih, h, prependByte]

def byteOffset (raw : Bytes) (k : Nat) : Nat :=
  (((lines raw).take k).flatten).length

theorem drop_offset (raw : Bytes) (k : Nat) :
    raw.drop (byteOffset raw k) = skipRows k raw := by
  have decomp : ((lines raw).take k).flatten ++ ((lines raw).drop k).flatten = raw := by
    rw [← List.flatten_append, List.take_append_drop, join_lines]
  have takeDrop := congrArg (List.drop (byteOffset raw k)) decomp
  simpa [byteOffset, ← lines_skip, join_lines] using takeDrop.symm

def readAt (raw : Bytes) (first count anchor position : Nat) : Bytes :=
  takeRows count (skipRows (first - anchor) (raw.drop position))

theorem readAt_exact (raw : Bytes) (first count anchor position : Nat)
    (before : anchor ≤ first) (stored : position = byteOffset raw anchor) :
    readAt raw first count anchor position = (((lines raw).drop first).take count).flatten := by
  simp [readAt, stored, drop_offset, takeRows_eq, lines_skip, List.drop_drop,
        Nat.add_sub_of_le before]

/-- A full row boundary makes the reference parser compositional. -/
theorem lines_append_lf (prefixBytes suffixBytes : Bytes) :
    lines (prefixBytes ++ lf :: suffixBytes) =
      lines (prefixBytes ++ [lf]) ++ lines suffixBytes := by
  induction prefixBytes with
  | nil => simp [lines]
  | cons b bs ih =>
    simp only [List.cons_append, lines, ih]
    by_cases e : b = lf
    · simp [e]
    · simp only [e, ite_false]
      cases h : lines (bs ++ [lf]) with
      | nil =>
        have impossible := join_lines (bs ++ [lf])
        simp [h] at impossible
      | cons => rfl

/-- All frames except the last end on LF. Empty frames may occur anywhere. -/
def Aligned : List Bytes → Prop
  | [] | [_] => True
  | frame :: next :: rest =>
    (frame = [] ∨ ∃ preceding, frame = preceding ++ [lf]) ∧ Aligned (next :: rest)

theorem aligned_lines (frames : List Bytes) (valid : Aligned frames) :
    lines frames.flatten = (frames.map lines).flatten := by
  induction frames with
  | nil => rfl
  | cons f rest ih =>
    cases rest with
    | nil => simp
    | cons g gs =>
      rcases valid with ⟨boundary, tailValid⟩
      have eqTail := ih tailValid
      simp only [List.map_cons, List.flatten_cons] at eqTail ⊢
      rcases boundary with empty | ⟨bs, ends⟩
      · simp [empty, lines, eqTail]
      · rw [ends, List.append_assoc]
        simp only [List.cons_append, List.nil_append]
        rw [lines_append_lf, eqTail]

/-- Logical frame directory with a selected local row checkpoint and decoded offset.
The actual directory can use binary search to skip consecutive earlier frames. -/
structure Frame where
  decoded : Bytes
  rowCount : Nat
  anchor : Nat → Nat
  position : Nat → Nat

def Frame.Valid (f : Frame) : Prop :=
  f.rowCount = (lines f.decoded).length ∧
    ∀ i, f.anchor i ≤ i ∧ f.position i = byteOffset f.decoded (f.anchor i)

def readFrames : List Frame → Nat → Nat → Bytes
  | [], _, _ => []
  | f :: rest, first, count =>
    if count = 0 then []
    else if f.rowCount ≤ first then readFrames rest (first - f.rowCount) count
    else readAt f.decoded first count (f.anchor first) (f.position first) ++
         readFrames rest 0 (count - (f.rowCount - first))

theorem readFrames_exact (archive : List Frame) (first count : Nat)
    (valid : ∀ f ∈ archive, f.Valid) :
    readFrames archive first count =
      ((((archive.map (fun f => lines f.decoded)).flatten).drop first).take count).flatten := by
  induction archive generalizing first count with
  | nil => simp [readFrames]
  | cons f rest ih =>
    obtain ⟨correctCount, index⟩ := valid f (by simp)
    have tailValid : ∀ g ∈ rest, g.Valid := fun g mem => valid g (by simp [mem])
    simp only [readFrames, List.map_cons, List.flatten_cons, List.drop_append]
    split
    · simp_all
    · split
      next h =>
        rw [List.drop_eq_nil_of_le (correctCount ▸ h), List.nil_append, ← correctCount]
        exact ih _ _ tailValid
      next h =>
        rw [readAt_exact _ _ _ _ _ (index first).1 (index first).2, ih _ _ tailValid]
        simp [List.take_append, List.flatten_append, correctCount, Nat.sub_eq_zero_of_le
          (by omega : first ≤ (lines f.decoded).length)]

theorem readArchive_exact (archive : List Frame) (first count : Nat)
    (valid : ∀ f ∈ archive, f.Valid) (boundaries : Aligned (archive.map Frame.decoded)) :
    readFrames archive first count =
      (((lines (archive.map Frame.decoded).flatten).drop first).take count).flatten := by
  rw [readFrames_exact _ _ _ valid, aligned_lines _ boundaries]
  simp [List.map_map, Function.comp_def]

/-- Count physical lines by scanning LF bytes and checking the last byte. -/
def physicalCount (raw : Bytes) : Nat :=
  raw.count lf + (if raw.isEmpty || raw.getLast? == some lf then 0 else 1)

theorem physicalCount_exact (raw : Bytes) : physicalCount raw = (lines raw).length := by
  induction raw with
  | nil => rfl
  | cons b bs ih =>
    cases bs with
    | nil => by_cases e : b = lf <;> simp [physicalCount, lines, prependByte, e]
    | cons c cs =>
      have present : lines (c :: cs) ≠ [] := by
        intro h
        have impossible := join_lines (c :: cs)
        simp [h] at impossible
      cases h : lines (c :: cs) with
      | nil => contradiction
      | cons row rows =>
        change physicalCount _ =
          (if b = lf then [b] :: lines (c :: cs) else prependByte b (lines (c :: cs))).length
        rw [h] at ih ⊢
        by_cases e : b = lf <;>
          simp [physicalCount, List.count_cons, e, prependByte,
                List.getLast?_cons_cons] at ih ⊢ <;> omega

/-- Decoded row starts are prefix sums of row lengths. -/
def rowStarts (position : Nat) : List Bytes → List Nat
  | [] => []
  | row :: rest => position :: rowStarts (position + row.length) rest

private theorem rowStarts_length (position : Nat) (rows : List Bytes) :
    (rowStarts position rows).length = rows.length := by
  induction rows generalizing position <;> simp_all [rowStarts]

private theorem rowStarts_lookup (position : Nat) (rows : List Bytes) (i : Nat)
    (h : i < rows.length) :
    (rowStarts position rows)[i]? = some (position + ((rows.take i).flatten).length) := by
  induction rows generalizing position i with
  | nil => simp at h
  | cons row rest ih =>
    cases i with
    | zero => simp [rowStarts]
    | succ j =>
      have bound : j < rest.length := by simpa using h
      simp [rowStarts, ih _ _ bound, Nat.add_assoc]

/-- The on-disk sparse table excludes the implicit start at zero and EOF. -/
def sparseStarts (starts : List Nat) : List Nat :=
  (List.range ((starts.length - 1) / 32)).map fun j => starts[(j + 1) * 32]?.getD 0

def indexedFrame (raw : Bytes) : Frame :=
  let size := physicalCount raw
  let positions := if 256 ≤ size then sparseStarts (rowStarts 0 (lines raw)) else []
  { decoded := raw, rowCount := size
    anchor := fun i => if 256 ≤ size ∧ i < size then (i / 32) * 32 else 0
    position := fun i =>
      if 256 ≤ size ∧ i < size ∧ 0 < i / 32 then positions[i / 32 - 1]?.getD 0 else 0 }

theorem indexedFrame_valid (raw : Bytes) : (indexedFrame raw).Valid := by
  refine ⟨physicalCount_exact raw, ?_⟩
  intro i
  simp only [indexedFrame, physicalCount_exact]
  by_cases h : 256 ≤ (lines raw).length ∧ i < (lines raw).length
  · have dense := h.1
    have within := h.2
    simp only [h, ite_true, true_and]
    refine ⟨Nat.div_mul_le_self _ _, ?_⟩
    by_cases positive : 0 < i / 32
    · have inTable : i / 32 - 1 < ((rowStarts 0 (lines raw)).length - 1) / 32 := by
        rw [rowStarts_length]
        omega
      have prev : i / 32 - 1 + 1 = i / 32 := by omega
      have inFrame : i / 32 * 32 < (lines raw).length := by omega
      simp [positive, sparseStarts, List.getElem?_map, List.getElem?_range inTable,
            prev, rowStarts_lookup _ _ _ inFrame, byteOffset]
    · have zero : i / 32 = 0 := by omega
      simp [zero, byteOffset]
  · have noTable : ¬ (256 ≤ (lines raw).length ∧ i < (lines raw).length ∧ 0 < i / 32) :=
      fun ⟨dense, within, _⟩ => h ⟨dense, within⟩
    simp only [ite_eq_right noTable, ite_eq_right h]
    simp [byteOffset]

/-- A dense-frame checkpoint leaves at most 31 preceding rows to scan. -/
theorem dense_residual (raw : Bytes) (i : Nat) (dense : 256 ≤ physicalCount raw)
    (inside : i < physicalCount raw) : i - (indexedFrame raw).anchor i < 32 := by
  simp [indexedFrame, dense, inside]
  omega

private theorem readFrames_zero (archive : List Frame) (first : Nat) :
    readFrames archive first 0 = [] := by
  cases archive <;> simp [readFrames]

/-- Contract for a predecessor search on the frame directory. The search can
jump past every frame whose cumulative line count is at most the query start. -/
theorem directory_jump (prior rest : List Frame) (first count : Nat)
    (before : (prior.map Frame.rowCount).sum ≤ first) :
    readFrames (prior ++ rest) first count =
      readFrames rest (first - (prior.map Frame.rowCount).sum) count := by
  induction prior generalizing first with
  | nil => simp
  | cons f fs ih =>
    simp only [List.map_cons, List.sum_cons] at before ⊢
    by_cases zero : count = 0
    · simp [zero, readFrames_zero]
    · have canSkip : f.rowCount ≤ first := by omega
      have inTail : (fs.map Frame.rowCount).sum ≤ first - f.rowCount := by omega
      simpa [readFrames, zero, canSkip, Nat.sub_sub] using ih _ inTail

theorem indexedArchive_exact (frames : List Bytes) (first count : Nat) (aligned : Aligned frames) :
    readFrames (frames.map indexedFrame) first count =
      (((lines frames.flatten).drop first).take count).flatten := by
  have mapped : (frames.map indexedFrame).map Frame.decoded = frames := by
    simp [List.map_map, Function.comp_def, indexedFrame]
  rw [readArchive_exact, mapped]
  · intro f mem
    obtain ⟨raw, _, rfl⟩ := List.mem_map.mp mem
    exact indexedFrame_valid raw
  · simpa [mapped] using aligned

-- Counting LF alone loses an unterminated last row.
example : ([65, 10, 66] : Bytes).count lf ≠ physicalCount [65, 10, 66] := by decide
-- A full threshold frame reads through its last sparse checkpoint into its neighbor.
example : readFrames ([List.replicate 256 lf, [13, 10, 0]].map indexedFrame) 224 34 =
    List.replicate 32 lf ++ [13, 10, 0] := by decide +kernel

-- Executable witnesses include CRLF, a blank line, binary data, a missing final LF,
-- reads beyond EOF, and a broken checkpoint that points one byte into a record.
example : lines [13, 10, 10, 0, 255] = [[13, 10], [10], [0, 255]] := by decide
example : lines [10] = [[10]] := by decide
example : readAt [13, 10, 10, 0, 255] 1 9 1 2 = [10, 0, 255] := by decide
example : readAt [13, 10] 99 1 0 0 = [] := by decide
example : readAt [65, 66, 10] 0 1 0 1 ≠ [65, 66, 10] := by decide
example : lines ([65] ++ [66, 10]) ≠ lines [65] ++ lines [66, 10] := by decide

end LineSeek

#print axioms LineSeek.indexedFrame_valid
#print axioms LineSeek.dense_residual
#print axioms LineSeek.directory_jump
#print axioms LineSeek.indexedArchive_exact
