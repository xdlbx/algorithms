"""Map a qualified nested source module to its annotated tag and flat ZIP stem."""
import re


def identity(directory, slug, language, version):
    parts = directory.split("/")
    if (len(parts) != 2 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", parts[0]) or parts[1] != slug
            or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug)
            or not re.fullmatch(r"[a-z][a-z0-9]*", language)
            or not re.fullmatch(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)", version)):
        raise ValueError(f"invalid scoped release name: {directory} {language} {version}")
    stem = f"{slug}-{language}-v{version}"
    return (f"{directory}/go/v{version}" if language == "go" else stem), stem


def verified_catalog(commit):
    """Execute the target main revision's public evidence gate before changing any GitHub state."""
    import json
    import os
    from pathlib import Path
    import subprocess
    import sys
    from tempfile import TemporaryDirectory

    source = Path.cwd().resolve()
    with TemporaryDirectory() as tmp:
        audit = Path(tmp).resolve() / "catalog"
        subprocess.run(["git","clone","--quiet","--local","--no-checkout","--",str(source),str(audit)],check=True)
        subprocess.run(["git","-C",str(audit),"checkout","--quiet","--detach",commit],check=True)
        verifier = audit / "sorting/exact-slot-sort/python/release/public_evidence.py"
        if not verifier.is_file() or verifier.resolve() != verifier:
            raise ValueError("queued main source has no public workload evidence verifier")
        # The offline checker needs neither access to private credentials nor a registry client.
        env = {k:os.environ[k] for k in ("PATH","LANG","LC_ALL","SYSTEMROOT") if k in os.environ}
        proc = subprocess.run([sys.executable,"-I",str(verifier),"--root",str(audit)],check=True,
                              env=env,cwd=audit,capture_output=True,text=True)
        matched = json.loads(proc.stdout)
        if not isinstance(matched,list) or not all(isinstance(x,str) for x in matched) or len(set(matched))!=len(matched):
            raise ValueError("invalid public evidence checker output")
        return set(matched)
