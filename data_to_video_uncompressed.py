import os
import sys
import tarfile
import tempfile
import struct
import subprocess

WIDTH = 512
HEIGHT = 512
FRAME_SIZE = WIDTH * HEIGHT
CHUNK_SIZE = 4 * 1024 * 1024
TEMP_DIR = r"D:\Temp"


def prepare_input(path):
    """Return (payload_path, payload_size, temporary_path).

    Regular files are read directly. Directories are archived to a temporary
    TAR file on disk so its exact length is known for the 8-byte header.
    No LZMA compression is performed.
    """
    if os.path.isfile(path):
        return path, os.path.getsize(path), None

    if os.path.isdir(path):
        os.makedirs(TEMP_DIR, exist_ok=True)
        fd, tar_path = tempfile.mkstemp(suffix=".tar", dir=TEMP_DIR)
        os.close(fd)
        try:
            with tarfile.open(tar_path, "w") as tar:
                tar.add(path, arcname=os.path.basename(os.path.normpath(path)))
            return tar_path, os.path.getsize(tar_path), tar_path
        except Exception:
            try:
                os.unlink(tar_path)
            except OSError:
                pass
            raise

    raise ValueError(f"Input is neither a regular file nor a directory: {path}")


def iter_file_chunks(path):
    """Yield a file's contents in bounded chunks."""
    with open(path, "rb") as f:
        while True:
            chunk = f.read(CHUNK_SIZE)
            if not chunk:
                break
            yield chunk


def encode_video(payload_path, payload_size, output_path):
    """Stream raw payload bytes into lossless grayscale H.265 video.

    Video byte layout remains: 8-byte little-endian payload length, followed
    by the uncompressed payload, then zero padding to a complete frame.
    """
    cmd = [
        "ffmpeg",
        "-y",
        "-f", "rawvideo",
        "-pix_fmt", "gray",
        "-s", f"{WIDTH}x{HEIGHT}",
        "-r", "30",
        "-i", "-",
        "-c:v", "libx265",
        "-preset", "ultrafast",
        "-x265-params", "lossless=1",
        "-pix_fmt", "gray",
        output_path,
    ]

    print(f"Streaming {payload_size:,} bytes to FFmpeg (no LZMA compression).")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    buffer = bytearray(struct.pack("<Q", payload_size))

    try:
        for chunk in iter_file_chunks(payload_path):
            buffer.extend(chunk)
            # Write complete frames only; keep at most one partial frame.
            complete_len = (len(buffer) // FRAME_SIZE) * FRAME_SIZE
            if complete_len:
                proc.stdin.write(buffer[:complete_len])
                del buffer[:complete_len]

        if buffer:
            buffer.extend(b"\x00" * (FRAME_SIZE - len(buffer)))
            proc.stdin.write(buffer)
    except (BrokenPipeError, OSError) as exc:
        if proc.stdin and not proc.stdin.closed:
            proc.stdin.close()
        return_code = proc.wait()
        raise RuntimeError(
            f"FFmpeg stopped accepting input (exit code {return_code}). "
            "Check FFmpeg's error output and the output path."
        ) from exc
    finally:
        if proc.stdin and not proc.stdin.closed:
            proc.stdin.close()

    return_code = proc.wait()
    if return_code != 0:
        raise RuntimeError(f"FFmpeg failed with exit code {return_code}")


def main():
    if len(sys.argv) != 3:
        print("Usage: python data_to_video_v2.py <input-file-or-directory> <output.mp4>")
        sys.exit(1)

    input_path, output_path = sys.argv[1], sys.argv[2]
    if not os.path.exists(input_path):
        print(f"Error: input path does not exist: {input_path}", file=sys.stderr)
        sys.exit(1)

    temporary_path = None
    try:
        payload_path, payload_size, temporary_path = prepare_input(input_path)
        print(f"Payload size: {payload_size / (1024**3):.2f} GiB")
        encode_video(payload_path, payload_size, output_path)
        print("Done.")
    finally:
        if temporary_path and os.path.exists(temporary_path):
            try:
                os.unlink(temporary_path)
            except OSError as exc:
                print(f"Warning: could not remove temporary file {temporary_path}: {exc}", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
