#include <ruby.h>
#include <dlfcn.h>
#include <stdint.h>
#include <string.h>

typedef int (*rr_profile_fn)(const void *, size_t, uint64_t, uint64_t *, size_t, size_t *);
typedef int (*rr_control_fn)(unsigned, const void *, size_t, uint64_t, uint64_t *, size_t, size_t *);

typedef struct {
    void *handle;
    rr_profile_fn profile;
    rr_control_fn control;
    rr_control_fn challenge;
} binding_t;

static VALUE word_format;
static ID id_pack, id_unpack, id_sparse;

static void free_binding(void *ptr) {
    binding_t *binding = ptr;
    if (binding->handle) dlclose(binding->handle);
    xfree(binding);
}

static size_t binding_size(const void *ptr) {
    return ptr ? sizeof(binding_t) : 0;
}

static const rb_data_type_t binding_type = {
    .wrap_struct_name = "PackedRankExtension::Library",
    .function = {.dfree = free_binding, .dsize = binding_size},
    .flags = RUBY_TYPED_FREE_IMMEDIATELY
};

static VALUE allocate_binding(VALUE klass) {
    binding_t *binding;
    VALUE self = TypedData_Make_Struct(klass, binding_t, &binding_type, binding);
    memset(binding, 0, sizeof(*binding));
    return self;
}

static void *required_symbol(void *handle, const char *name) {
    void *fn = dlsym(handle, name);
    if (!fn) rb_raise(rb_eLoadError, "required study symbol %s is unavailable", name);
    return fn;
}

static VALUE initialize_binding(VALUE self, VALUE path) {
    binding_t *binding;
    TypedData_Get_Struct(self, binding_t, &binding_type, binding);
    if (binding->handle) rb_raise(rb_eRuntimeError, "library is already initialized");
    binding->handle = dlopen(StringValueCStr(path), RTLD_NOW | RTLD_LOCAL);
    if (!binding->handle) rb_raise(rb_eLoadError, "cannot open study library: %s", dlerror());
    binding->profile = (rr_profile_fn)required_symbol(binding->handle, "rr_profile");
    binding->control = (rr_control_fn)required_symbol(binding->handle, "rr_control");
    binding->challenge = (rr_control_fn)required_symbol(binding->handle, "rr_challenge");
    return self;
}

static uint64_t positive_width(VALUE value) {
    if (RB_FIXNUM_P(value) && FIX2LONG(value) > 0)
        return (uint64_t)FIX2LONG(value);
    if (RB_INTEGER_TYPE_P(value)) {
        uint64_t width;
        int sign = rb_integer_pack(value, &width, 1, sizeof(width), 0,
                                   INTEGER_PACK_LSWORD_FIRST | INTEGER_PACK_NATIVE_BYTE_ORDER);
        if (sign == 1) return width;
    }
    rb_raise(rb_eArgError, "width must be a positive uint64");
}

static VALUE sparse_profile(VALUE ticks, VALUE bytes, VALUE width) {
    VALUE values = RB_TYPE_P(ticks, T_STRING) ? rb_funcall(bytes, id_unpack, 1, word_format) : ticks;
    VALUE implementation = rb_const_get(rb_cObject, rb_intern("RankRasterProfile"));
    return rb_funcall(implementation, id_sparse, 2, values, width);
}

enum family { RANK, CONTROL, CHALLENGE };

static VALUE invoke(VALUE self, enum family method, unsigned mode, VALUE ticks, VALUE width_value) {
    binding_t *binding;
    TypedData_Get_Struct(self, binding_t, &binding_type, binding);
    if (!binding->challenge) rb_raise(rb_eRuntimeError, "library is uninitialized");

    uint64_t width = positive_width(width_value);
    VALUE bytes = ticks;
    if (!RB_TYPE_P(ticks, T_STRING)) {
        Check_Type(ticks, T_ARRAY);
        bytes = rb_funcall(ticks, id_pack, 1, word_format);
        Check_Type(bytes, T_STRING);
    }
    long length = RSTRING_LEN(bytes);
    if (length % (long)sizeof(uint64_t)) rb_raise(rb_eArgError, "incomplete uint64 tick");
    size_t n = (size_t)length / sizeof(uint64_t);
    uint64_t first = 0, last = 0;
    if (n) {
        memcpy(&first, RSTRING_PTR(bytes), sizeof(first));
        memcpy(&last, RSTRING_PTR(bytes) + length - sizeof(last), sizeof(last));
    }
    if (n < 2 || first == last)
        return rb_ary_new_from_args(1, rb_ary_new_from_args(2, SIZET2NUM(n), width_value));
    if (last < first) rb_raise(rb_eArgError, "descending endpoints");
    uint64_t span = last - first;
    if (width > 65536 || span >= (UINT64_C(4) << 20) || (span + 15) / 16 > n)
        return sparse_profile(ticks, bytes, width_value);

    size_t cap = width < n + 1 ? (size_t)width : n + 1;
    VALUE storage = 0;
    uint64_t *output = RB_ALLOCV_N(uint64_t, storage, 2 * cap);
    size_t used = 0;
    // Acquire the input pointer after any Ruby allocation. The GVL remains
    // held throughout the native call. The native ABI reads unaligned words.
    const void *input = RSTRING_PTR(bytes);
    int status;
    if (method == RANK)
        status = binding->profile(input, n, width, output, cap, &used);
    else {
        rr_control_fn fn = method == CONTROL ? binding->control : binding->challenge;
        status = fn(mode, input, n, width, output, cap, &used);
    }
    RB_GC_GUARD(bytes);
    if (status == 1) {
        RB_ALLOCV_END(storage);
        return sparse_profile(ticks, bytes, width_value);
    }
    if (status == 3) rb_memerror();
    if (status != 0) rb_raise(rb_eArgError, "invalid native profile arguments");
    if (used > cap) rb_raise(rb_eRuntimeError, "native output exceeds capacity");

    VALUE result = rb_ary_new_capa((long)used);
    for (size_t i = 0; i < used; ++i) {
        VALUE peak = ULL2NUM(output[2*i]);
        VALUE phases = ULL2NUM(output[2*i + 1]);
        rb_ary_push(result, rb_ary_new_from_args(2, peak, phases));
    }
    RB_ALLOCV_END(storage);
    return result;
}

static VALUE rank_method(VALUE self, VALUE ticks, VALUE width) {
    return invoke(self, RANK, 0, ticks, width);
}

static VALUE control_method(VALUE self, VALUE mode, VALUE ticks, VALUE width) {
    unsigned m = NUM2UINT(mode);
    if (m < 1 || m > 8) rb_raise(rb_eArgError, "unknown control");
    return invoke(self, CONTROL, m, ticks, width);
}

static VALUE challenge_method(VALUE self, VALUE mode, VALUE ticks, VALUE width) {
    unsigned m = NUM2UINT(mode);
    if (m < 1 || m > 7) rb_raise(rb_eArgError, "unknown challenge");
    return invoke(self, CHALLENGE, m, ticks, width);
}

void Init_packed_rank_ext(void) {
    VALUE mod = rb_define_module("PackedRankExtension");
    VALUE klass = rb_define_class_under(mod, "Library", rb_cObject);
    rb_define_alloc_func(klass, allocate_binding);
    rb_define_method(klass, "initialize", initialize_binding, 1);
    rb_define_method(klass, "profile", rank_method, 2);
    rb_define_method(klass, "control", control_method, 3);
    rb_define_method(klass, "challenge", challenge_method, 3);
    id_pack = rb_intern("pack");
    id_unpack = rb_intern("unpack");
    id_sparse = rb_intern("sparse");
    word_format = rb_obj_freeze(rb_str_new_cstr("Q*"));
    rb_global_variable(&word_format);
}
