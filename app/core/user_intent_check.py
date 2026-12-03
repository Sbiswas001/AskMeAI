from app.core.client import client, model
from app.core.intent_search import check_intent
from time import sleep
from app.core.chat_handler import handle_chat

while True:

    user_msg = input("\nUser: ").strip()

    if user_msg.lower() == "exit":
        print("AskMeAI: Goodbye!")
        break

    if not user_msg:
        continue

    intent = (check_intent(user_msg) or "").strip().lower()

    if intent == "yes":
        print("AskMeAI: Job description matching will be implemented soon!")
        continue

    elif intent == "no":
        print("\nAskMeAI: ", end="")
        handle_chat(user_msg)
        print()

    else:
        print("AskMeAI: Unable to identify your request.")