from fastapi import FastAPI, APIRouter, HTTPException, Body
from typing import Dict
from pydantic import BaseModel
from datetime import datetime
from dotenv import load_dotenv
from pymongo import MongoClient
import os

# --------- Load environment variables ----------
load_dotenv()

# --------- MongoDB Setup ----------
from db.db import get_db
db = get_db()
client = db["hackathon_smit"]
chats_collection = client["chats"]
students_collection = client["students"]
# --------- OpenAI + Agents ----------
from agents import Agent, OpenAIChatCompletionsModel, ModelSettings, Runner  # type: ignore
from openai import AsyncOpenAI  # type: ignore
from tools.student_tool import      add_new_student,read_students, update_stu, delete_stu,Search_student_by_id
from tools.campus_faq import rag_query

openai_client = AsyncOpenAI(
    api_key=os.getenv("GEMINI_API_KEY"),
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)
agent = Agent(
    name="StudentAgent",
    instructions="""
You are an AI assistant designed to manage student records. You can carry out the following tasks:

-Create a new student record.

-Retrieve existing student records.

-Modify student records.

-Remove student records.

When answering user requests, make use of the available tools to interact with the student database. Always confirm with the user before applying any changes.

-For questions about student information, use the read_students or read_student tool.

-For adding, updating, or deleting a student, use the appropriate tool after confirming with the user.

-For general campus-related inquiries, rely on the rag_query tool to provide accurate responses based on campus FAQ documents.general campus-related questions, use the rag_query tool to provide accurate information based on the campus FAQ documents.
    """,
    model=OpenAIChatCompletionsModel(
        model="gemini-2.5-flash",
        openai_client=openai_client
    ),
    tools=[read_students, add_new_student, delete_stu, update_stu, Search_student_by_id, rag_query],
    model_settings=ModelSettings(temperature=0.7,
                                 max_tokens=1000
                                  ),
)


student_router = APIRouter()

# --------- Request Model ----------
class ChatRequest(BaseModel):
    user_input: str = None

# ---------  Save message ----------
def save_message(thread_id: str, role: str, content: str):
    chat_doc = {
        "thread_id": thread_id,
        "role": role,
        "content": content,
        "timestamp": datetime.utcnow()
    }
    result = chats_collection.insert_one(chat_doc)
    chat_doc["id"] = str(result.inserted_id)
    return chat_doc

# --------- Chat Endpoint ----------
@student_router.post("/chat/{thread_id}")
async def chat_endpoint(thread_id: str, request: ChatRequest = Body(...)) -> Dict:
    try:
        user_text = request.user_input.strip() if request.user_input else None
        if not user_text:
            raise HTTPException(status_code=400, detail="User input cannot be empty.")

        print(f"[Chat] User input for thread {thread_id}: {user_text}")
        save_message(thread_id, "user", user_text)

        # Fetch last 10 messages as context
        history_cursor = chats_collection.find({"thread_id": thread_id}).sort("timestamp", -1).limit(10)
        history = list(history_cursor)[::-1]  # reverse to oldest→newest

        messages = [{"role": doc["role"], "content": doc["content"]} for doc in history]

        # Add the latest user input
        messages.append({"role": "user", "content": user_text})

        # ✅ Run agent with plain messages
        result = await Runner.run(agent, messages)
        assistant_reply = result.final_output

        print(f"[Chat] Assistant reply for thread {thread_id}: {assistant_reply}")

        # Save assistant reply
        save_message(thread_id, "assistant", assistant_reply)

        # Fetch full thread history for response
        full_history_cursor = chats_collection.find({"thread_id": thread_id}).sort("timestamp", 1)
        full_history = [
            {
                "id": str(doc["_id"]),
                "thread_id": doc["thread_id"],
                "role": doc["role"],
                "content": doc["content"],
                "timestamp": doc["timestamp"]
            }
            for doc in full_history_cursor
        ]

        print(f"[Chat] Full history for thread {thread_id}: {full_history}")

        return {
            "thread_id": thread_id,
            "response": assistant_reply,
            "history": full_history
        }

    except Exception as e:
        print(f"[Chat] Error processing request for thread {thread_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing request: {str(e)}")
