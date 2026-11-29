//! One Ruby-to-native transition per buffer. Both framers use the same NOSJ field lookup.
use core::arch::aarch64::*;
use memchr::{memchr, memchr_iter};
use nosj::scalars::{parse_string, StrPart};

struct Lookup<'a> {
    query: &'a [u8],
    buffers: nosj::Buffers,
    decoded: Vec<u8>,
}

impl Lookup<'_> {
    fn matches(&mut self, line: &[u8]) -> Result<bool, ()> {
        // The API contract supplies valid UTF-8 and LF is a single ASCII byte.
        let line = unsafe { std::str::from_utf8_unchecked(line) };
        let Some(field) = nosj::pointer(line, "/type", &mut self.buffers).map_err(|_| ())? else {
            return Ok(false);
        };
        let raw = field.as_bytes();
        if raw.first() != Some(&b'"') {
            return Ok(false);
        }
        let content = &raw[1..raw.len() - 1];
        if memchr(b'\\', content).is_none() {
            return Ok(content == self.query);
        }
        // NOSJ returned a complete string token starting at the opening quote.
        let (part, _) = unsafe { parse_string(raw, 0, &mut self.decoded) }.map_err(|_| ())?;
        Ok(match part {
            StrPart::Borrowed(text) | StrPart::Decoded(text) => text.as_bytes() == self.query,
            StrPart::DecodedRaw(bytes) => bytes == self.query,
        })
    }
}

// AArch64 has Advanced SIMD. Every load stays within the borrowed 64-byte chunk.
fn contains_lf(block: &[u8; 64]) -> bool {
    unsafe {
        let lf = vdupq_n_u8(b'\n');
        let p = block.as_ptr();
        let a = vceqq_u8(vld1q_u8(p), lf);
        let b = vceqq_u8(vld1q_u8(p.add(16)), lf);
        let c = vceqq_u8(vld1q_u8(p.add(32)), lf);
        let d = vceqq_u8(vld1q_u8(p.add(48)), lf);
        vmaxvq_u8(vorrq_u8(vorrq_u8(a, b), vorrq_u8(c, d))) != 0
    }
}

fn count(bytes: &[u8], query: &[u8], grouped: bool) -> Result<i64, ()> {
    let mut lookup = Lookup {
        query,
        buffers: nosj::Buffers::new(),
        decoded: Vec::new(),
    };
    let mut total = 0;
    let mut start = 0;
    let mut collect = |offset, slice: &[u8]| -> Result<(), ()> {
        for local in memchr_iter(b'\n', slice) {
            let end = offset + local;
            total += i64::from(lookup.matches(&bytes[start..end])?);
            start = end + 1;
        }
        Ok(())
    };
    if grouped {
        let mut chunks = bytes.chunks_exact(64);
        for (i, chunk) in chunks.by_ref().enumerate() {
            if contains_lf(chunk.try_into().unwrap()) {
                collect(64 * i, chunk)?;
            }
        }
        let tail = chunks.remainder();
        collect(bytes.len() - tail.len(), tail)?;
    } else {
        collect(0, bytes)?;
    }
    if start < bytes.len() {
        total += i64::from(lookup.matches(&bytes[start..])?);
    }
    Ok(total)
}

/// # Safety
/// Both pointers must identify live Ruby string buffers of the given sizes throughout this call.
/// The NDJSON and query satisfy the study's valid UTF-8 and JSON input contract.
#[no_mangle]
pub unsafe extern "C" fn gj_nosj(
    grouped: u32,
    data: *const u8,
    size: usize,
    query: *const u8,
    query_size: usize,
) -> i64 {
    let input = std::slice::from_raw_parts(data, size);
    let query = std::slice::from_raw_parts(query, query_size);
    count(input, query, grouped != 0).unwrap_or(-1)
}
