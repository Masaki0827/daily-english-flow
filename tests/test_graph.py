from unittest.mock import patch

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from app.graph.workflow import build_diary_workflow


def test_diary_workflow_interrupt_and_resume():
    original_text = "I go to the movie yesterday."
    grammar_checked_result = "I went to the movie yesterday."
    grammar_explanation = "「go」は過去の出来事なので過去形「went」に直しました。"
    polished_versions = [
        "I went to see a movie yesterday.",
        "Yesterday, I visited the cinema.",
        "I enjoyed a film at the cinema yesterday.",
    ]
    selected_polish = polished_versions[1]
    expected_vocab = [
        {"word": "visited", "meaning_ja": "訪れた"},
        {"word": "cinema", "meaning_ja": "映画館"},
    ]

    with (
        patch(
            "app.nodes.grammar_node.check_grammar",
            return_value=(grammar_checked_result, grammar_explanation),
        ) as mock_check_grammar,
        patch(
            "app.nodes.polish_node.polish_text",
            return_value=polished_versions,
        ) as mock_polish_text,
        patch(
            "app.nodes.vocab_node.make_vocab_list",
            return_value=expected_vocab,
        ) as mock_make_vocab_list,
    ):
        graph = build_diary_workflow(InMemorySaver())
        config = {
            "configurable": {
                "thread_id": "test-diary-001",
            }
        }

        paused_result = graph.invoke(
            {"original_text": original_text},
            config=config,
        )

        assert "__interrupt__" in paused_result
        assert paused_result["grammar_checked_result"] == grammar_checked_result
        assert paused_result["grammar_explanation"] == grammar_explanation
        assert paused_result["polished_result"] == polished_versions

        interrupt_value = paused_result["__interrupt__"][0].value
        assert interrupt_value["type"] == "select_polish"
        assert interrupt_value["polished_result"] == polished_versions

        completed_result = graph.invoke(
            Command(resume=selected_polish),
            config=config,
        )

        assert "__interrupt__" not in completed_result
        assert completed_result["selected_polish"] == selected_polish
        assert completed_result["vocab_list_result"] == expected_vocab

        mock_check_grammar.assert_called_once_with(original_text)
        mock_polish_text.assert_called_once_with(
            original_text=original_text,
            grammar_checked_text=grammar_checked_result,
        )
        mock_make_vocab_list.assert_called_once_with(selected_polish)
