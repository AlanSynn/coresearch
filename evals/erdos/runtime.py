"""Verifier-only Linux runtime checks, also copied into Epoch's Comparator image."""

import ctypes
import errno
import os
import platform
import socket
import subprocess
import sys
import tempfile
from pathlib import Path


def landlock_abi():
    if sys.platform != 'linux' or platform.machine() not in ('x86_64', 'aarch64'):
        raise OSError(errno.ENOTSUP, 'Landlock probe supports native x86_64/aarch64 Linux')
    libc = ctypes.CDLL(None, use_errno=True)
    libc.syscall.restype = ctypes.c_long
    abi = libc.syscall(444, ctypes.c_void_p(), ctypes.c_size_t(0), ctypes.c_uint(1))
    if abi < 1:
        error = ctypes.get_errno()
        raise OSError(error, f'Landlock ABI query: {os.strerror(error)}')
    return abi


def restrict_unix_sockets():
    """Apply Comparator's AF_UNIX restriction to this process and all children."""
    class Comparison(ctypes.Structure):
        _fields_ = [('arg', ctypes.c_uint), ('op', ctypes.c_uint),
                    ('datum_a', ctypes.c_uint64), ('datum_b', ctypes.c_uint64)]

    lib = ctypes.CDLL('libseccomp.so.2')
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_rule_add_array.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int,
                                          ctypes.c_uint, ctypes.POINTER(Comparison)]
    lib.seccomp_load.argtypes = [ctypes.c_void_p]
    lib.seccomp_release.argtypes = [ctypes.c_void_p]
    ctx = lib.seccomp_init(0x7fff0000)  # SCMP_ACT_ALLOW for all other operations
    if not ctx:
        raise RuntimeError('cannot initialize the AF_UNIX seccomp filter')
    try:
        domain = Comparison(0, 4, socket.AF_UNIX, 0)  # SCMP_CMP_EQ on argument zero
        for name in (b'socket', b'socketpair'):
            number = lib.seccomp_syscall_resolve_name(name)
            if number < 0 or lib.seccomp_rule_add_array(
                    ctx, 0x00050000 | errno.EACCES, number, 1, ctypes.byref(domain)):
                raise RuntimeError('cannot install AF_UNIX socket restriction')
        if lib.seccomp_load(ctx):
            raise RuntimeError('cannot activate the AF_UNIX seccomp filter')
    finally:
        lib.seccomp_release(ctx)
    try:
        with socket.socket(socket.AF_UNIX):
            pass
    except PermissionError:
        return
    raise RuntimeError('AF_UNIX restriction is ineffective')


def probe():
    landlock_abi()
    # A fresh, writable file must become read-only in the same real Landrun binary
    # Comparator uses. A successful process launch alone does not establish this.
    with tempfile.NamedTemporaryFile() as canary:
        script = ('import sys\n'
                  'try:\n    open(sys.argv[1], "ab").close()\n'
                  'except PermissionError:\n    sys.exit(0)\n'
                  'sys.exit(1)\n')
        subprocess.run(['landrun', '--best-effort', '--rox', '/', '--', '/usr/bin/python3',
                        '-c', script, canary.name], check=True, timeout=30)


def run_comparator(command, state_file):
    # POSIX Popen reports exec errors to its parent before returning. The status
    # directory is outside Landrun's write grants for the submitted Lean code.
    pending = state_file.with_suffix('.new')
    with subprocess.Popen(command) as child:
        try:
            pending.write_text('started\n', encoding='ascii')
            pending.replace(state_file)
            code = child.wait()
            pending.write_text(f'exit {code}\n', encoding='ascii')
            pending.replace(state_file)
            return code if code >= 0 else 128 - code
        finally:
            if child.poll() is None:
                child.kill()


if __name__ == '__main__':
    if os.geteuid() == 0:
        raise SystemExit('Comparator must run as an unprivileged user')
    restrict_unix_sockets()
    probe()
    sys.exit(run_comparator(['/opt/apn/comparator/bin/comparator', 'run/config.json'],
                            Path('/opt/core-eval/state/progress')))
