#!/usr/bin/env python
import argparse
import logging
import pathlib
import subprocess
import urllib.error
import webbrowser
from tempfile import TemporaryDirectory

from pytubefix import YouTube

logging.basicConfig(level=logging.INFO)


class ResNotFoundException(Exception):
    pass

def browser_oauth_verifier(verification_url: str, user_code: str) -> None:
    """Open the Google OAuth verification URL in the web browser and wait for confirmation."""
    print(f"Please log in to Google in your browser and enter code: {user_code}")
    print(f"Verification URL: {verification_url}")
    if not webbrowser.open(verification_url):
        logging.warning("Could not open web browser automatically. Please open the URL above manually.")
    input("Press Enter after completing the Google login in your browser...")


def _create_youtube(url: str, use_oauth: bool = True, allow_oauth_cache: bool = True) -> YouTube:
    """Create a YouTube instance with optional browser-based Google OAuth."""
    return YouTube(
        url,
        use_oauth=use_oauth,
        allow_oauth_cache=allow_oauth_cache,
        oauth_verifier=browser_oauth_verifier if use_oauth else None,
    )


def _get_streams(url: str, use_oauth: bool = True, allow_oauth_cache: bool = True):
    """Fetch YouTube streams, falling back to non-OAuth if pytubefix OAuth hits HTTP 400."""
    yt = _create_youtube(url, use_oauth=use_oauth, allow_oauth_cache=allow_oauth_cache)
    try:
        return yt.streams
    except urllib.error.HTTPError as err:
        if use_oauth and err.code == 400:
            logging.warning(
                "YouTube rejected the OAuth TV/fallback client request (HTTP 400); retrying without OAuth."
            )
            return _create_youtube(url, use_oauth=False, allow_oauth_cache=allow_oauth_cache).streams
        raise


def download_video(url, tmpdir, resolution=None, audiores=None, use_oauth=True, allow_oauth_cache=True):
    # Fetch YouTube streams
    streams = _get_streams(url, use_oauth=use_oauth, allow_oauth_cache=allow_oauth_cache)
    # Download the video
    videostreams = streams.filter(mime_type='video/mp4')
    if resolution:
        videostreams = videostreams.filter(res=resolution)
    if videostreams:
        videostreams.order_by('resolution').desc().first().download(output_path=tmpdir, filename="video.mp4")
    else:
        raise ResNotFoundException("No Video for resolution found")
    audiostreams = streams.filter(mime_type='audio/mp4')
    if audiores:
        audiostreams = audiostreams.filter(abr=audiores)
    if audiostreams:
        audiostreams.order_by('abr').desc().first().download(output_path=tmpdir, filename="audio.mp4")
    else:
        raise ResNotFoundException("No Audio for resolution found")
    logging.info("Download completed!")

def list_available_resolution(url, use_oauth=True, allow_oauth_cache=True):
    streams = _get_streams(url, use_oauth=use_oauth, allow_oauth_cache=allow_oauth_cache)
    videostreams = streams.filter(mime_type='video/mp4')
    audiostreams = streams.filter(mime_type='audio/mp4')
    print("Videostreams")
    for s in videostreams:
       print(s)
    print("Audiostreams")
    for s in audiostreams:
       print(s)


# Here Starts Main
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download YouTube videos.")
    parser.add_argument("url", help="YouTube video URL")
    parser.add_argument("-o", "--output", help="outputfile", default="output.mp4")
    parser.add_argument("-r", "--resolution", help="Resolution of video like 720p")
    parser.add_argument("-a", "--audioquality", help="Audioquality like 50kbps")
    parser.add_argument("-l", "--list", action="store_true", help="Lists available formats")
    parser.add_argument("-c", "--convert", action="store_true", help="convert video format to quicktime compatible -pix_fmt yuv420p")
    parser.add_argument("--no-oauth", action="store_true", help="disable Google OAuth login")
    parser.add_argument("--no-cache", action="store_true", help="do not use cached OAuth tokens (force new browser login)")
    args = parser.parse_args()
    use_oauth = not args.no_oauth
    allow_oauth_cache = not args.no_cache
    if(args.list):
        list_available_resolution(args.url, use_oauth=use_oauth, allow_oauth_cache=allow_oauth_cache)
    else:
        with TemporaryDirectory() as tmp:
            tmppath=pathlib.Path(tmp).absolute()
            download_video(args.url, tmp, args.resolution, args.audioquality, use_oauth=use_oauth, allow_oauth_cache=allow_oauth_cache)
            print(tmp)
            if(not args.convert):
                subprocess.run(f"ffmpeg -y -i {tmppath.joinpath("video.mp4")} -i {tmppath.joinpath("audio.mp4")} -c:v copy -c:a copy {args.output}",
                           shell=True,
                           check=True)
            else:
                subprocess.run(f"ffmpeg -y -i {tmppath.joinpath("video.mp4")} -i {tmppath.joinpath("audio.mp4")}  -pix_fmt yuv420p -c:a copy {args.output}",
                           shell=True,
                           check=True)
