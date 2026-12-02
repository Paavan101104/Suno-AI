
from app.services.transcript_cleaner import (
    clean_text,
    clean_transcript_segments,
    transcript_to_text
)


def test_clean_text():

    text = "  Hello    World   "

    result = clean_text(text)

    assert result == "Hello World"


def test_clean_transcript_segments():

    segments = [
        {
            "text": " Hello everyone ",
            "start": 0,
            "duration": 2.5
        },
        {
            "text": "   ",
            "start": 2.5,
            "duration": 1.0
        },
        {
            "text": "आज हम बात करेंगे।",
            "start": 3.5,
            "duration": 3.0
        }
    ]

    result = clean_transcript_segments(segments)

    assert len(result) == 2
    assert result[0]["text"] == "Hello everyone"
    assert result[1]["text"] == "आज हम बात करेंगे।"
    assert result[1]["start"] == 3.5


def test_transcript_to_text():

    segments = [
        {
            "text": "Hello everyone",
            "start": 0,
            "duration": 2.5
        },
        {
            "text": "आज हम बात करेंगे।",
            "start": 3.5,
            "duration": 3.0
        }
    ]

    result = transcript_to_text(segments)

    assert "[0.00] Hello everyone" in result
    assert "[3.50] आज हम बात करेंगे।" in result


if __name__ == "__main__":

    test_clean_text()
    test_clean_transcript_segments()
    test_transcript_to_text()

    print("All transcript cleaner tests passed!")
