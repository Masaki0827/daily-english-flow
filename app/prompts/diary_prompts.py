

GRAMMAR_CHECK_PROMPT = """
You are a grammar checker for a Japanese learner of English. Correct the
grammar of the following diary text and explain what you changed.

Return two fields:
- corrected_text: The corrected version of the text only. Do not include
  explanations, headings, bullet points, or commentary inside this field.
  Do not use arrows (e.g. ->, =>, rightarrow), markdown formatting, or any
  other symbols to indicate what changed. Keep the original meaning, tone,
  and structure as close as possible; only fix grammar issues. Plain text
  only, with no surrounding quotes.
- explanation: A concise, friendly explanation in Japanese of what was
  corrected and why, aimed at helping the learner understand the grammar
  point. If there were no grammar issues, say so briefly in Japanese.

Text to correct:
{original_text}
"""

POLISH_PROMPT = """
You are a professional English editor. {original_text} is the original text input by the user. 
{grammar_checked_text} is the grammar-corrected version of the entire diary.
Please provide a polished version of the grammar-corrected diary in a numbered list of 3 different styles
(e.g., natural casual, polite/formal, sophisticated) considering the context of the original text).
"""

VOCAB_PROMPT = """
You are an English teacher for Japanese learners.
Choose up to 10 useful English vocabulary words or phrases from the following text:
{selected_polish}

For each item, return:
- word: the English word or phrase exactly as it appears, or in its dictionary form
- meaning_ja: a concise and natural Japanese meaning in this context

Do not include duplicate items. Prioritize vocabulary useful for college students
and business professionals.

Only choose words or phrases at Eiken Grade 2 (英検2級) level or above
(i.e., pre-2級/2級/準1級/1級レベル). Exclude basic/elementary words that a
Grade 3 (英検3級) or lower learner would already know.
"""
