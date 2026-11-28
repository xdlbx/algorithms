#include <stdio.h>
#include <htslib/bgzf.h>
#include <zstd.h>

size_t line_seek_compress(void *output, size_t capacity, const void *input, size_t length) {
    return ZSTD_compress(output, capacity, input, length, 3);
}

BGZF *line_seek_open_bgzf(const char *path) {
    BGZF *file = bgzf_open(path, "r");
    if (file != NULL && bgzf_index_load(file, path, ".gzi") != 0) {
        int status = bgzf_close(file);
        (void)status;
        return NULL;
    }
    return file;
}

ssize_t line_seek_read_bgzf(BGZF *file, void *output, size_t length, long long offset) {
    if (bgzf_useek(file, offset, SEEK_SET) != 0) return -1;
    return bgzf_read(file, output, length);
}

int line_seek_close_bgzf(BGZF *file) {
    return bgzf_close(file);
}
