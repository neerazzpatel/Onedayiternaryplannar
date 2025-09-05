import json
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import SystemMessage, HumanMessage
import unittest


# Initialize Groq LLM for memory agent
memory_llm = ChatGroq(
    model_name="llama3-70b-8192", 
    temperature=0.7,
    groq_api_key=""
)

def update_memory(json_memory, llm_input):
    # global json_memory
    system_message = SystemMessage(content=f"""
    You are an intelligent memory manager.
    You will be given the input from the central decision maker LLM who is using you as one of the agents to manage a one-day itinerary.
    The existing memory: {json.dumps(json_memory)}
    The input from the LLM: {llm_input}

    You will never make the itinerary but you will help in managing the user's preferences and activities.
    You are only and only responsible for updating the memory JSON based on the user's input and context.
    

    Carefully review the existing memory JSON and decide:
    1. If any preferences need to be updated due to changes in the user's input.
    2. If any new activities need to be appended to the itinerary.

    You can either append new activities or update existing preferences in the memory JSON.
    You can do both or either of the two based on the user's input and context.

    Once you have decided it make the necessary changes to the memory JSON.
    Your response must strictly be in JSON format without any explanations or extra text. 
    You will return the correct and updated JSON memory.

    PLEASE NOTE AGAIN THAT YOUR RESPONSE HAS TO BE IN THE JSON FORMAT ONLY.
    """)
    
    human_message = HumanMessage(content=llm_input)

    response = memory_llm.invoke([system_message, human_message])
    print("Raw response content:", response.content)  # Debugging
    json_memory = json.loads(response.content)
    return json_memory


