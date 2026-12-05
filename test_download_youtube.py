import urllib.error
from unittest.mock import patch, MagicMock, PropertyMock

import download_youtube


class DummyStream:
    def __init__(self, res=None, abr=None):
        self.resolution = res
        self.abr = abr

    def download(self, output_path, filename):
        # Simuliere Download
        return f"{output_path}/{filename}"


def filter_side_effect(**kwargs):
    # Video streams: Liste mit DummyStream mit res='720p'
    video_stream = DummyStream(res='720p')
    # Audio streams: Liste mit DummyStream mit abr='128kbps'
    audio_stream = DummyStream(abr='128kbps')
    if kwargs.get('mime_type') == 'video/mp4':
        # Mock mit first() gibt video_stream zurück
        m = MagicMock()
        m.filter.return_value = m
        m.order_by.return_value = m
        m.desc.return_value = m
        m.first.return_value = video_stream
        return m
    elif kwargs.get('mime_type') == 'audio/mp4':
        m = MagicMock()
        m.filter.return_value = m
        m.order_by.return_value = m
        m.desc.return_value = m
        m.first.return_value = audio_stream
        return m
    else:
        return MagicMock()


def test_download_video_success():
    with patch('download_youtube.YouTube') as MockYT:
        mock_yt = MockYT.return_value
        # streams ist ein Mock mit filter() Kette
        mock_yt.streams = MagicMock()
        # Filter für video/mp4 gibt ein Mock zurück, das first() den richtigen Stream liefert
        mock_yt.streams.filter.side_effect = filter_side_effect
        # Test-Aufruf
        download_youtube.download_video("http://fakeurl", "/tmp", resolution='720p', audiores='128kbps')
        MockYT.assert_called_once_with(
            "http://fakeurl",
            use_oauth=True,
            allow_oauth_cache=True,
            oauth_verifier=download_youtube.browser_oauth_verifier,
        )


def test_download_video_without_oauth():
    with patch('download_youtube.YouTube') as MockYT:
        mock_yt = MockYT.return_value
        mock_yt.streams = MagicMock()
        mock_yt.streams.filter.side_effect = filter_side_effect
        download_youtube.download_video(
            "http://fakeurl",
            "/tmp",
            resolution='720p',
            audiores='128kbps',
            use_oauth=False,
            allow_oauth_cache=False,
        )
        MockYT.assert_called_once_with(
            "http://fakeurl",
            use_oauth=False,
            allow_oauth_cache=False,
            oauth_verifier=None,
        )


def test_browser_oauth_verifier():
    with patch('download_youtube.webbrowser.open', return_value=True) as mock_open, \
         patch('builtins.input', return_value='') as mock_input:
        download_youtube.browser_oauth_verifier("https://www.google.com/device", "ABCD-EFGH")
        mock_open.assert_called_once_with("https://www.google.com/device")
        mock_input.assert_called_once()


def test_download_video_oauth_http400_fallback():
    http_400 = urllib.error.HTTPError("https://example.com", 400, "Bad Request", {}, None)
    mock_yt_oauth = MagicMock()
    type(mock_yt_oauth).streams = PropertyMock(side_effect=http_400)

    mock_yt_fallback = MagicMock()
    mock_yt_fallback.streams = MagicMock()
    mock_yt_fallback.streams.filter.side_effect = filter_side_effect

    with patch('download_youtube.YouTube', side_effect=[mock_yt_oauth, mock_yt_fallback]) as MockYT:
        download_youtube.download_video("http://fakeurl", "/tmp", resolution='720p', audiores='128kbps')
        assert MockYT.call_count == 2
        MockYT.assert_any_call(
            "http://fakeurl",
            use_oauth=True,
            allow_oauth_cache=True,
            oauth_verifier=download_youtube.browser_oauth_verifier,
        )
        MockYT.assert_any_call(
            "http://fakeurl",
            use_oauth=False,
            allow_oauth_cache=True,
            oauth_verifier=None,
        )
