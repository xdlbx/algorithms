"""Run catalog source correctness suites on the native host, without timing or publishing.

OTHER_PORT records include each suite, source paths, command result, and limitations.
OTHER_RECEIPT repeats per-port outcomes compactly, including omissions and failures.
Only --fetch-junit may download a dependency (a version- and SHA-pinned test launcher).
Set JUNIT_JAR for offline use. No OS packages, project packages or gems are installed.
"""

import argparse
import ctypes
import hashlib
import json
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
LANGUAGES = ('ruby', 'cpp', 'go', 'java', 'javascript', 'swift', 'csharp')
JUNIT = 'junit-platform-console-standalone-1.12.2.jar'
JUNIT_URL = 'https://repo.maven.apache.org/maven2/org/junit/platform/junit-platform-console-standalone/1.12.2/' + JUNIT
JUNIT_SHA = '329bd10288875a74d04c9ca6b7c9889c265ddf87b21a9ea42a7f7392f391472a'
SYSTEM = platform.system()


class Unavailable(Exception):
    """An absent or incompatible prerequisite, distinct from a failed source test."""


class CommandError(Exception):
    pass


def emit(prefix, obj):
    print(prefix, json.dumps(obj, ensure_ascii=True, separators=(',', ':')), flush=True)


def call(args, cwd=None, env=None, timeout=210):
    args = list(map(str, args))
    try:
        p = subprocess.run(args, cwd=cwd, env=env, timeout=timeout, text=True,
                           encoding='utf-8', errors='replace',
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise CommandError(str(e)) from e
    if p.returncode:
        raise CommandError(f'{args[0]} exit {p.returncode}: {p.stdout.strip()[-2200:]}')
    return p.stdout.strip()


def arch(text):
    name = re.split(r'[- ]', text.strip().lower())[0]
    return {'x64': 'X64', 'amd64': 'X64', 'x86_64': 'X64', 'x86_64h': 'X64',
            'arm64': 'ARM64', 'arm64e': 'ARM64', 'aarch64': 'ARM64'}.get(name, name.upper())


def machine():
    if SYSTEM == 'Windows':
        kernel = ctypes.windll.kernel32
        proc, native = ctypes.c_ushort(), ctypes.c_ushort()
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        fn = kernel.IsWow64Process2
        fn.argtypes = (ctypes.c_void_p, ctypes.POINTER(ctypes.c_ushort), ctypes.POINTER(ctypes.c_ushort))
        if not fn(kernel.GetCurrentProcess(), ctypes.byref(proc), ctypes.byref(native)):
            raise OSError('IsWow64Process2 failed')
        return {0x8664: 'X64', 0xAA64: 'ARM64'}.get(native.value, hex(native.value))
    if SYSTEM == 'Darwin' and call(['sysctl', '-in', 'hw.optional.arm64']) == '1':
        return 'ARM64'
    return arch(platform.machine())


def candidates(name, extras=()):
    seen = set()
    for path in [*extras, shutil.which(name)]:
        if path and Path(path).is_file() and str(path) not in seen:
            seen.add(str(path))
            yield str(path)


def pick(paths, probe, target):
    notes = []
    for binary in paths:
        try:
            info = probe(binary)
            if arch(info['target']) == target:
                info['executable'] = binary
                return info
            notes.append(f"{binary} targets {info['target']}, host {target}")
        except (CommandError, Unavailable, ValueError, KeyError, IndexError, AttributeError) as e:
            notes.append(f'{binary}: {e}')
    raise Unavailable('; '.join(notes)[-1800:] or 'No installed executable found')


def ruby_tool(target):
    choices = [Path(p) / 'opt/ruby/bin/ruby' for p in ('/opt/homebrew','/usr/local')] if SYSTEM == 'Darwin' else []
    if SYSTEM == 'Windows':
        choices += sorted(Path(os.environ.get('SystemDrive', 'C:') + '/').glob('Ruby*/bin/ruby.exe'),reverse=True)
    cache = os.environ.get('RUNNER_TOOL_CACHE')
    if cache:
        suffix = 'ruby.exe' if SYSTEM == 'Windows' else 'ruby'
        choices += sorted(Path(cache).glob(f'Ruby/*/*/bin/{suffix}'), reverse=True)
    def probe(binary):
        version, cpu = call([binary, '-rrbconfig', '-e', 'puts RUBY_VERSION, RbConfig::CONFIG.fetch("host_cpu")']).splitlines()[-2:]
        if tuple(map(int, version.split('.')[:2])) < (2, 7):
            raise Unavailable('Ruby ' + version + ' predates all catalog gemspecs')
        return dict(version=version, target=cpu)
    return pick(candidates('ruby', choices), probe, target)


def cpp_tool(target, tmp):
    exe = tmp / ('arch.exe' if SYSTEM == 'Windows' else 'arch')
    source = tmp / 'arch.cpp'
    source.write_text('''#include <iostream>
int main() {
#if defined(__aarch64__) || defined(_M_ARM64)
  std::cout << "ARM64";
#elif defined(__x86_64__) || defined(_M_X64)
  std::cout << "X64";
#else
  std::cout << "other";
#endif
}''', encoding='utf-8')
    names = ['clang++', 'g++', 'c++']
    choices = []
    if SYSTEM == 'Windows':
        for var in ('ProgramW6432', 'ProgramFiles'):
            if os.environ.get(var):
                choices.append(Path(os.environ[var]) / 'LLVM/bin/clang++.exe')
    choices += [shutil.which(v) for v in names]
    def probe(binary):
        flags = ['-std=c++20', '-O2']
        if SYSTEM == 'Windows' and 'clang' in Path(binary).name.lower():
            flags += ['--target=' + ('aarch64' if target == 'ARM64' else 'x86_64') + '-pc-windows-msvc']
        elif SYSTEM == 'Darwin':
            flags += ['-arch', 'arm64' if target == 'ARM64' else 'x86_64']
        version = call([binary, '--version']).splitlines()[0]
        call([binary, *flags, source, '-o', exe])
        return dict(version=version, target=call([exe]), flags=flags)
    try:
        return pick(candidates('c++', choices), probe, target)
    except Unavailable as initial:
        if SYSTEM != 'Windows' or not shutil.which('cmake'):
            raise
        # The standard Microsoft image may expose an SDK through Visual Studio
        # rather than PATH. Select the target platform explicitly for both builds.
        cpu = 'ARM64' if target == 'ARM64' else 'x64'
        project = tmp / 'msvc-probe'
        project.mkdir()
        shutil.copyfile(source,project/'arch.cpp')
        (project/'CMakeLists.txt').write_text(
            'cmake_minimum_required(VERSION 3.16)\nproject(probe LANGUAGES CXX)\n'
            'add_executable(probe arch.cpp)\n'
            'file(WRITE "${CMAKE_BINARY_DIR}/compiler.txt" '
            '"${CMAKE_CXX_COMPILER_ID} ${CMAKE_CXX_COMPILER_VERSION}")\n')
        build = project/'build'
        try:
            call(['cmake','-S',project,'-B',build,'-A',cpu])
            call(['cmake','--build',build,'--config','Release'])
            runtime = call([build/'Release/probe.exe'])
            if arch(runtime) != target:
                raise Unavailable('CMake compiler emitted '+runtime)
            return dict(version=(build/'compiler.txt').read_text(),target=runtime,
                        executable=shutil.which('cmake'),cmake_platform=cpu)
        except CommandError as e:
            raise Unavailable(f'{initial}; Visual Studio target {cpu}: {e}') from e


def java_tool(target, tmp, fetch):
    envarch = 'ARM64' if target == 'ARM64' else 'X64'
    homes = [os.getenv('JAVA_HOME_' + str(v) + '_' + envarch) for v in (21, 17, 25)]
    homes.append(os.getenv('JAVA_HOME'))
    suffix = 'java.exe' if SYSTEM == 'Windows' else 'java'
    choices = [Path(p)/'bin'/suffix for p in homes if p]
    def probe(binary):
        props = call([binary, '-XshowSettings:properties', '-version'])
        version = re.search(r'(?m)^\s*java.version = (\S+)', props).group(1)
        if int(version.split('.')[0]) < 17:
            raise Unavailable('Java 17 or later required')
        cpu = re.search(r'(?m)^\s*os.arch = (\S+)', props).group(1)
        home = re.search(r'(?m)^\s*java.home = ([^\r\n]+)', props).group(1).strip()
        javac = Path(home) / 'bin' / ('javac.exe' if SYSTEM == 'Windows' else 'javac')
        if not javac.is_file():
            raise Unavailable('JDK compiler absent from selected java.home')
        return dict(version=version, target=cpu, javac=str(javac), compiler=call([javac, '-version']))
    info = pick(candidates('java', choices), probe, target)
    if os.getenv('JUNIT_JAR'):
        jar = Path(os.environ['JUNIT_JAR']).resolve()
    elif fetch:
        jar = tmp / JUNIT
        with urllib.request.urlopen(JUNIT_URL, timeout=45) as src:
            jar.write_bytes(src.read())
    else:
        raise Unavailable('JUnit launcher absent; set JUNIT_JAR or enable --fetch-junit')
    if not jar.is_file() or hashlib.sha256(jar.read_bytes()).hexdigest() != JUNIT_SHA:
        raise ValueError('JUnit test launcher missing or SHA-256 differs from pinned Maven Central artifact')
    return {**info, 'junit':str(jar), 'junit_sha256':JUNIT_SHA}


def swift_environment():
    env = os.environ.copy()
    if env.get('CATALOG_SWIFT_EXE'):
        compiler = Path(env['CATALOG_SWIFT_EXE'])
        env['PATH'] = os.pathsep.join([str(compiler.parent),env['CATALOG_SWIFT_RUNTIME'],env['PATH']])
        env['SDKROOT'] = env['CATALOG_SWIFT_SDK']
    return env


def tool(lang, target, tmp, fetch):
    if lang == 'ruby':
        return ruby_tool(target)
    if lang == 'cpp':
        return cpp_tool(target, tmp)
    if lang == 'java':
        return java_tool(target, tmp, fetch)
    if lang == 'go':
        def go(binary):
            env = dict(os.environ, GOTOOLCHAIN='local', GOPROXY='off')
            info = json.loads(call([binary, 'env', '-json', 'GOVERSION', 'GOARCH', 'GOOS','GOHOSTARCH'], env=env))
            if tuple(map(int, re.match(r'go(\d+)\.(\d+)', info['GOVERSION']).groups())) < (1,22):
                raise Unavailable('Go 1.22+ required')
            if info['GOOS'] != {'Windows':'windows','Darwin':'darwin','Linux':'linux'}[SYSTEM]:
                raise Unavailable('cross-OS target ' + info['GOOS'])
            return dict(version=info['GOVERSION'], target=info['GOARCH'], host=info['GOHOSTARCH'])
        return pick(candidates('go'), go, target)
    if lang == 'javascript':
        def node(binary):
            version, cpu = json.loads(call([binary, '-p', 'JSON.stringify([process.versions.node,process.arch])']))
            if int(version.split('.')[0]) < 18:
                raise Unavailable('node:test requires Node 18+')
            return dict(version=version, target=cpu)
        return pick(candidates('node'), node, target)
    if lang == 'swift':
        def swift(binary):
            env = swift_environment()
            triple = json.loads(call([binary, '-print-target-info'],env=env))['target']['triple']
            version = call([binary, '--version'],env=env).splitlines()[0]
            return dict(version=version, target=triple)
        installed = os.environ.get('CATALOG_SWIFT_EXE')
        return pick([installed] if installed else candidates('swift'), swift, target)
    def dotnet(binary):
        desc = call([binary, '--info'])
        version = call([binary, '--version'])
        if int(version.split('.')[0]) < 10 or not re.search(r'Microsoft\.NETCore\.App 10\.',call([binary, '--list-runtimes'])):
            raise Unavailable('net10.0 SDK/targeting pack/runtime required; active SDK ' + version)
        cpu = re.search(r'(?im)^\s*Architecture:\s*(\S+)', desc).group(1)
        return dict(version=version, target=cpu)
    return pick(candidates('dotnet'), dotnet, target)

# These three Ruby suites already expose their complete differential input streams
# independently of Minitest. Run the actual repository oracles without a gem install.
RUBY_CASES = {
    'cadence-fold-counter': '''CadenceCases.each { |xs,w,c,want| raise "count mismatch" unless CadenceFoldCounter.count(xs,w,c)==want; n+=1 }
CadenceFoldCounterEdges.check
raise unless CadenceFoldCounter.count((0...1_000_000).to_a,1,1)==1
raise unless CadenceFoldCounter.count([3]*1_000_000,2**64-1,7)==0''',
    'peak-pair-profile': 'PeakPairCases',
    'rank-raster-profile': 'RankRasterCases'
}


def ruby_cases(slug):
    spec = RUBY_CASES[slug]
    if slug != 'cadence-fold-counter':
        mod = 'PeakPairProfile' if slug == 'peak-pair-profile' else 'RankRasterProfile'
        spec = f'''[:exhaustive, :boundaries].each do |kind|
  {spec}.public_send(kind) {{ |xs,w,want| raise "profile mismatch" unless {mod}.profile(xs,w)==want; n+=1 }}
end
raise unless {mod}.profile([73]*1_000_000,2**64-1)==[[1_000_000,2**64-1]]
raise unless {mod}.profile((0...100_000).to_a,60)==[[60,60]]'''
    return 'require_relative "test/cases"; n=0\n' + spec + '\nputs "#{n} differential inputs plus large and boundary assertions"'


def csharp(source, tmp, binary, target):
    # Compile the exact source and the two public API consumers as an offline
    # net10.0 project. This tests source semantics independently of NuGet packaging.
    for p in (source/'src/ExactSlotSort.cs', source/'tests/consumer/Program.cs'):
        shutil.copyfile(p, tmp/p.name)
    with (tmp/'Program.cs').open('a', encoding='utf-8') as f:
        f.write('''
if (System.Runtime.InteropServices.RuntimeInformation.ProcessArchitecture.ToString().ToUpperInvariant() != "TARGET")
    throw new Exception("Runtime process used a different architecture");
ulong[] alphabet = [0UL, 1UL, 3UL, 1UL << 63, ulong.MaxValue - 1, ulong.MaxValue];
int cases = 0;
for (int size=0; size<=5; ++size) {
    int limit=(int)Math.Pow(alphabet.Length,size);
    for(int code=0;code<limit;++code) {
        int d=code;
        var input=new ulong[size];
        for(int i=0;i<size;++i) {input[i]=alphabet[d%alphabet.Length]; d/=alphabet.Length;}
        var expected=(ulong[])input.Clone();
        var second=(ulong[])input.Clone();
        Array.Sort(expected);
        var route=ExactSlotSort.SortWithRoute(input);
        if (ExactSlotSort.Sort(second)!=(route==ExactSlotRoute.Placed) ||
            !expected.SequenceEqual(input) || !expected.SequenceEqual(second))
            throw new Exception($"Exhaustive source mismatch at {size}/{code}");
        ++cases;
    }
}
Console.WriteLine($"{cases} exhaustive unsigned-boundary arrays checked through both public entries");
'''.replace('TARGET', target))
    (tmp/'Catalog.csproj').write_text('''<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
<OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings>
<Version>0.1.0-research.1</Version><Nullable>enable</Nullable><NuGetAudit>false</NuGetAudit>
</PropertyGroup></Project>''', encoding='utf-8')
    (tmp/'NuGet.Config').write_text('<configuration><packageSources><clear/></packageSources></configuration>')
    env = dict(os.environ, DOTNET_NOLOGO='1', DOTNET_CLI_TELEMETRY_OPTOUT='1',
               DOTNET_CLI_HOME=str(tmp/'cli'), DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true',
               NUGET_PACKAGES=str(tmp/'packages'))
    call([binary, 'restore', '--configfile', 'NuGet.Config'], tmp, env)
    return call([binary,'run','--no-restore','-c','Release'], tmp, env)


def confirmed_swift(output):
    if '9,331 exhaustive input arrays and explicit routes passed' not in output:
        raise ValueError('Swift test did not report its exhaustive run: ' + output[-600:])
    return output


def suite_name(slug, lang, target):
    if lang == 'swift' and SYSTEM == 'Windows' and target == 'X64':
        return 'swift build -c release --product MeanWidthPairSortChecks; native PE executable'
    if lang == 'ruby':
        return ('ruby test/cases.rb differential streams + large cases (source API)' if slug in RUBY_CASES
                else 'ruby test_' + ('sorter' if slug.endswith('-sort') else 'counter') + '.rb')
    return {'go':'go test -count=1 -v . (module root)', 'java':'JUnit Jupiter 5.12.2 src/test/java via Console 1.12.2',
            'cpp':'compile and execute cpp/test.cpp (C++20, assertions enabled)',
            'javascript':'node --test test/sort.test.mjs', 'swift':'swift run -c release MeanWidthPairSortChecks',
            'csharp':'offline net10.0 source + tests/consumer/Program.cs and 9,331 exhaustive unsigned arrays'}[lang]


def run_suite(path, lang, info, tmp, target):
    slug = path.parent.name
    binary = info['executable']
    if lang == 'ruby':
        if slug in ('rank-raster-profile','peak-pair-profile') and int(info['version'].split('.')[0]) < 3:
            raise Unavailable('gemspec requires Ruby >= 3.0; found ' + info['version'])
        if slug in RUBY_CASES:
            return call([binary, '-e', ruby_cases(slug)], path)
        file = 'test_sorter.rb' if slug.endswith('-sort') else 'test_counter.rb'
        return call([binary, file], path)
    if lang == 'cpp':
        if 'cmake_platform' in info:
            call([binary,'-S',path,'-B',tmp,'-A',info['cmake_platform'],'-DBUILD_TESTING=ON',
                  '-DCMAKE_CXX_FLAGS_RELEASE=/O2'], path)
            call([binary,'--build',tmp,'--config','Release'], path)
            result = call(['ctest','-C','Release','--output-on-failure','--no-tests=error'],tmp)
            if '100% tests passed' not in result:
                raise ValueError('CTest did not confirm execution: ' + result[-500:])
            return result
        exe = tmp/('suite.exe' if SYSTEM == 'Windows' else 'suite')
        call([binary, *info['flags'], 'test.cpp', '-o', exe], path)
        return call([exe], path) or 'test.cpp returned exit 0'
    if lang == 'go':
        env = dict(os.environ, GOTOOLCHAIN='local', GOPROXY='off', GOSUMDB='off', GOWORK='off')
        result = call([binary, 'test','-count=1','-v','.'], path, env)
        tests = re.findall(r'(?m)^--- PASS: (\S+)', result)
        skipped = re.findall(r'(?m)^--- SKIP: (\S+)', result)
        if not tests:
            raise ValueError('module produced no passing tests')
        return f'{len(tests)} passing tests; skipped={skipped}; {result.splitlines()[-1]}'
    if lang == 'java':
        clazz = ''.join(s.title() for s in slug.split('-'))
        testfile, = (path/'src/test/java').rglob('*Test.java')
        package = re.search(r'^package ([^;]+);', testfile.read_text(), re.M).group(1)
        call([info['javac'],'--release','17','-encoding','UTF-8','-cp',info['junit'],'-d',tmp,
              path/(clazz+'.java'),testfile], path)
        result = call([binary,'-Xmx768m','-jar',info['junit'],'execute','--disable-banner',
                       '--disable-ansi-colors','--details','summary','--fail-if-no-tests',
                       '--class-path',tmp,'--select-class',package+'.'+testfile.stem], path)
        tests = re.search(r'(\d+) tests successful',result)
        if not tests or int(tests.group(1)) == 0:
            raise ValueError('JUnit did not report any successful tests: '+result[-400:])
        return '; '.join(s.strip()[1:-1].strip() for s in result.splitlines() if 'tests ' in s)
    if lang == 'javascript':
        return call([binary,'--test','test/sort.test.mjs'], path)
    if lang == 'swift':
        env = swift_environment()
        build = tmp/'build'
        product = 'MeanWidthPairSortChecks'
        if SYSTEM == 'Windows' and target == 'X64':
            # SwiftPM 6.4.1 can build the PE correctly but its "run" launcher
            # attempts to exec the suffixless product name under out/Products.
            call([binary,'build','-c','release','--scratch-path',build,'--product',product],
                 path,env,timeout=400)
            outputs = sorted(build.rglob(product+'.exe'))
            if not outputs:
                outputs = sorted(f for f in build.rglob(product) if f.is_file())
            if not outputs:
                raise ValueError(f'SwiftPM did not emit {product} under its build directory')
            exe = outputs[0]
            with exe.open('rb') as f:
                if f.read(2) != b'MZ':
                    raise ValueError(f'Unrecognized Windows executable: {exe}')
                f.seek(0x3c)
                f.seek(struct.unpack('<I', f.read(4))[0])
                signature, cpu = struct.unpack('<4sH', f.read(6))
            if signature != b'PE\0\0' or cpu != {'X64':0x8664,'ARM64':0xaa64}[target]:
                raise ValueError(f'SwiftPM PE machine {cpu:#x} does not match {target}')
            if not exe.suffix:
                # Some Swift Build backends emit the PE without Win32's suffix.
                exe = Path(shutil.copyfile(exe,exe.with_suffix('.exe')))
            output = call([exe],path,env)
            return f'{exe.relative_to(build)}; PE machine {cpu:#x}; {confirmed_swift(output)}'
        output = call([binary,'run','-c','release','--scratch-path',build,product],path,env,timeout=400)
        return confirmed_swift(output)
    return csharp(path,tmp,binary,target)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--fetch-junit',action='store_true')
    ap.add_argument('--require-complete', action='store_true', help='emit every diagnosis but fail the job if any port was skipped')
    ap.add_argument('--expected-arch',default=os.getenv('CATALOG_ARCH'))
    ap.add_argument('--runner-label',default=os.getenv('CATALOG_LABEL','local'))
    ap.add_argument('--languages',nargs='+',choices=LANGUAGES,default=LANGUAGES)
    args = ap.parse_args()
    head = os.getenv('GITHUB_SHA') or call(['git','rev-parse','HEAD'],ROOT)
    # The full Git index is available even in our sparse checkout. A checkout
    # pattern accidentally omitting an entire port must not produce a false pass.
    tracked = call(['git','ls-files','sorting','intervals'],ROOT).splitlines()
    inventory = {lang:sorted({ROOT.joinpath(*file.split('/')[:3]) for file in tracked
                              if len(file.split('/')) > 3 and file.split('/')[2] == lang})
                 for lang in args.languages}
    summary = dict(schema=1,label=args.runner_label,sha=head,system=SYSTEM,platform=platform.platform(),
                   runner_arch=os.getenv('RUNNER_ARCH'),tools={},ports={})
    failed = False
    try:
        target = machine()
        expected = arch(args.expected_arch) if args.expected_arch else target
        summary.update(native_arch=target, expected_arch=expected)
        if target not in ('X64','ARM64') or expected != target or (
                os.getenv('RUNNER_ARCH') and arch(os.environ['RUNNER_ARCH']) != expected):
            raise ValueError(f'native host {target}, expected {expected}, RUNNER_ARCH={os.getenv("RUNNER_ARCH")}')
        with tempfile.TemporaryDirectory(prefix='catalog-source-') as scratch:
            temp = Path(scratch)
            for lang in args.languages:
                paths = inventory[lang]
                state, reason, info = 'passed', '', {}
                try:
                    info = tool(lang,target,temp,args.fetch_junit)
                except Unavailable as e:
                    state, reason = 'skipped', str(e)
                except Exception as e:
                    state, reason = 'failed', f'{type(e).__name__}: {e}'
                summary['tools'][lang] = dict(info) if info else dict(status=state, reason=reason)
                for path in paths:
                    key = path.relative_to(ROOT).as_posix()
                    row = dict(port=key,language=lang,status=state,suite=suite_name(path.parent.name, lang, target))
                    if info:
                        row['target'] = info['target']
                    if reason:
                        row['reason'] = reason
                    if not path.is_dir():
                        row.update(status='failed', reason='Tracked port omitted by checkout')
                    elif state == 'passed':
                        try:
                            tmp = temp / (path.parent.name+'-'+lang)
                            tmp.mkdir()
                            row['detail'] = run_suite(path,lang,info,tmp,target)[-1000:]
                        except Unavailable as e:
                            row.update(status='skipped',reason=str(e))
                        except Exception as e:
                            row.update(status='failed',reason=f'{type(e).__name__}: {e}')
                    failed |= row['status']=='failed'
                    summary['ports'][key] = {k:v for k,v in row.items() if k not in ('port','language','detail')}
                    emit('OTHER_PORT',row)
    except Exception as e:
        failed = True
        summary['error'] = f'{type(e).__name__}: {e}'
    summary['counts'] = dict(Counter(row['status'] for row in summary['ports'].values()))
    if args.require_complete and summary['counts'].get('skipped'):
        failed = True
    summary['exit'] = int(failed)
    emit('OTHER_RECEIPT',summary)
    return int(failed)


if __name__ == '__main__':
    sys.exit(main())
