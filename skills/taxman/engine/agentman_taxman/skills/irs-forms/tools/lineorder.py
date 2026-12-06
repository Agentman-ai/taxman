import re
def key(ln):
    m = re.match(r"(\d+)([a-z]*)$", ln or "")
    return (int(m.group(1)), m.group(2)) if m else (9999, "")
