from unittest.mock import patch, MagicMock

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
