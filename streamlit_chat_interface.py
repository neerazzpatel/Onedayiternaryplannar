import json
from groq import Groq
import json
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import SystemMessage, HumanMessage
import os
import requests
import googlemaps
import streamlit as st


# Initialize global json_memory




if "json_memory" not in st.session_state:
    json_memory = {}
    st.session_state.json_memory = {}
if "places" not in st.session_state:
    st.session_state.places = {}
    places = {}
if "detailed_routes" not in st.session_state:
    st.session_state.detailed_routes = []
    detailed_routes = []
if "messages" not in st.session_state:
    st.session_state.messages = []
if "messages1" not in st.session_state:
    st.session_state.messages1 = []
tools = [
    {
        "type": "function",
        "function": {
            "name": "memory_agent",
            "description": "Update the memory JSON based on the user's input and context",
            "parameters": {
                "type": "object",
                "properties": {
                    "llm_input": {
                        "type": "string",
                        "description": "The input from the LLM",
                    }
                },
                "required": ["json_memory", "llm_input"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "places_agent",
            "description": "Returns the places dictionary based on the user's input and context",
            "parameters": {
                "type": "object",
                "properties": {
                    "llm_input": {
                        "type": "string",
                        "description": "The input from the LLM",
                    }
                },
                "required": ["llm_input"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fetch_and_optimize_routes",
            "description": "Fetches and optimizes routes using Google Maps and LLM",
            "parameters": {
                "type": "object",
                "properties": {
                    "llm_input": {
                        "type": "string",
                        "description": "The input from the LLM",
                    }
                },
                "required": ["llm_input"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_itinerary_with_llm",
            "description": "Generates a detailed one-day travel itinerary based on directions and user preferences",
            "parameters": {
                "type": "object",
                "properties": {
                    "llm_input": {
                        "type": "string",
                        "description": "The input from the LLM",
                    }
                },
                "required": ["llm_input"],
            },
        },
    }
    ]
#  --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# TOOL NUMBER 1 - MEMEORY AGENT
#  --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

memory_llm = ChatGroq(
    model_name="llama3-70b-8192", 
    temperature=0.2,
    groq_api_key=""
)
def memory_agent(llm_input):
    global json_memory
    os.write(1,b'Memory Agent was called.\n')

    system_message = SystemMessage(content=f"""
    You are an intelligent memory manager.
    You will be given the input from the central decision maker LLM who is using you as one of the agents to manage a one-day itinerary.
    The existing memory: {json_memory}
    The input from the LLM: {llm_input}

    You will never make the itinerary but you will help in managing the user's preferences and activities.
    You are only and only responsible for updating the memory JSON based on the user's input and context.
    

    Carefully review the existing memory JSON and decide:
    1. If any preferences need to be updated due to changes in the user's input.
    2. If any new activities need to be appended to the itinerary.

    You can either append new activities or update existing preferences in the memory JSON.
    You can do both or either of the two based on the user's input and context.

    Once you have decided it, make the necessary changes to the memory JSON.
    Your response must strictly be in JSON format without any explanations or extra text. 
    You will return the correct and updated JSON memory.

    PLEASE NOTE AGAIN THAT YOUR RESPONSE HAS TO BE IN THE JSON FORMAT ONLY.
    """)
    
    human_message = HumanMessage(content=llm_input)

    try:
        response = memory_llm.invoke([system_message, human_message])
        print("Updated Memory:", response.content)  # Debugging
        json_memory = json.loads(response.content)
        st.session_state.json_memory = json_memory

        return json_memory
    

    except Exception as e:
        print(f"Error in memory_agent: {e}")
        return json.dumps({"error": str(e)})


#  --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# TOOL NUMBER 2 - PLACES AGENT
#  --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------


# Initialize LLM
places_llm = ChatGroq(
    model_name="llama3-70b-8192",
    temperature=0.2,
    groq_api_key=""  
)

# Function to generate query using LLM
def places_agent(llm_input):
    """Generates a search query using an LLM."""
    global places
    global json_memory
    system_message = SystemMessage(content=f"""
    You are an intelligent assistant responsible for generating a query for finding places in a city.
    The user has given the following memory JSON:
    {json.dumps(json_memory)}
    You have llm input data: {llm_input}, city is mentioned in the memory_json if required and memory as {json_memory}.
    Based on these, construct a query string and a types string that can be used to search for relevant places using the Google Places API.
    The query should consider user preferences, city name, and anything relevant provided in the memory.
    You can only specify place types from a predefined list provided by Google. You cannot create custom place types.
    You can specify up to 10 different place types in a single request.
    Respond only with the query string in a JSON format:
    {{
        "city": "<Your Generated City>",
        "query": "<Your Generated Query>"
        "types": "<Your Generated Types>"
    }}
    Make sure to give your responses in the JSON format as shown above and nothing else. 
    This is to ensure that the response can be easily parsed and used by the central decision maker.
    Your reponse will be only JSON format and no other explanation. 
    """)

    response = places_llm.invoke([system_message])
    query_data = json.loads(response.content)

    city = query_data["city"]
    query = query_data["query"]
    types = query_data["types"]
    api_key = ""  # Google Maps API key
    max_results = 5 
    url = f"https://maps.googleapis.com/maps/api/place/textsearch/json?" \
        f"query={query}+{city}&key={api_key}" \
        f"&types={types}"

    try:
      response = requests.get(url)
      response.raise_for_status()  # Raise an exception for bad status codes

      data = response.json()

      if data['status'] == 'OK':
        
        for result in data['results'][:max_results]:
          place = {
              'name': result['name'],
              'address': result.get('formatted_address'),
              'description': result.get('vicinity') or result.get('name'),
              'types': result.get('types'),  # Use vicinity or name as description
              'latitude': result['geometry']['location']['lat'],
              'longitude': result['geometry']['location']['lng']
          }
          places[result['place_id']] = place
        print("Places Updated :", places) 
        
    except requests.exceptions.RequestException as e:
      print(f"Error in places: {e}")
    st.session_state.places = places
    return places

#  --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# TOOL NUMBER 3 - OPTIMISATION AGENT
#  --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

gmaps_api_key = ""
llm_api_key = ""

# Initialize Google Maps Client
gmaps = googlemaps.Client(key=gmaps_api_key)

# Initialize LLM
llm = ChatGroq(
    model_name="llama3-70b-8192",
    temperature=0.7,
    groq_api_key=llm_api_key
)

def fetch_and_optimize_routes(llm_input):
    global detailed_routes
    global places
    global json_memory
    
    # Step 0 : Define origins and destinations
    def extract_origins_destinations(places):
        origins = []
        destinations = []
        for place_id, place_info in places.items():
            lat_lng = f"{place_info['latitude']},{place_info['longitude']}"
            origins.append(lat_lng)
            destinations.append(lat_lng)
        return origins, destinations
    
    origins, destinations = extract_origins_destinations(places)

    print("Origins:", origins)
    print("Destinations:", destinations)

    # Step 1: Fetch Distance Matrix
    def fetch_distance_matrix(origins, destinations):
        try:
            response = gmaps.distance_matrix(origins, destinations, mode="driving", units="metric")
            if response['status'] == 'OK':
                return response
            else:
                raise Exception(f"Error from Distance Matrix API: {response['status']}")
        except Exception as e:
            print(f"Error: {e}")
            exit()

    # Step 2: Extract Routes from Response
    def extract_routes(distance_matrix_response, origins, destinations):
        routes = []
        for origin_idx, origin in enumerate(origins):
            for destination_idx, destination in enumerate(destinations):
                element = distance_matrix_response['rows'][origin_idx]['elements'][destination_idx]
                if element['status'] == 'OK':
                    routes.append({
                        "origin": origins[origin_idx],
                        "destination": destinations[destination_idx],
                        "distance": element['distance']['text'],
                        "duration": element['duration']['text'],
                        "distance_value": element['distance']['value'],
                        "duration_value": element['duration']['value']
                    })
        print("Fetching and optimizing routes...", routes)
        return routes
    
    # Step 3: Optimize Routes Using LLM
    def optimize_routes_with_llm(routes, llm_input):
        summarized_routes = [{"origin": route["origin"], "destination": route["destination"], "distance": route["distance"], "duration": route["duration"]} for route in routes]
        system_message = SystemMessage(content=f"""
        You are an intelligent assistant tasked with optimizing travel routes.
        Here are the summarized routes: {summarized_routes}.
        Here is the input from the LLM: {llm_input}
        Generate an optimized path that minimizes the total travel time or distance.
        Respond only with a JSON object containing the optimized route in the following format:
        {{
            "optimized_path": [
                {{
                    "origin": "<origin_coordinates>",
                    "destination": "<destination_coordinates>",
                    "distance": "<distance_text>",
                    "duration": "<duration_text>"
                }},
                ...
            ]
        }}
        Dont output anything other than the JSON object.
        This is a must case.
        not even a single character should be outputted other than the JSON object.
        Ensure the response is concise and matches the provided format.
        Also, ensure that this has to be in a json format. this is a must case. if you are outputting something other than only json, convert it to json and return only the json and nothing else. this is very curcial.
        """)
        response = llm.invoke([system_message])
        print("Response Content:", response.content)
        print("---------------------------------------------------")
        
        # Check if response.content is empty or not JSON
        if not response.content.strip():
            raise ValueError("Empty response from the LLM API.")
        try:
            return json.loads(response.content)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON response: {response.content}") from e

    # Step 4: Fetch Detailed Directions
    def get_route_details_for_optimized_path(optimized_path, gmaps_api_key):
        gmaps = googlemaps.Client(key=gmaps_api_key)
        modes = ["driving", "walking"]
        detailed_routes = []

        for segment in optimized_path:
            segment_info = {
                "origin": segment["origin"],
                "destination": segment["destination"],
                "distance": segment["distance"],
                "duration": segment["duration"],
                "details": {}
            }

            for mode in modes:
                directions_result = gmaps.directions(segment["origin"], segment["destination"], mode=mode)

                if directions_result:
                    route = directions_result[0]['legs'][0]
                    summary = directions_result[0]['summary']
                    start_address = route['start_address']
                    end_address = route['end_address']
                    start_coords = route['start_location']
                    end_coords = route['end_location']

                    segment_info["details"][mode] = {
                        "summary": summary,
                        "start_address": start_address,
                        "end_address": end_address,
                        "start_coordinates": start_coords,
                        "end_coordinates": end_coords
                    }
            
            detailed_routes.append(segment_info)
        
        return detailed_routes

    # Execute steps
    distance_matrix_response = fetch_distance_matrix(origins, destinations)
    routes = extract_routes(distance_matrix_response, origins, destinations)
    optimized_routes = optimize_routes_with_llm(routes, llm_input)
    detailed_routes = get_route_details_for_optimized_path(optimized_routes['optimized_path'], gmaps_api_key)
    print("Detailed Routes:", detailed_routes)
    print("---------------------------------------------------")
    st.session_state.detailed_routes = detailed_routes  # Update session state
    return detailed_routes

#  --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# TOOL NUMBER 4 - ITERNERARY GENERATION AGENT
#  --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

# Initialize LLM
llm_iternerary_generation = ChatGroq(
    model_name="llama3-70b-8192",
    temperature=0.6,
    groq_api_key=llm_api_key
)

def generate_itinerary_with_llm(llm_input):
    global detailed_routes
    global json_memory
    global places
    # Prepare system message for LLM
    system_message = SystemMessage(content=f"""
    Create a detailed one day travel itinerary based on the following directions:
    {detailed_routes}
    You also have the information about the user preferences in the {json_memory} memory.
    {llm_input} and {places}
    Ensure the output includes key attractions and travel tips for each stop.
    This should be a detailed itinerary for a one-day trip which includes everything like a guide.
    Use the information {detailed_routes} and {json_memory} and {places} to generate the customised iternery catered to the user.
    The itinerary should be detailed and should include all the necessary information like the travelling time, distance, key attractions, travel tips, travel modes etc.
    """)

    # Invoke LLM to generate the itinerary
    response = llm_iternerary_generation.invoke([system_message])
    print("Itinerary Generated:", response.content)
    print("---------------------------------------------------")
    return response.content

#  --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# CENTRAL DECISION MAKER LLM AGENT
#  --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------



# Initialize Streamlit UI
st.title("One-Day Itinerary Planner")
st.write("Plan your perfect trip with AI-powered optimization.")

st.subheader("Chat with the Itinerary Assistant")
# if "messages" not in st.session_state:
#     st.session_state["messages"] = []

# for msg in st.session_state["messages"]:
#     with st.chat_message(msg["role"]):
#         st.write(msg["content"])


# st.session_state["messages"] = []
def agentcallinglearning():
    global json_memory  # Declare json_memory as global to modify it within the function
    global places
    global detailed_routes
    global tools
    global messages
    global messages1

    json_memory = st.session_state.json_memory
    places = st.session_state.places
    detailed_routes = st.session_state.detailed_routes
    messages = st.session_state.messages
    messages1 = st.session_state.messages1

    # Add a counter for unique keys
    # if "input_counter" not in st.session_state:
    #     st.session_state["input_counter"] = 0

    # Initialize Groq client
    client = Groq(api_key="")
    model = "llama-3.3-70b-versatile"
    # json_memory = {}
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
                               There is a Current JSON Memory: {json_memory}, which is initiallised globally.
                               First confirm the places, then fetch and optimize the routes and then generate the itinerary.
                               There is a places dictionary which is empty initially globally.
                               The agents are:
                               1. Memory Agent: Responsible for updating the memory JSON based on the user's input and context. Arguments:llm_input
                               2. Places Agent: Responsible for generating a query for finding places and then using Google maps api to updates the dictionary named places according to the user preferences. Arguments: llm_input
                               3. Fetch and Optimize Routes: Responsible for fetching and optimizing routes using Google Maps and LLM. Here, it returns detailed_routes. Arguments: llm_input
                               4. Generate Itinerary with LLM: Responsible for generating a detailed one-day travel itinerary based on directions and user preferences. Arguments: llm_input
                               """
    system_message = SystemMessage(content=system_message_content)

    if st.session_state["messages"] == []:
        st.session_state["messages"] = [
            {
                "role": "system",
                "content": system_message.content,
            },
        ]
        messages = st.session_state["messages"]
    
    
    # # st.session_state["input_counter"] += 1
    # if "messages" not in st.session_state:
    #     # messages = []
    #     st.session_state["messages"] = [
    #         {
    #             "role": "system",
    #             "content": system_message.content,
    #         },
    #     ]
    user_input = st.chat_input("You:")  
    if user_input:

        st.session_state["messages"].append({"role": "user", "content": user_input})
        messages = st.session_state["messages"]

        with st.chat_message("user"):
            st.write(user_input)  
        

        system_message_content1 = f"""You are an interaction agent who is responsible in interacting the user and managing the conversation.
                                Dont make any itinerary, rather interact with the user and ask them about preferences, check the places, fetched and optimized routes and the itinerary.
                                    Your flow is to collect the user preferences, then check with the user about the places, then check with the user about final itinerary.
                                    You will be interacting with the user and managing the conversation. You have the information about the {messages} and {json_memory}.
                                    You are assisting in the one-day itinerary planning and you are responsible for interacting with the user and managing the conversation.
                                """
        system_message1 = SystemMessage(content=system_message_content1)
        if messages1 == []:
            st.session_state["messages1"] = [
                {
                    "role": "system",
                    "content": system_message1.content,}]
            messages1 = st.session_state["messages1"]
        # if "messages1" not in st.session_state:
        #     # messages1 = []
        #     st.session_state["messages1"] = [
        #         {
        #             "role": "system",
        #             "content": system_message1.content,
        #         },
        #     ]
        st.session_state["messages1"].append({"role": "user", "content": user_input})
        messages1 = st.session_state["messages1"]   
        
        if user_input.lower() in ["exit", "quit"]:
            print("Goodbye!")
            st.stop()
        response = client.chat.completions.create(
            model=model, # LLM to use
            messages=messages, # Conversation history
            stream=False,
            tools=tools, # Available tools (i.e. functions) for our LLM to use
            tool_choice="auto", # Let our LLM decide when to use tools
            )
        assistant_message_content = response.choices[0].message.content
        print(f"Assistant: {assistant_message_content}")

        response_message = response.choices[0].message
        tool_calls = response_message.tool_calls
        if tool_calls:
            available_functions = {
                "memory_agent": memory_agent,
                "places_agent": places_agent,
                "fetch_and_optimize_routes": fetch_and_optimize_routes,
                "generate_itinerary_with_llm": generate_itinerary_with_llm,
            }
            st.session_state["messages"].append(response_message)
            # Process each tool call
            for tool_call in tool_calls:
                function_name = tool_call.function.name
                function_to_call = available_functions[function_name]
                function_args = json.loads(tool_call.function.arguments)
                # Call the tool and get the response
                function_response = function_to_call(
                    llm_input=function_args.get("llm_input")
                )
                # Ensure the function response is a string
                if isinstance(function_response, (dict, list)):
                    function_response = json.dumps(function_response)
                elif not isinstance(function_response, str):
                    function_response = str(function_response)

                # Add the tool response to the conversation
                st.session_state["messages"].append(
                    {
                        "tool_call_id": tool_call.id, 
                        "role": "tool", # Indicates this message is from tool use
                        "name": function_name,
                        "content": function_response,
                    }
                )
                print("messages", st.session_state["messages"]) 
                print("-------------------------------------------------------------------------------")
        # Make a second API call with the updated conversation
        second_response = client.chat.completions.create(
            model=model,
            messages=st.session_state["messages1"],
        )
        print("here is the second thing started.")
        print("---------------------------------------------------------")
        print(second_response.choices[0].message.content)

        # messages1.append({"role": "assistant", "content" : second_response.choices[0].message.content})

        st.session_state["messages1"].append({"role": "assistant", "content": second_response.choices[0].message.content})
        with st.chat_message("assistant"):
            st.write(second_response.choices[0].message.content)

        
        user_input = st.text_input("You:")
        # messages1.append({"role": "user", "content" : user_input})

        # messages.append({
        #     "role": "user",
        #     "content": user_input,
        # })
        
        st.session_state["messages"].append({"role": "user", "content": user_input})
        st.session_state["messages1"].append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.write(user_input)

agentcallinglearning()

