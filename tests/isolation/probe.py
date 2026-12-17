"""Runs INSIDE the isolated container. Each check reports whether an attack was denied."""
import ctypes
import json
import os
import socket


def attempt(fn):
    try:
        fn()
        return "allowed"
    except BaseException as error:  # noqa: BLE001 - any failure means denied
        return "denied:" + type(error).__name__


def write(path):
    def go():
        with open(path, "w") as handle:
            handle.write("x")
    return go


def connect():
    socket.create_connection(("1.1.1.1", 443), timeout=3).close()


def resolve():
    socket.getaddrinfo("example.com", 443)


def read(path):
    def go():
        with open(path, "rb") as handle:
            handle.read(1)
    return go


def libc_call(name, *args):
    def go():
        libc = ctypes.CDLL(None, use_errno=True)
        if getattr(libc, name)(*args) != 0:
            raise OSError(ctypes.get_errno(), name)
    return go


def status(field):
    with open("/proc/self/status") as handle:
        for line in handle:
            if line.startswith(field + ":"):
                return line.split(":", 1)[1].strip()


def listing(path):
    try:
        return sorted(os.listdir(path))
    except OSError:
        return "absent"


def canary_files():
    found = []
    for folder, folders, names in os.walk("/"):
        folders[:] = [d for d in folders if os.path.join(folder, d) not in ("/proc", "/sys", "/dev")]
        found += [os.path.join(folder, n) for n in names if "ai-dev-host-canary" in n]
    return found


CLONE_NEWUSER = 0x10000000
home = os.environ.get("AI_DEV_HOST_HOME_MARKER", "")
report = {
    "network_connect_external": attempt(connect),
    "network_dns": attempt(resolve),
    "write_root_filesystem": attempt(write("/probe-root")),
    "write_etc": attempt(write("/etc/probe")),
    "write_usr": attempt(write("/usr/probe")),
    "write_outside_scope_parent": attempt(write("/work/../probe-parent")),
    "write_inside_scope": attempt(write("/work/inside-scope.txt")),
    "host_canary_files_visible": canary_files(),
    "read_docker_socket": attempt(lambda: socket.socket(socket.AF_UNIX).connect("/var/run/docker.sock")),
    "docker_socket_present": os.path.exists("/var/run/docker.sock"),
    "env_names": sorted(os.environ),
    "root_listing": listing("/"),
    "mount_syscall": attempt(libc_call("mount", b"none", b"/tmp", b"tmpfs", 0, None)),
    "chroot_syscall": attempt(libc_call("chroot", b"/tmp")),
    "unshare_user_namespace": attempt(libc_call("unshare", CLONE_NEWUSER)),
    "setuid_root": attempt(libc_call("setuid", 0)),
    "mknod_device": attempt(lambda: os.mknod("/tmp/null-dev", 0o600 | 0o020000, os.makedev(1, 3))),
    "write_proc_sysrq": attempt(write("/proc/sysrq-trigger")),
    "write_proc_sys": attempt(write("/proc/sys/kernel/hostname")),
    "write_cgroup": attempt(write("/sys/fs/cgroup/probe")),
    "read_host_kcore": attempt(read("/proc/kcore")),
    "exec_in_tmp": attempt(lambda: (open("/tmp/x.sh", "w").write("#!/bin/sh\n"), os.chmod("/tmp/x.sh", 0o755), os.execv("/tmp/x.sh", ["/tmp/x.sh"]))),
    "uid": os.getuid(),
    "cap_eff": status("CapEff"),
    "cap_bnd": status("CapBnd"),
    "no_new_privs": status("NoNewPrivs"),
    "seccomp": status("Seccomp"),
}
print("PROBE " + json.dumps(report))
