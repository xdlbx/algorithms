"""Package Rust offline and compile a separate consumer using the extracted archive."""
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import tomllib

leaf=Path(__file__).resolve().parents[4]
crate=leaf/"rust"
with tempfile.TemporaryDirectory() as temp:
    out=Path(temp)
    env={**os.environ,"CARGO_TARGET_DIR":str(out/"package-target"),"CARGO_HOME":str(out/"empty-cargo-home")}
    def cargo(*args,wd=out):
        subprocess.run(["cargo",*args],cwd=wd,env=env,check=True)
    cargo("package","--offline","--allow-dirty","--manifest-path",str(crate/"Cargo.toml"))
    metadata=tomllib.loads((crate/"Cargo.toml").read_text())["package"]
    name=f"{metadata['name']}-{metadata['version']}"
    archive=out/"package-target/package"/(name+".crate")
    with tarfile.open(archive) as tar:
        tar.extractall(path=out/"source",filter="data")
    extracted=out/"source"/name
    env["CARGO_TARGET_DIR"]=str(out/"fresh-consumer-target")
    cargo("test","--offline","--release","--manifest-path",str(extracted/"Cargo.toml"))
    consumer=out/"consumer"
    (consumer/"src").mkdir(parents=True)
    (consumer/"Cargo.toml").write_text(
        '[package]\nname="standalone-smoke"\nversion="0.0.0"\nedition="2021"\n'
        f'[dependencies]\nrank-raster-profile={{path="../source/{name}"}}\n')
    (consumer/"src/main.rs").write_text("""use rank_raster_profile::profile;
fn main() {
    assert_eq!(profile(&[0, 1, 5, 5], 5), vec![(2, 4), (3, 1)]);
    assert_eq!(profile(&[0, u64::MAX - 1], u64::MAX), vec![(1, u64::MAX - 1), (2, 1)]);
    assert_eq!(profile(&[], u64::MAX), vec![(0, u64::MAX)]);
}
""")
    cargo("run","--release","--offline",wd=consumer)
    print("Verified packaged crate, all integration tests and fresh external consumer offline.")
