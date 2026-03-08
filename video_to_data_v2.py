import sys
import tempfile
import subprocess
import numpy as np
import struct
import lzma
import tarfile
import os

WIDTH = 512
HEIGHT = 512

def extract_bytes(video_path):
    cmd = [
        "ffmpeg",
        "-i", video_path,
        "-f", "rawvideo",
        "-pix_fmt", "gray",
        "-"
    ]

    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    raw = proc.stdout.read()
    proc.wait()

    total_len = struct.unpack("<Q", raw[:8])[0]
    payload = raw[8:8+total_len]
    return payload


def decompress_and_restore(data, output_path):
    raw = lzma.decompress(data)

    try:
        tmp = tempfile.NamedTemporaryFile(delete=False)
        tmp.write(raw)
        tmp.close()

        with tarfile.open(tmp.name, "r") as tar:
            tar.extractall(output_path)

        os.unlink(tmp.name)
        print("Restored folder.")
    except:
        with open(output_path, "wb") as f:
            f.write(raw)
        print("Restored file.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python video_to_data_v2.py <input.mp4> <output>")
        sys.exit(1)

    data = extract_bytes(sys.argv[1])
    decompress_and_restore(data, sys.argv[2])

    print("Done.")