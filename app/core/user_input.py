from app.core.client import client, model
from app.core.intent_search import check_intent
from time import sleep

user_msg = input("Enter your message:")

response = check_intent(user_msg)

print(response)
sleep(5)