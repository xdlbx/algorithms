use rank_raster_profile::profile;

#[test]
fn rank_storage_edges_and_high_coordinates() {
    for count in [65_534usize, 65_535, 65_536, 65_537] {
        let x = vec![u64::MAX; count];
        for w in [1, 60, 300, 900, 3600, u64::MAX] {
            assert_eq!(profile(&x, w), vec![(count, w)]);
        }
    }
    // Width two and an odd separation of at least three keep both duplicate
    // groups in distinct bins at every phase, including near the unsigned limit.
    let mut x = vec![u64::MAX - 3; 32_768];
    x.extend(std::iter::repeat_n(u64::MAX, 32_769));
    assert_eq!(profile(&x, 2), vec![(32_769, 2)]);
    // At width MAX, two extremal groups at 0 and MAX never share a bin.
    assert_eq!(
        profile(&[0, 0, u64::MAX, u64::MAX, u64::MAX], u64::MAX),
        vec![(3, u64::MAX)]
    );
}
