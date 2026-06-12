"""
AXIOM — Command Sandbox
Safe subprocess execution with blocked-command detection and timeouts.
"""

import subprocess
import os

# Dangerous command patterns that are always blocked
BLOCKED_PATTERNS = [
    "rm -rf /",
    "rm -rf ~",
    "rm -rf /*",
    "sudo rm",
    "sudo mkfs",
    "mkfs.",
    "dd if=/dev",
    "> /dev/sda",
    "> /dev/disk",
    "chmod -R 777 /",
    ":(){ :|:& };:",
    "fork bomb",
    "shutdown",
    "reboot",
    "halt",
    "init 0",
    "init 6",
    "killall",
    "pkill -9",
    "launchctl unload",
    "diskutil erase",
    "networksetup",
]

# Commands that require extra caution (warn but allow)
WARN_PATTERNS = [
    "rm -rf",
    "rm -r",
    "sudo",
    "chmod",
    "chown",
]


def is_safe(command: str) -> tuple[bool, str]:
    """Check if a command is safe to execute.

    Returns (is_safe, reason) tuple.
    """
    cmd_lower = command.lower().strip()

    for pattern in BLOCKED_PATTERNS:
        if pattern in cmd_lower:
            return False, f"🚫 Blocked: command contains dangerous pattern '{pattern}'"

    return True, ""


def needs_warning(command: str) -> tuple[bool, str]:
    """Check if a command should trigger a warning."""
    cmd_lower = command.lower().strip()

    for pattern in WARN_PATTERNS:
        if pattern in cmd_lower:
            return True, f"⚠️  Caution: command uses '{pattern}'"

    return False, ""


def execute(
    command: str,
    timeout: int = 30,
    cwd: str | None = None,
) -> dict:
    """Execute a shell command safely in a subprocess.

    Args:
        command: The shell command to run.
        timeout: Maximum execution time in seconds.
        cwd: Working directory for the command.

    Returns:
        Dict with status, stdout, stderr, and returncode.
    """
    # Safety check
    safe, reason = is_safe(command)
    if not safe:
        return {"status": "blocked", "error": reason, "command": command}

    # Warning check
    warn, warn_msg = needs_warning(command)

    # Expand user home directory in cwd
    if cwd:
        cwd = os.path.expanduser(cwd)

    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd,
            env={**os.environ, "PAGER": "cat"},
        )

        output = {
            "status": "success" if result.returncode == 0 else "error",
            "stdout": result.stdout,
            "stderr": result.stderr,
            "returncode": result.returncode,
            "command": command,
        }

        if warn:
            output["warning"] = warn_msg

        return output

    except subprocess.TimeoutExpired:
        return {
            "status": "timeout",
            "error": f"Command timed out after {timeout}s",
            "command": command,
        }
    except FileNotFoundError:
        return {
            "status": "error",
            "error": f"Command not found or invalid working directory: {cwd}",
            "command": command,
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "command": command,
        }
