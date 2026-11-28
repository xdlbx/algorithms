; O2-generic / mean-divide
LBB32_11:                               ; =>This Inner Loop Header: Depth=1
	ldr	x13, [x11]
	sub	x12, x13, x8
	udiv	x12, x12, x9
	ldrb	w14, [x19, x12]

; O2-generic / mean-lower
LBB34_11:                               ; =>This Inner Loop Header: Depth=1
	ldr	x13, [x12]
	sub	x14, x13, x9
	umulh	x15, x8, x14
	msub	x14, x11, x15, x14
	cmp	x14, x11
	cinc	x14, x15, hs
	ldrb	w15, [x19, x14]

; O2-generic / certified-identity
LBB35_11:                               ; =>This Inner Loop Header: Depth=1
	ldr	x12, [x10]
	sub	x11, x12, x8
	ldrb	w13, [x19, x11]

; O2-generic / certified-upper
LBB36_11:                               ; =>This Inner Loop Header: Depth=1
	ldr	x13, [x11]
	sub	x12, x13, x8
	umulh	x12, x9, x12
	ldrb	w14, [x19, x12]

; O2-generic / certified-lower
LBB37_11:                               ; =>This Inner Loop Header: Depth=1
	ldr	x13, [x12]
	sub	x14, x13, x9
	umulh	x15, x8, x14
	msub	x14, x11, x15, x14
	cmp	x14, x11
	cinc	x14, x15, hs
	ldrb	w15, [x19, x14]

; O2-native / mean-divide
LBB32_11:                               ; =>This Inner Loop Header: Depth=1
	ldr	x12, [x11]
	sub	x13, x12, x8
	udiv	x13, x13, x9
	ldrb	w14, [x19, x13]

; O2-native / mean-lower
LBB34_11:                               ; =>This Inner Loop Header: Depth=1
	ldr	x13, [x10]
	sub	x14, x13, x11
	umulh	x15, x8, x14
	msub	x14, x12, x15, x14
	cmp	x14, x12
	cinc	x14, x15, hs
	ldrb	w15, [x19, x14]

; O2-native / certified-identity
LBB35_11:                               ; =>This Inner Loop Header: Depth=1
	ldr	x11, [x10]
	sub	x12, x11, x8
	ldrb	w13, [x19, x12]

; O2-native / certified-upper
LBB36_11:                               ; =>This Inner Loop Header: Depth=1
	ldr	x12, [x11]
	sub	x13, x12, x8
	umulh	x13, x9, x13
	ldrb	w14, [x19, x13]

; O2-native / certified-lower
LBB37_11:                               ; =>This Inner Loop Header: Depth=1
	ldr	x13, [x10]
	sub	x14, x13, x11
	umulh	x15, x8, x14
	msub	x14, x12, x15, x14
	cmp	x14, x12
	cinc	x14, x15, hs
	ldrb	w15, [x19, x14]

; O3-generic / mean-divide
LBB33_10:                               ; =>This Inner Loop Header: Depth=1
	ldr	x13, [x11]
	sub	x12, x13, x8
	udiv	x12, x12, x9
	ldrb	w14, [x19, x12]

; O3-generic / mean-lower
LBB35_10:                               ; =>This Inner Loop Header: Depth=1
	ldr	x13, [x12]
	sub	x14, x13, x9
	umulh	x15, x8, x14
	msub	x14, x11, x15, x14
	cmp	x14, x11
	cinc	x14, x15, hs
	ldrb	w15, [x19, x14]

; O3-generic / certified-identity
LBB36_10:                               ; =>This Inner Loop Header: Depth=1
	ldr	x12, [x10]
	sub	x11, x12, x8
	ldrb	w13, [x19, x11]

; O3-generic / certified-upper
LBB37_10:                               ; =>This Inner Loop Header: Depth=1
	ldr	x13, [x11]
	sub	x12, x13, x8
	umulh	x12, x9, x12
	ldrb	w14, [x19, x12]

; O3-generic / certified-lower
LBB38_10:                               ; =>This Inner Loop Header: Depth=1
	ldr	x13, [x12]
	sub	x14, x13, x9
	umulh	x15, x8, x14
	msub	x14, x11, x15, x14
	cmp	x14, x11
	cinc	x14, x15, hs
	ldrb	w15, [x19, x14]

; O3-native / mean-divide
LBB33_10:                               ; =>This Inner Loop Header: Depth=1
	ldr	x12, [x11]
	sub	x13, x12, x8
	udiv	x13, x13, x9
	ldrb	w14, [x19, x13]

; O3-native / mean-lower
LBB35_10:                               ; =>This Inner Loop Header: Depth=1
	ldr	x13, [x10]
	sub	x14, x13, x11
	umulh	x15, x8, x14
	msub	x14, x12, x15, x14
	cmp	x14, x12
	cinc	x14, x15, hs
	ldrb	w15, [x19, x14]

; O3-native / certified-identity
LBB36_10:                               ; =>This Inner Loop Header: Depth=1
	ldr	x11, [x10]
	sub	x12, x11, x8
	ldrb	w13, [x19, x12]

; O3-native / certified-upper
LBB37_10:                               ; =>This Inner Loop Header: Depth=1
	ldr	x12, [x11]
	sub	x13, x12, x8
	umulh	x13, x9, x13
	ldrb	w14, [x19, x13]

; O3-native / certified-lower
LBB38_10:                               ; =>This Inner Loop Header: Depth=1
	ldr	x13, [x10]
	sub	x14, x13, x11
	umulh	x15, x8, x14
	msub	x14, x12, x15, x14
	cmp	x14, x12
	cinc	x14, x15, hs
	ldrb	w15, [x19, x14]
