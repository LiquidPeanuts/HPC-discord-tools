import os
import sys
import tarfile
import tempfile
import lzma
import struct
import subprocess
import numpy as np

WIDTH = 512
HEIGHT = 512

def compress_input(path):
    if os.path.isdir(path):
        with tempfile.NamedTemporaryFile(delete=False, suffix=".tar") as tmp:
            with tarfile.open(tmp.name, "w") as tar:
                tar.add(path, arcname=os.path.basename(path))
            with open(tmp.name, "rb") as f:
                raw = f.read()
        os.unlink(tmp.name)
    else:
        with open(path, "rb") as f:
            raw = f.read()

    compressed = lzma.compress(raw, preset=9 | lzma.PRESET_EXTREME)
    return compressed


def encode_video(data, output_path):
    total_len = len(data)
    header = struct.pack("<Q", total_len)
    data = header + data

    frame_size = WIDTH * HEIGHT
    padding = (-len(data)) % frame_size
    data += b'\x00' * padding

    num_frames = len(data) // frame_size

    cmd = [
        "ffmpeg",
        "-y",
        "-f", "rawvideo",
        "-pix_fmt", "gray",
        "-s", f"{WIDTH}x{HEIGHT}",
        "-r", "30",
        "-i", "-",
        "-c:v", "libx265",
        "-x265-params", "lossless=1",
        "-pix_fmt", "gray",
        output_path
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    for i in range(num_frames):
        chunk = data[i*frame_size:(i+1)*frame_size]
        proc.stdin.write(chunk)

    proc.stdin.close()
    proc.wait()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python data_to_video_v2.py <input> <output.mp4>")
        sys.exit(1)

    compressed = compress_input(sys.argv[1])
    encode_video(compressed, sys.argv[2])

    print("Done.")