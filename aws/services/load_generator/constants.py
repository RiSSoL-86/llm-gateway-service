from typing import Final

CHAT_PATH: Final = "/chat/completions"
REQUEST_TIMEOUT: Final = 60
DRAIN_SECONDS: Final = 60
WINDOW_SECONDS: Final = 10
STREAM_DATA: Final = "data: "
STREAM_DONE: Final = "data: [DONE]"
STREAM_INCOMPLETE: Final = "StreamIncomplete"
DRAIN_TIMEOUT: Final = "DrainTimeout"

SYSTEM_PROMPT: Final = "You are a helpful assistant. Answer briefly."
QUESTIONS: Final = (
    "How do I reverse a list in Python?",
    "Explain the difference between TCP and UDP.",
    "Write a short email asking for a day off.",
    "What is the capital of Australia?",
    "Summarize the plot of Hamlet in three sentences.",
    "Give me three ideas for a team building event.",
    "How does HTTPS keep data private?",
    "Translate 'good morning' into Spanish and German.",
    "What are the pros and cons of remote work?",
    "Suggest a name for a coffee shop near a university.",
)
