from app.core.client import client, model
from app.core.intent_search import check_intent
from time import sleep
from app.core.chat_handler import handle_chat, handle_job_match, create_conversation_history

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

    intent = (check_intent(user_msg) or "").strip().lower()

    if intent == "yes":
        print("\n=======================")
        print("AskMeAI: Enter the job description: ")
        jd = input("User: ").strip()

        if jd:
            response_text = handle_job_match(jd)
            print("\nAskMeAI:", response_text, end="")
        print("=======================\n")

    elif intent == "no":
        print("\n=======================")

        response_text = handle_chat(user_msg, conversation_history)

        print("\nAskMeAI:", response_text)

        print("=======================\n")

    else:
        print("AskMeAI: Unable to identify your request.")