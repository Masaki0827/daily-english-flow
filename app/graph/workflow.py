from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph.state import CompiledStateGraph

from app.nodes.grammar_node import check_grammar_node
from app.nodes.polish_node import polish_text_node
from app.nodes.select_polish_node import select_polish_node
from app.nodes.vocab_node import make_vocab_list_node

from app.schemas.state import DiaryState

import logging

logger = logging.getLogger(__name__)

def build_diary_workflow(
    checkpointer: BaseCheckpointSaver,
) -> CompiledStateGraph:
    """
    Builds a state graph for the diary workflow,
    which includes grammar checking, text polishing, and vocabulary list generation.
    """
    # 1. Create a StateGraph with the DiaryState schema
    workflow = StateGraph(DiaryState)

    # 2. Add nodes to the workflow
    workflow.add_node("grammar", check_grammar_node)
    workflow.add_node("polish", polish_text_node)
    workflow.add_node("select_polish", select_polish_node)
    workflow.add_node("vocab", make_vocab_list_node)

    # 3. Define the flow of the workflow
    workflow.add_edge(START, "grammar")
    workflow.add_edge("grammar", "polish")
    workflow.add_edge("polish", "select_polish")
    workflow.add_edge("select_polish", "vocab")
    workflow.add_edge("vocab", END)

    return workflow.compile(
        checkpointer=checkpointer
    )
