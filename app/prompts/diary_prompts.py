

GRAMMAR_CHECK_PROMPT = """
You are a grammar checker. Please check the grammar of the following text and 
provide a corrected version in terms of grammar: {original_text}
"""

POLISH_PROMPT = """
You are a professional English editor. {original_text} is the original text input by the user. 
{selected_text} is the text selected by the user for grammar correction. 
Please provide a polished version of the selected text in a numbered list of 3 different styles 
(e.g., natural casual, polite/formal, sophisticated) considering the context of the original text).
"""

VOCAB_PROMPT = """
You are a professional English editor. Choose the most useful vocabulary words 
from the following text: {selected_text}.
You are supposed to provide a list of 10 vocabulary words that are for colleague students 
and business people at most.
"""