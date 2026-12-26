# -*- coding: utf-8 -*-
"""Create a full-length silent preview MP4 from a rendered master (removes audio track)."""
import argparse, os, subprocess
import imageio_ffmpeg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", help="Path to rendered master MP4")
    ap.add_argument("output", help="Output silent preview MP4 path")
    ap.add_argument("--crf", type=int, default=23)
    ap.add_argument("--width", type=int, default=1280, help="Preview width (height keeps 40:17 aspect)")
    args = ap.parse_args()

    ff = imageio_ffmpeg.get_ffmpeg_exe()
    w = args.width
    h = int(round(w * 544 / 1280))
    h += h % 2
    cmd = [
        ff, "-y", "-hide_banner", "-loglevel", "warning",
        "-i", args.input, "-map", "0:v:0", "-an",
        "-vf", f"scale={w}:{h}:flags=lanczos,format=yuv420p", "-r", "24",
        "-c:v", "libx264", "-preset", "medium", "-crf", str(args.crf),
        "-maxrate", "2400k", "-bufsize", "4800k",
        "-movflags", "+faststart", args.output,
    ]
    subprocess.run(cmd, check=True)
    size_mb = os.path.getsize(args.output) / 1e6
    print(f"Silent preview written: {args.output} ({size_mb:.1f} MB, {w}x{h})")


if __name__ == "__main__":
    main()
