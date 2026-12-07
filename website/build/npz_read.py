"""Read the int64 and uint8 arrays of a numpy .npz file without numpy, so the site build needs only Python."""
import ast
import struct
import zipfile


def read_npz(path):
    out = {}
    with zipfile.ZipFile(path) as zf:
        for name in zf.namelist():
            raw = zf.read(name)
            assert raw[:6] == b"\x93NUMPY", f"{name}: not an npy member"
            major = raw[6]
            hlen, start = (struct.unpack("<H", raw[8:10])[0], 10) if major == 1 else (struct.unpack("<I", raw[8:12])[0], 12)
            header = ast.literal_eval(raw[start:start + hlen].decode("latin1"))
            body = raw[start + hlen:]
            count = 1
            for dim in header["shape"]:
                count *= dim
            fmt = {"<i8": "q", "|u1": "B", "<f8": "d"}[header["descr"]]
            values = list(struct.unpack(f"<{count}{fmt}", body[:count * struct.calcsize(fmt)]))
            out[name[:-4]] = values if header["shape"] else values[0]
    return out
