"""Compact ASCII frames with CRC32."""
import json, zlib

def encode(d):
    body = json.dumps(d, separators=(",", ":"))
    return f"{body}*{zlib.crc32(body.encode()):08X}\n".encode()

def decode(line):
    try:
        body, crc = line.decode().strip().rsplit("*", 1)
        if int(crc, 16) != zlib.crc32(body.encode()):
            return None
        return json.loads(body)
    except (ValueError, UnicodeDecodeError):
        return None
