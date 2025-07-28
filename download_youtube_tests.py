import pytest
import builtins
from unittest.mock import patch, MagicMock
import download_youtube as dyt
import pathlib

# Mock YouTube stream object
class MockStream:
    def __init__(self, res=None, abr=None):
        self.resolution = res
        self.abr = abr

    def filter(self, **kwargs):
        # Return self for chaining
        return self

    def order_by(self, attr):
        # Return self for chaining
        return self

    def desc(self):
        # Return self for chaining
        return self

    def first(self):
        return self

    def download(self, output_path, filename):
        # Simulate download by creating an empty file
        path = pathlib.Path(output_path) / filename
        path.write_text("mock data")
        return path

    def __str__(self):
        return f"MockStream(res={self.resolution}, abr={self.abr})"

@pytest.fixture
def mock_youtube(monkeypatch):
    mock_yt = MagicMock()
    mock_yt.streams.filter.side_effect = lambda **kwargs: [MockStream(res="720p"), MockStream(res="1080p")] if kwargs.get('mime_type') == 'video/mp4' else [MockStream(abr="128kbps"), MockStream(abr="50kbps")] 
    monkeypatch.setattr(dyt, "YouTube", lambda url, use_oauth=False: mock_yt)
    return mock_yt

def test_download_video_success(tmp_path, mock_youtube):
    # Should download video and audio without errors
    dyt.download_video("http://fakeurl", tmp_path, resolution="720p", audiores="128kbps")
    video_file = tmp_path / "video.mp4"
    audio_file = tmp_path / "audio.mp4"
    assert video_file.exists()
    assert audio_file.exists()

def test_download_video_no_video_stream(tmp_path, mock_youtube):
    # Patch streams.filter to return empty list for video
    mock_youtube.streams.filter.side_effect = lambda **kwargs: [] if kwargs.get('mime_type') == 'video/mp4' else [MockStream(abr="128kbps")]
    with pytest.raises(dyt.ResNotFoundException):
        dyt.download_video("http://fakeurl", tmp_path, resolution="720p")

def test_download_video_no_audio_stream(tmp_path, mock_youtube):
    # Patch streams.filter to return empty list for audio
    mock_youtube.streams.filter.side_effect = lambda **kwargs: [MockStream(res="720p")] if kwargs.get('mime_type') == 'video/mp4' else []
    with pytest.raises(dyt.ResNotFoundException):
        dyt.download_video("http://fakeurl", tmp_path, resolution="720p", audiores="128kbps")

def test_list_available_resolution(capsys, mock_youtube):
    dyt.list_available_resolution("http://fakeurl")
    captured = capsys.readouterr()
    assert "Videostreams" in captured.out
    assert "Audiostreams" in captured.out
    assert "MockStream" in captured.out

@patch("download_youtube.download_video")
@patch("download_youtube.subprocess.run")
def test_main_download_no_convert(mock_run, mock_download, tmp_path, monkeypatch):
    monkeypatch.setattr("tempfile.TemporaryDirectory", lambda: tmp_path)
    testargs = ["prog", "http://fakeurl", "-o", "out.mp4"]
    with patch("sys.argv", testargs):
        dyt.__main__ = False  # To avoid double running main if already run
        # Run main block
        import importlib
        import sys
        importlib.reload(dyt)
    mock_download.assert_called_once()
    mock_run.assert_called_once()
    assert "out.mp4" in mock_run.call_args[0][0]

@patch("download_youtube.download_video")
@patch("download_youtube.subprocess.run")
def test_main_download_with_convert(mock_run, mock_download, tmp_path, monkeypatch):
    monkeypatch.setattr("tempfile.TemporaryDirectory", lambda: tmp_path)
    testargs = ["prog", "http://fakeurl", "-o", "out.mp4", "-c"]
    with patch("sys.argv", testargs):
        import importlib
        importlib.reload(dyt)
    mock_download.assert_called_once()
    mock_run.assert_called_once()
    assert "-pix_fmt yuv420p" in mock_run.call_args[0][0]

def test_main_list(monkeypatch):
    called = {}
    def fake_list(url):
        called['url'] = url
    monkeypatch.setattr(dyt, "list_available_resolution", fake_list)
    testargs = ["prog", "http://fakeurl", "-l"]
    with patch("sys.argv", testargs):
        import importlib
        importlib.reload(dyt)
    assert called.get('url') == "http://fakeurl"

