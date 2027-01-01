"""Register the Actions mask or scrub the combined mirror output literally."""
import os
import sys

parts = [line.strip() for line in os.environ.get("MIRROR_TOKEN", "").splitlines() if line.strip()]
if not parts:
    sys.exit("Expected a non-blank mirror token")

if sys.argv[1:] == ["--register"]:
    # Actions decodes percent escapes in workflow commands.
    for part in parts:
        print("::add-mask::" + part.replace("%", "%25"))
else:
    # Replace longer parts first when one line is a prefix of another.
    secrets = sorted({os.fsencode(part) for part in parts}, key=len, reverse=True)
    for line in sys.stdin.buffer:
        for secret in secrets:
            line = line.replace(secret, b"***")
        sys.stdout.buffer.write(line)
