pub fn paired_probe(keys: &[u64], w: u64, c: usize) -> u64 {
    if keys.len() <= c || keys.iter().zip(&keys[c..]).all(|(&a, &b)| b - a >= w) {
        return w;
    }
    let mut k = 2;
    while k <= 64 && k <= (keys.len() - 1) / c {
        let span = w.saturating_mul(k as u64 - 1);
        if keys
            .iter()
            .zip(&keys[k * c..])
            .any(|(&a, &b)| b - a <= span)
        {
            return 0;
        }
        k *= 2;
    }
    phase_window_counter::count(keys, w, c)
}
