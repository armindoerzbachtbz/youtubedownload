#!/usr/bin/env python
import argparse
import logging
import pathlib
import subprocess
from tempfile import TemporaryDirectory

from pytubefix import YouTube

logging.basicConfig(level=logging.INFO)


def download_video(url, tmpdir, resolution=None, audiores=None):
    # Create YouTube object
    yt = YouTube(url, use_oauth=False)
    # Download the video
    videostreams = yt.streams.filter(mime_type='video/mp4')
    if resolution:
        videostreams = videostreams.filter(res=resolution)
    if videostreams:
        videostreams.order_by('resolution').desc().first().download(output_path=tmpdir, filename="video.mp4")
    else:
        raise Exception("No Video for resolution found")
    audiostreams = yt.streams.filter(mime_type='audio/mp4')
    if audiores:
        audiostreams = audiostreams.filter(abr=audiores)
    if audiostreams:
        audiostreams.order_by('abr').desc().first().download(output_path=tmpdir, filename="audio.mp4")
    else:
        raise Exception("No Audio for resolution found")
    logging.info("Download completed!")


if __name__ == "__main__":
    # video_url = input("Enter YouTube video URL: ")
    # save_directory = input("Enter save directory (leave blank for current directory): ") or "."
    parser = argparse.ArgumentParser(description="Download YouTube videos.")
    parser.add_argument("url", help="YouTube video URL")
    parser.add_argument("-o", "--output", required=True, help="Save directory (default: current directory)")
    parser.add_argument("-r", "--resolution", help="Resolution of video like 720p")
    parser.add_argument("-a", "--audioquality", help="Audioquality like 50kbps")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        tmppath=pathlib.Path(tmp).absolute()
        download_video(args.url, tmp, args.resolution, args.audioquality)
        subprocess.run(f"ffmpeg -y -i {tmppath.joinpath("video.mp4")} -i {tmppath.joinpath("audio.mp4")} -c:v copy -c:a copy {args.output}",
                       shell=True,
                       check=True)
