from agentcallinglearning import memory_agent, places_agent, fetch_and_optimize_routes, generate_itinerary_with_llm
import streamlit as st
from langchain_core.messages import SystemMessage
import json
st.title("One-Day Itinerary Planner")
st.write("Plan your perfect trip with AI-powered optimization.")
def main():
    st.title("One-Day Itinerary Planner")
    st.write("Plan your perfect trip with AI-powered optimization.")

    if "json_memory" not in st.session_state:
        st.session_state.json_memory = {}
    if "places" not in st.session_state:
        st.session_state.places = {}
    if "detailed_routes" not in st.session_state:
        st.session_state.detailed_routes = {}
    if "tools" not in st.session_state:
        st.session_state.tools = []
    if "client" not in st.session_state:
        st.session_state.client = Groq(api_key="")
    if "model" not in st.session_state:
        st.session_state.model = "llama-3.3-70b-versatile"

    system_message_content = f"""You are an itinerary planner who is responsible for assisting the user with creating an itinerary.
                               You have several agents to assist you and you can decide which agent to call based on the user and agents' responses 
                               and then generate a response and keep interacting with the user in a friendly way along with simultaneously making calls to agent.
                               Your flow will be to first collect user preferences about the city, date, start and end time, starting and ending point.
                               Then you will call places agent to get the places in the city based on the user preferences.
                               Then you will call the fetch_and_optimize_routes agent to get the optimized routes based on the places.
                               Then you will call the generate_itinerary_with_llm agent to get the detailed one-day travel itinerary based on the directions and user preferences.
                               You will not do any task other than calling the agents and managing the conversation.
                               You will not make the itinerary but you will help in managing the user's preferences and activities, your task is to just interact and take care of making the agents call. 
                               Dont do other than this. 
                               Obviously you can decide which agent to call based on the user and agents' responses and it might be dynamic what your flow has being decided.
                               You can make multiple calls to the same agent like the memory agent can be called multiple times based on the user's input and context and along with that you are calling other agents.

                               You have the knowledge of the agents available to you and you can call them based on the user's input and context.
                               There is a Current JSON Memory: {st.session_state.json_memory}, which is initiallised globally.
                               First confirm the places, then fetch and optimize the routes and then generate the itinerary.
                               There is a places dictionary which is empty initially globally.
                               The agents are:
                               1. Memory Agent: Responsible for updating the memory JSON based on the user's input and context. Arguments:llm_input
                               2. Places Agent: Responsible for generating a query for finding places and then using Google maps api to updates the dictionary named places according to the user preferences. Arguments: llm_input
                               3. Fetch and Optimize Routes: Responsible for fetching and optimizing routes using Google Maps and LLM. Here, it returns detailed_routes. Arguments: llm_input
                               4. Generate Itinerary with LLM: Responsible for generating a detailed one-day travel itinerary based on directions and user preferences. Arguments: llm_input
                               """
    system_message = SystemMessage(content=system_message_content)
    system_message_content1 = f"""You are an interaction agent who is responsible in interacting the user and managing the conversation.
                               Dont make any itinerary, rather interact with the user and ask them about preferences, check the places, fetched and optimized routes and the itinerary.
                                Your flow is to collect the user preferences, then check with the user about the places, then check with the user about final itinerary.
                                You will be interacting with the user and managing the conversation. You have the information about the {st.session_state.messages} and {st.session_state.json_memory}.
                                You are assisting in the one-day itinerary planning and you are responsible for interacting with the user and managing the conversation.
                               Never tell about the agents you are using, always be sure about it. interact with the user like a human guide only."""
    system_message1 = SystemMessage(content=system_message_content1)

    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "system",
                "content": system_message.content,
            },
            {
                "role": "user",
                "content": user_input,
            }
        ]
    if "messages1" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "system",
                "content": system_message1.content,
            },
            {
                "role": "user",
                "content": user_input,
            }
        ]


    user_input = st.text_input("User Input")

    if user_input:
        st.session_state.messages.append({
            "role": "user",
            "content": user_input,
        })

        response = st.session_state.client.chat.completions.create(
            model=st.session_state.model,
            messages=st.session_state.messages,
            stream=False,
            tools=st.session_state.tools,
            tool_choice="auto",
        )

        response_message = response.choices[0].message
        tool_calls = response_message.tool_calls
        if tool_calls:
            available_functions = {
                "memory_agent": memory_agent,
                "places_agent": places_agent,
                "fetch_and_optimize_routes": fetch_and_optimize_routes,
                "generate_itinerary_with_llm": generate_itinerary_with_llm,
            }
            st.session_state.messages.append(response_message)
            for tool_call in tool_calls:
                function_name = tool_call.function.name
                function_to_call = available_functions[function_name]
                function_args = json.loads(tool_call.function.arguments)
                function_response = function_to_call(
                    llm_input=function_args.get("llm_input")
                )
                if isinstance(function_response, (dict, list)):
                    function_response = json.dumps(function_response)
                elif not isinstance(function_response, str):
                    function_response = str(function_response)

                st.session_state.messages.append(
                    {
                        "tool_call_id": tool_call.id,
                        "role": "tool",
                        "name": function_name,
                        "content": function_response,
                    }
                )
                if function_name == "generate_itinerary_with_llm":
                    st.write(function_response)
                    break

        second_response = st.session_state.client.chat.completions.create(
            model=st.session_state.model1,
            messages=st.session_state.messages
        )
        st.write(second_response.choices[0].message.content)
        st.session_state.messages.append({
            "role": "assistant",
            "content": second_response.choices[0].message.content,
        })

if __name__ == "__main__":
    main()