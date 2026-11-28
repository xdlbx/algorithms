use rank_raster_profile::profile;

fn main() {
    // Seconds after noon. The first pickup falls just before a clock minute.
    let pickups = [59, 60, 61];
    let bin_seconds = 60;
    let alert_threshold = 2;
    let mut alerting_offsets = 0;

    for (peak, offsets) in profile(&pickups, bin_seconds) {
        println!("{offsets} alignments have a busiest bin of {peak} pickups.");
        if peak > alert_threshold {
            alerting_offsets += offsets;
        }
    }
    println!("The alert fires for {alerting_offsets} of {bin_seconds} possible clock offsets.");
}
