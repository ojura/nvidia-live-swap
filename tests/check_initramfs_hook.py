#!/usr/bin/python3
"""Test initramfs/zz-no-nvidia with real mkinitramfs builds and with direct
runs on throwaway trees.

The builds run mkinitramfs as an ordinary user with -d, a copy of
/etc/initramfs-tools, for the running kernel, whose updates/dkms has to hold
NVIDIA's DKMS modules. A local hook named add-nvidia adds nvidia,
nvidia-modeset and nvidia-drm with manual_add_modules, as Ubuntu's
framebuffer-nvidia hook does when DKMS built them uncompressed. mkinitramfs
runs the local hooks in name order, so add-nvidia runs before zz-no-nvidia.
Without zz-no-nvidia, the image has to hold the three modules and the driver's
firmware directory, which shows that add-nvidia adds them. With zz-no-nvidia,
the build has to succeed, the image has to hold neither the modules nor the
firmware directory, and the build's modules.dep must not list a module of
updates/dkms. The image with zz-no-nvidia has to hold the files of the image
without it, less the updates directory and the driver's firmware directory.
The modules of the kernel that the NVIDIA modules pulled in, such as
drm_display_helper, stay in both images.

The direct runs set DESTDIR and version as mkinitramfs does. One tree holds a
decompressed nvidia-drm.ko, as framebuffer-nvidia copies it, a compressed
nvidia-modeset.ko.zst, both from the running kernel's updates/dkms, the
driver's firmware directory, the firmware of another driver and another
module in updates/dkms. The hook has to remove the two NVIDIA modules and the
driver's firmware directory, and keep the other files and their directories.
A tree that holds only NVIDIA's files has to end up without the updates and
firmware directories. The hook has to answer prereqs with an empty line.

The test needs mkinitramfs, lsinitramfs, modinfo and zstd, and NVIDIA's DKMS
modules for the running kernel. The two builds take about 40 seconds."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

SRC = Path(__file__).resolve().parent.parent
HOOK = SRC / 'initramfs/zz-no-nvidia'
KERNEL = os.uname().release
DKMS = Path('/lib/modules') / KERNEL / 'updates/dkms'
BASE = Path(tempfile.mkdtemp(prefix='initramfs-hook-test-'))
ADD_NVIDIA = '''#!/bin/sh
case "$1" in prereqs) echo ""; exit 0 ;; esac
. /usr/share/initramfs-tools/hook-functions
manual_add_modules nvidia nvidia-modeset nvidia-drm
'''
failures = []


def check(cond, what, detail=''):
    if not cond:
        failures.append(what)
        print(f'FAIL {what}\n{detail}')


def module_file(name):
    """The running kernel's DKMS file of module name, compressed or not."""
    found = sorted(DKMS.glob(f'{name}.ko*'))
    if not found:
        sys.exit(f'{DKMS} does not hold {name}.ko or {name}.ko.zst; the test needs NVIDIA\'s DKMS modules for {KERNEL}')
    return found[0]


def driver_version():
    return subprocess.run(['modinfo', '-F', 'version', str(module_file('nvidia'))],
                          capture_output=True, text=True, check=True).stdout.strip()


def build(name, hooks):
    """Build an image for the running kernel with the local hooks in hooks,
    which maps hook names to their text. Return the image's file list, the
    build's working directory and mkinitramfs's output."""
    case = BASE / name
    conf = case / 'conf'
    shutil.copytree('/etc/initramfs-tools', conf, symlinks=True)
    for hook, text in hooks.items():
        (conf / 'hooks' / hook).write_text(text)
        (conf / 'hooks' / hook).chmod(0o755)
    tmp = case / 'tmp'
    tmp.mkdir()
    image = case / 'initrd.img'
    p = subprocess.run(['mkinitramfs', '-k', '-d', str(conf), '-o', str(image), KERNEL],
                       env=dict(os.environ, TMPDIR=str(tmp)),
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=900)
    if p.returncode != 0:
        check(False, f'{name}: mkinitramfs exits with status 0, got {p.returncode}', p.stdout)
        return None, None, p.stdout
    files = subprocess.run(['lsinitramfs', str(image)], capture_output=True, text=True, check=True).stdout.split('\n')
    work = [d for d in tmp.iterdir() if d.name.startswith('mkinitramfs_') and d.is_dir()]
    return {f for f in files if f}, (work[0] if len(work) == 1 else None), p.stdout


def nvidia_entries(files, version):
    return sorted(f for f in files if '/updates/dkms/nvidia' in f or f.startswith(f'usr/lib/firmware/nvidia/{version}'))


def run_hook(tree, *args):
    return subprocess.run(['/bin/sh', str(HOOK), *args], env=dict(os.environ, DESTDIR=str(tree), version=KERNEL),
                          capture_output=True, text=True, timeout=60)


version = driver_version()

# Direct run: NVIDIA's files next to other files.
tree = BASE / 'direct-mixed'
mods = tree / 'usr/lib/modules' / KERNEL / 'updates/dkms'
mods.mkdir(parents=True)
drm = module_file('nvidia-drm')
if drm.suffix == '.zst':
    subprocess.run(['zstd', '-q', '-d', str(drm), '-o', str(mods / 'nvidia-drm.ko')], check=True)
else:
    shutil.copy(drm, mods / 'nvidia-drm.ko')
modeset = module_file('nvidia-modeset')
if modeset.suffix == '.zst':
    shutil.copy(modeset, mods / 'nvidia-modeset.ko.zst')
else:
    subprocess.run(['zstd', '-q', str(modeset), '-o', str(mods / 'nvidia-modeset.ko.zst')], check=True)
(mods / 'other.ko').write_text('another driver\n')
fw = tree / 'usr/lib/firmware/nvidia' / version
fw.mkdir(parents=True)
(fw / 'gsp_ga10x.bin').write_text('firmware\n')
(tree / 'usr/lib/firmware/i915').mkdir(parents=True)
(tree / 'usr/lib/firmware/i915/dmc.bin').write_text('firmware\n')
p = run_hook(tree)
left = sorted(str(f.relative_to(tree)) for f in tree.rglob('*'))
check(p.returncode == 0, f'direct-mixed: the hook exits with status 0, got {p.returncode}', p.stdout + p.stderr)
check(left == sorted(['usr', 'usr/lib', 'usr/lib/firmware', 'usr/lib/firmware/i915', 'usr/lib/firmware/i915/dmc.bin', 'usr/lib/modules',
                      f'usr/lib/modules/{KERNEL}', f'usr/lib/modules/{KERNEL}/updates',
                      f'usr/lib/modules/{KERNEL}/updates/dkms', f'usr/lib/modules/{KERNEL}/updates/dkms/other.ko']),
      'direct-mixed: the hook removes the NVIDIA modules and firmware and keeps the other files', '\n'.join(left))

# Direct run: only NVIDIA's files.
tree = BASE / 'direct-only-nvidia'
mods = tree / 'usr/lib/modules' / KERNEL / 'updates/dkms'
mods.mkdir(parents=True)
shutil.copy(modeset, mods / modeset.name)
fw = tree / 'usr/lib/firmware/nvidia' / version
fw.mkdir(parents=True)
(fw / 'gsp_ga10x.bin').write_text('firmware\n')
p = run_hook(tree)
left = sorted(str(f.relative_to(tree)) for f in tree.rglob('*'))
check(p.returncode == 0 and left == ['usr', 'usr/lib', 'usr/lib/modules', f'usr/lib/modules/{KERNEL}'],
      'direct-only-nvidia: the hook removes the updates and firmware directories that it left empty',
      f'status {p.returncode}\n' + '\n'.join(left))

p = run_hook(BASE, 'prereqs')
check(p.returncode == 0 and p.stdout == '\n', f'prereqs: the hook prints an empty line, got {p.stdout!r}')

# Real builds.
plain, _, out = build('build-without-hook', {'add-nvidia': ADD_NVIDIA})
if plain is not None:
    added = nvidia_entries(plain, version)
    check(any('/nvidia.ko' in f for f in added) and any('/nvidia-modeset.ko' in f for f in added)
          and any('/nvidia-drm.ko' in f for f in added) and f'usr/lib/firmware/nvidia/{version}' in added,
          'build-without-hook: add-nvidia puts the three modules and the firmware directory in the image',
          '\n'.join(added) + '\n' + out)
hooked, work, out = build('build-with-hook', {'add-nvidia': ADD_NVIDIA, 'zz-no-nvidia': HOOK.read_text()})
if hooked is not None:
    check(nvidia_entries(hooked, version) == [], 'build-with-hook: the image holds neither the modules nor the firmware',
          '\n'.join(nvidia_entries(hooked, version)))
    dep = work / 'usr/lib/modules' / KERNEL / 'modules.dep' if work else None
    check(dep is not None and dep.exists() and 'updates/dkms' not in dep.read_text(),
          'build-with-hook: modules.dep does not list a module of updates/dkms', out)
if plain is not None and hooked is not None:
    # The image with the hook has to be the image without it, less the
    # updates directory and the driver's firmware directory. The modules of
    # the kernel that the NVIDIA modules pulled in stay in both.
    fw = f'usr/lib/firmware/nvidia/{version}'
    expected = {f for f in plain if f.startswith((f'usr/lib/modules/{KERNEL}/updates/', f'{fw}/'))
                or f in (f'usr/lib/modules/{KERNEL}/updates', fw)}
    if all(f.startswith(fw) for f in plain if f.startswith('usr/lib/firmware/nvidia/')):
        expected |= {'usr/lib/firmware/nvidia'} & plain
    extra = sorted(hooked - plain)
    check(extra == [], 'build-with-hook: the image holds only files that the image without the hook holds',
          '\n'.join(extra))
    dropped = plain - hooked
    check(dropped == expected, 'build-with-hook: the image lacks exactly the updates directory and the driver\'s firmware',
          'missing but expected to stay:\n' + '\n'.join(sorted(dropped - expected))
          + '\nexpected to be removed but kept:\n' + '\n'.join(sorted(expected - dropped)))

if failures:
    print(f'{len(failures)} failures; the cases are in {BASE}')
    sys.exit(1)
shutil.rmtree(BASE)
print('all cases passed')
