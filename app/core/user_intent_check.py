from app.core.client import client, model
from app.core.intent_search import check_intent
from time import sleep
from app.core.chat_handler import handle_chat, handle_job_match, evaluate_resume

while True:
    print("\n=======================")
    user_msg = input("\nUser: ").strip()
    print("=======================\n")

    if user_msg.lower() == "exit":
        print("AskMeAI: Goodbye!")
        break

    if not user_msg:
        continue

    intent = (check_intent(user_msg) or "").strip().lower()

    if intent == "yes":
        print("\n=======================")
        print("AskMeAI: Enter the job description: ")
        response_text = handle_job_match(user_msg)
        print()
        print("=======================\n")

    elif intent == "no":
        print("\n=======================")
        print("\nAskMeAI: ", end="")
        handle_chat(user_msg)
        print()
        print("=======================\n")

    else:
        print("AskMeAI: Unable to identify your request.")