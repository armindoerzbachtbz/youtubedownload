import pytest
from unittest.mock import patch, MagicMock
import download_youtube

class DummyStream:
    def __init__(self, res=None, abr=None):
        self.resolution = res
        self.abr = abr

    def download(self, output_path, filename):
        # Simuliere Download
        return f"{output_path}/{filename}"

def test_download_video_success():
    # Mock YouTube Objekt und Streams
    with patch('download_youtube.YouTube') as MockYT:
        mock_yt = MockYT.return_value
        mock_video_stream = MagicMock()
        mock_audio_stream = MagicMock()

        # Setup video streams filter
        mock_yt.streams.filter.side_effect = lambda **kwargs: [DummyStream(res='720p')] if kwargs.get('mime_type') == 'video/mp4' else [DummyStream(abr='128kbps')]
        mock_yt.streams.filter.return_value.order_by = lambda x: mock_yt.streams.filter.return_value
        mock_yt.streams.filter.return_value.desc = lambda: mock_yt.streams.filter.return_value
        mock_yt.streams.filter.return_value.first = lambda: DummyStream()

        # Test Aufruf - sollte ohne Exception durchlaufen
        download_youtube.download_video("http://fakeurl", "/tmp", resolution='720p', audiores='128kbps')

def test_download_video_no_video_stream():
    with patch('download_youtube.YouTube') as MockYT:
        mock_yt = MockYT.return_value
        # Video streams leer
        mock_yt.streams.filter.side_effect = lambda **kwargs: [] if kwargs.get('mime_type') == 'video/mp4' else [DummyStream(abr='128kbps')]
        with pytest.raises(download_youtube.ResNotFoundException):
            download_youtube.download_video("http://fakeurl", "/tmp", resolution='720p')

def test_download_video_no_audio_stream():
    with patch('download_youtube.YouTube') as MockYT:
        mock_yt = MockYT.return_value
        # Audio streams leer
        mock_yt.streams.filter.side_effect = lambda **kwargs: [DummyStream(res='720p')] if kwargs.get('mime_type') == 'video/mp4' else []
        with pytest.raises(download_youtube.ResNotFoundException):
            download_youtube.download_video("http://fakeurl", "/tmp", resolution='720p', audiores='128kbps')

def test_list_available_resolution(capsys):
    with patch('download_youtube.YouTube') as MockYT:
        mock_yt = MockYT.return_value
        mock_yt.streams.filter.side_effect = lambda **kwargs: [DummyStream(res='720p')] if kwargs.get('mime_type') == 'video/mp4' else [DummyStream(abr='128kbps')]
        download_youtube.list_available_resolution("http://fakeurl")
        captured = capsys.readouterr()
        assert "Videostreams" in captured.out
        assert "Audiostreams" in captured.out
