"""Project the explicit mapping rows of the published Unicode 17.0 file."""
import hashlib
import sys
from pathlib import Path

SOURCE = "2e1efc1dcb59c575eedf5ccae60f95229f706ee6d031835247d843c11d96470c"


def projection(raw):
    if hashlib.sha256(raw).hexdigest() != SOURCE:
        raise ValueError("unexpected Unicode source digest")
    lines = raw.decode("utf-8").splitlines()
    assert len(lines) == 40575
    rows = []
    for line in lines:
        code, _, _, _, _, mapping, *_ = line.split(";")
        if mapping:
            rows.append(code + "\t" + mapping + "\n")
    assert len(rows) == 5914
    return "".join(rows).encode("ascii")


if __name__ == "__main__":
    sys.stdout.buffer.write(projection(Path(sys.argv[1]).read_bytes()))
