
from unittest.mock import MagicMock, patch

from app.services.transcript_service import get_video_transcript


def test_transcript_cleaning_integration():

    mock_snippets = [
        MagicMock(
            text="  Hello everyone  ",
            start=0,
            duration=2.5
        ),
        MagicMock(
            text="   ",
            start=2.5,
            duration=1.0
        ),
        MagicMock(
            text="  आज हम बात करेंगे। ",
            start=3.5,
            duration=3.0
        )
    ]

    mock_fetched = MagicMock()
    mock_fetched.__iter__.return_value = iter(mock_snippets)
    mock_fetched.language = "Hindi"
    mock_fetched.language_code = "hi"
    mock_fetched.is_generated = True

    mock_selected = MagicMock()
    mock_selected.is_generated = True
    mock_selected.language = "Hindi"
    mock_selected.language_code = "hi"
    mock_selected.is_translatable = False
    mock_selected.fetch.return_value = mock_fetched

    mock_api = MagicMock()
    mock_api.list.return_value = [mock_selected]

    with patch(
        "app.services.transcript_service.YouTubeTranscriptApi",
        return_value=mock_api
    ):

        result = get_video_transcript(
            "https://www.youtube.com/watch?v=BgeNDG5jD60"
        )

    assert result["total_segments"] == 2

    assert result["transcript"][0]["text"] == "Hello everyone"

    assert result["transcript"][1]["text"] == "आज हम बात करेंगे।"

    assert result["transcript"][1]["start"] == 3.5

    print("Transcript integration test passed!")


if __name__ == "__main__":
    test_transcript_cleaning_integration()
