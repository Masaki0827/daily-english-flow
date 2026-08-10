import json
from unittest.mock import MagicMock, patch

from app.agents.diary_agent import check_grammar, polish_text, make_vocab_list


# 1. Test for check_grammar function
@patch("app.agents.diary_agent.get_gemini_client")  # Mock the get_gemini_client function
def test_check_grammar(mock_get_gemini_client):     # Mock the Gemini client and its response
    mock_client = MagicMock()
    mock_response = MagicMock()                      # Mock the response object returned by Gemini
    mock_response.text = json.dumps(
        {
            "corrected_text": "I went to the movie.",
            "explanation": "「go」は過去の出来事なので過去形「went」に直しました。",
        }
    )
    mock_client.models.generate_content.return_value = mock_response
    mock_get_gemini_client.return_value = mock_client

    # Call the function with a sample input
    input_text = "I go to movie."
    result = check_grammar(input_text)

    # Validate (Assertion)
    # assert is used to check if the result matches the expected output.
    # if not, the test will fail and raise an AssertionError.
    assert result == (
        "I went to the movie.",
        "「go」は過去の出来事なので過去形「went」に直しました。",
    )
    mock_client.models.generate_content.assert_called_once()

# 2. Test for polish_text function
@patch("app.agents.diary_agent.get_gemini_client")
def test_polish_text(mock_get_gemini_client):
    mock_client = MagicMock()
    mock_response = MagicMock()     # Mock the response object returned by Gemini

    expected_versions = [
        "I went to the movie.",
        "I went to the cinema.",
        "I went to see a film.",
    ]

    mock_response.text = json.dumps(
        {
            "polished_versions": expected_versions,
        }
    )

    mock_client.models.generate_content.return_value = mock_response
    mock_get_gemini_client.return_value = mock_client

    original_text = "Yesterday, I go to movie with my friend."
    grammar_checked_text = "I went to the movie."

    result = polish_text(
        original_text,
        grammar_checked_text,
    )

    assert result == expected_versions
    mock_client.models.generate_content.assert_called_once()

# 3. Test for make_vocab_list function
@patch("app.agents.diary_agent.get_gemini_client")
def test_make_vocab_list(mock_get_gemini_client):
    mock_client = MagicMock()
    mock_response = MagicMock()     # Mock the response object returned by Gemini

    expected_vocab_list = [
        {"word": "cinema", "meaning_ja": "映画館"},
        {"word": "film", "meaning_ja": "映画"},
        {"word": "go to the movies", "meaning_ja": "映画を見に行く"},
    ]
    
    # json.dumps() is used to convert the dictionary to a JSON string, which is what the Gemini client would return.
    mock_response.text = json.dumps(
            {
                "vocab_list": expected_vocab_list,
            }
        )
    mock_client.models.generate_content.return_value = mock_response
    mock_get_gemini_client.return_value = mock_client

    selected_polish = "I went to the movie."
    result = make_vocab_list(selected_polish)

    assert result == expected_vocab_list
    mock_client.models.generate_content.assert_called_once()
