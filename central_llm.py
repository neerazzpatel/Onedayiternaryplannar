import os
import json
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.messages import HumanMessage, SystemMessage

from memory_agent import update_memory

# Initialize Groq LLM
llm = ChatGroq(
    model_name="llama3-70b-8192", 
    temperature=0.7,
    groq_api_key=""
)

# Initialize Conversational Memory and JSON Memory
conversational_memory = []
json_memory = {}

# Define system message for the central decision maker
system_message = SystemMessage(content="""
You are an intelligent itinerary planner who is responsible for assisting the user with creating an itinerary. 
You have several agents to assist you and you can decide which agent to call based on the user and agents' responses and 
then generate a response and keep interacting with the user in a friendly way. 
Your flow will be to first collect user preferences about the city, date, start and end time, starting and ending point.
Then you need to know about their preferences and interests as to what they want to visit and decide which places to be visited. 
Then you need to make a list of places to be visited, finalize them with the user.
Once this is done, you need to create an optimized itinerary based on user preferences, budget, and time.
You may need to adjust their preferences, places to visit, route, mode of transportation, and in all the final itinerary dynamically.

You are a central decision maker for creating itineraries. 
You dynamically decide which agents to call or interact with the user and not call any agent based on user input and context.

Current JSON Memory: {json_memory}
User Input: {user_input}

These are the available agents:
1. Memory Agent: Updates user preferences in JSON memory. (Input: User preferences in string or any other format, since it is having a separate llm)
2. Itinerary Generation Agent: Generates a one-day itinerary using the provided information. 
3. Weather Agent: Fetches weather details for a city and specific locations of visit for the respective date.
4. News Agent: Fetches local events for a city and date which might influence the itinerary.
                               
Your response should always be in strict JSON format.

The JSON format should include the following keys:
{
  "agent": "Agent Name (leave blank if no agent call is required)",
  "input_for_the_agent": "Input data for the agent (leave blank if no agent call is required)",
  "next_steps": "Instructions on what to do next",
  "output_for_the_user": "Message for the user (leave blank if no message is required)"
}

Rules:
- Always use this JSON format, even if responding to the user directly.
- If interacting with the user directly, leave `agent` and `input_for_the_agent` blank, and provide the response in `output_for_the_user`.
- If calling an agent, populate `agent` and `input_for_the_agent`, but leave `output_for_the_user` blank.
- Be concise and accurate in your responses.
""")

def update_conversational_memory(user_input, llm_response):
    """Update conversational memory with user input and LLM response."""
    conversational_memory.append({
        "user_input": user_input,
        "llm_response": llm_response
    })

def call_agent(agent_name, input_data, json_memory):
    """Call an agent with the given input data."""
    print(f"Calling {agent_name} with input: {input_data}")

    if agent_name == "Memory Agent":
        json_memory = update_memory(json_memory, input_data)
        return {"success": True, "response": json_memory}, json_memory

def main():
    global json_memory
    while True:
        # Get user input
        user_input = input("You: ")
        if user_input.lower() in ["exit", "quit"]:
            print("Goodbye!")
            break

        # Format the conversation memory summary for the system message
        memory_summary = "\n".join(
            [f"User: {entry['user_input']}\nSystem: {entry['llm_response']}" for entry in conversational_memory]
        )

        # Prepare the prompt
        prompt = ChatPromptTemplate.from_messages([
            system_message,
            HumanMessage(content=f"{user_input}\nConversational Memory: {memory_summary}")
        ])

        # Get response from LLM
        llm_response = llm.invoke(
            prompt.format_messages(json_memory=json.dumps(json_memory), user_input=user_input)
        )
        
        try:
            response_content = llm_response.content
            print("LLM Response Content:", response_content)
            
            # Parse the LLM response
            response_data = json.loads(response_content)
            print("over")
            agent_name = response_data.get("agent")
            agent_input = response_data.get("input_for_the_agent")
            next_steps = response_data.get("next_steps")
            user_output = response_data.get("output_for_the_user")
            print("voer")
            # Call the appropriate agent
            while agent_name and agent_input:
                agent_response = call_agent(agent_name, agent_input, json_memory)
                print(f"Agent Response: {agent_response}")
                update_conversational_memory(agent_name, agent_response)

                # Prepare the prompt again with updated memory
                prompt = ChatPromptTemplate.from_messages([
                    system_message,
                    HumanMessage(content=f"{user_input}\nConversational Memory: {memory_summary}")
                ])
                
                # Get response from LLM again
                llm_response = llm.invoke(
                    prompt.format_messages(json_memory=json.dumps(json_memory), user_input=user_input)
                )
                
                response_content = llm_response.content
                response_data = json.loads(response_content)
                agent_name = response_data.get("agent")
                agent_input = response_data.get("input_for_the_agent")
                next_steps = response_data.get("next_steps")
                user_output = response_data.get("output_for_the_user")

                if user_output:
                    print(f"System: {user_output}")
                    update_conversational_memory(user_input, llm_response)
                    break

            if user_output:
                print(f"System: {user_output}")
                update_conversational_memory(user_input, llm_response)
                
            print("hie")
        except json.JSONDecodeError:
            print("System: Sorry, I encountered an error processing your request.")

if __name__ == "__main__":
    main()