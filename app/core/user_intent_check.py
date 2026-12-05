from app.core.chat_handler import (
    create_conversation_history,
    format_job_match_summary,
    handle_job_match_structured,
    stream_chat,
)
from app.core.intent_search import classify_intent


def run_cli() -> None:
    """Run the interactive terminal portfolio assistant loop."""
    conversation_history = create_conversation_history()

    while True:
        print("\n=======================")
        user_msg = input("\nUser: ").strip()
        print("=======================\n")

        if user_msg.lower() == "exit":
            print("AskMeAI: Goodbye!")
            break

        if not user_msg:
            continue

        intent = classify_intent(user_msg)

        if intent == "job_description_provided":
            _, evaluation = handle_job_match_structured(user_msg)
            print("AskMeAI:\n" + format_job_match_summary(evaluation))
            print("=======================\n")
        elif intent == "job_match_request":
            print("AskMeAI: Enter the job description:")
            jd = input("User: ").strip()
            if jd:
                _, evaluation = handle_job_match_structured(jd)
                print("\nAskMeAI:\n" + format_job_match_summary(evaluation))
            print("=======================\n")
        else:
            print("AskMeAI: ", end="", flush=True)
            for chunk in stream_chat(user_msg, conversation_history):
                print(chunk, end="", flush=True)
            print("\n=======================\n")


if __name__ == "__main__":
    run_cli()
