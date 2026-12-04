"""Safe subprocess helper: argument lists only, never a shell."""
import shutil
import subprocess


class CommandError(RuntimeError):
    pass


def have(cmd):
    return shutil.which(cmd) is not None


def run(args, input=None, timeout=15):
    if not isinstance(args, (list, tuple)) or not args:
        raise TypeError("args must be a non-empty list")
    try:
        p = subprocess.run([str(a) for a in args], input=input, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError as e:
        raise CommandError(f"{args[0]} is not installed") from e
    except subprocess.TimeoutExpired as e:
        raise CommandError(f"{args[0]} timed out") from e
    if p.returncode != 0:
        raise CommandError((p.stderr or p.stdout).strip() or f"{args[0]} exited with {p.returncode}")
    return p.stdout
