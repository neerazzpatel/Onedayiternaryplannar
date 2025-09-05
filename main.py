from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import json
import os
import requests
import googlemaps
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

app = FastAPI()

# Initialize global variables
json_memory = {}
places = {}
detailed_routes = []

# Initialize LLMs and Google Maps Client
memory_llm = ChatGroq(model_name="llama3-70b-8192", temperature=0.2, groq_api_key="")
places_llm = ChatGroq(model_name="llama3-70b-8192", temperature=0.2, groq_api_key="")
llm = ChatGroq(model_name="llama3-70b-8192", temperature=0.7, groq_api_key="")
llm_itinerary_generation = ChatGroq(model_name="llama3-70b-8192", temperature=0.6, groq_api_key="")
gmaps = googlemaps.Client(key="")

class LLMInput(BaseModel):
    llm_input: str
88590
@app.post("/memory_agent")
def memory_agent(input: LLMInput):
    global json_memory
    system_message = SystemMessage(content=f"""
    You are an intelligent memory manager.
    You will be given the input from the central decision maker LLM who is using you as one of the agents to manage a one-day itinerary.
    The existing memory: {json_memory}
    The input from the LLM: {input.llm_input}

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
    
    human_message = HumanMessage(content=input.llm_input)

    try:
        response = memory_llm.invoke([system_message, human_message])
        json_memory = json.loads(response.content)
        return json_memory
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error in memory_agent: {e}")

@app.post("/places_agent")
def places_agent(input: LLMInput):
    global places
    global json_memory
    system_message = SystemMessage(content=f"""
    You are an intelligent assistant responsible for generating a query for finding places in a city.
    The user has given the following memory JSON:
    {json.dumps(json_memory)}
    You have llm input data: {input.llm_input}, city is mentioned in the memory_json if required and memory as {json_memory}.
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
    api_key = ""
    max_results = 5 
    url = f"https://maps.googleapis.com/maps/api/place/textsearch/json?query={query}+{city}&key={api_key}&types={types}"

    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()

        if data['status'] == 'OK':
            for result in data['results'][:max_results]:
                place = {
                    'name': result['name'],
                    'address': result.get('formatted_address'),
                    'description': result.get('vicinity') or result.get('name'),
                    'types': result.get('types'),
                    'latitude': result['geometry']['location']['lat'],
                    'longitude': result['geometry']['location']['lng']
                }
                places[result['place_id']] = place
            return places
    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=500, detail=f"Error in places_agent: {e}")

@app.post("/fetch_and_optimize_routes")
def fetch_and_optimize_routes(input: LLMInput):
    global detailed_routes
    global places

    def extract_origins_destinations(places):
        origins = []
        destinations = []
        for place_id, place_info in places.items():
            lat_lng = f"{place_info['latitude']},{place_info['longitude']}"
            origins.append(lat_lng)
            destinations.append(lat_lng)
        return origins, destinations
    
    origins, destinations = extract_origins_destinations(places)

    def fetch_distance_matrix(origins, destinations):
        try:
            response = gmaps.distance_matrix(origins, destinations, mode="driving", units="metric")
            if response['status'] == 'OK':
                return response
            else:
                raise Exception(f"Error from Distance Matrix API: {response['status']}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error: {e}")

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
        return routes
    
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
        
        if not response.content.strip():
            raise HTTPException(status_code=500, detail="Empty response from the LLM API.")
        try:
            return json.loads(response.content)
        except json.JSONDecodeError as e:
            raise HTTPException(status_code=500, detail=f"Invalid JSON response: {response.content}")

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

    distance_matrix_response = fetch_distance_matrix(origins, destinations)
    routes = extract_routes(distance_matrix_response, origins, destinations)
    optimized_routes = optimize_routes_with_llm(routes, input.llm_input)
    detailed_routes = get_route_details_for_optimized_path(optimized_routes['optimized_path'], +-gmaps_api_key)
    return detailed_routes

@app.get("/")
def root():
    return {"message": "Hello World"}

@app.post("/generate_itinerary_with_llm")
def generate_itinerary_with_llm(input: LLMInput):
    global detailed_routes
    global json_memory
    global places

    system_message = SystemMessage(content=f"""
    Create a detailed one day travel itinerary based on the following directions:
    {detailed_routes}
    You also have the information about the user preferences in the {json_memory} memory.
    {input.llm_input} and {places}
    Ensure the output includes key attractions and travel tips for each stop.
    This should be a detailed itinerary for a one-day trip which includes everything like a guide.
    Use the information {detailed_routes} and {json_memory} and {places} to generate the customised iternery catered to the user.
    The itinerary should be detailed and should include all the necessary information like the travelling time, distance, key attractions, travel tips, travel modes etc.
    """)

    response = llm_itinerary_generation.invoke([system_message])
    return response.content

@app.post("/user_input")
def user_input(input: LLMInput):
    global json_memory
    global places
    global detailed_routes

    client = Groq(api_key="")
    model = "llama-3.3-70b-versatile"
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

    messages = [
        {
            "role": "system",
            "content": system_message.content,
        },
        {
            "role": "user",
            "content": input.llm_input,
        }
    ]

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        stream=False,
        tools=[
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
        ],
        tool_choice="auto",
    )

    assistant_message_content = response.choices[0].message.content
    return {"assistant_message": assistant_message_content}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)