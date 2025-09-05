import googlemaps
import requests
import json
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage

# Replace with your actual Google Maps and LLM API keys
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
    return routes

# Step 3: Optimize Routes Using LLM
def optimize_routes_with_llm(routes):
    summarized_routes = [{"origin": route["origin"], "destination": route["destination"], "distance": route["distance"], "duration": route["duration"]} for route in routes]
    system_message = SystemMessage(content=f"""
    You are an intelligent assistant tasked with optimizing travel routes.
    Here are the summarized routes: {summarized_routes}.
    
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
    # Debugging step: Print response content
    # print("Response Content:123nj", response.content)
    
    # Check if response.content is empty or not JSON
    if not response.content.strip():
        raise ValueError("Empty response from the LLM API.")
    try:
        return json.loads(response.content)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON response: {response.content}") from e
    

# Step 4: Fetch Detailed Directions
def get_route_details_for_optimized_path(optimized_path, gmaps_api_key):
    """
    Retrieves detailed route information for multiple travel modes
    based on an optimized path.
    
    Args:
        optimized_path: A list of dictionaries containing origin, destination,
                        distance, and duration for routes.
        api_key: Your Google Maps API key.
    
    Returns:
        A list of dictionaries containing detailed route information for each segment.
    """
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

# Step 5: Generate Itinerary Using LLM
def generate_itinerary_with_llm(directions_file):
    """
    Generates a detailed travel itinerary based on the directions provided in the file.
    
    Args:
        directions_file: Path to the .txt file containing route directions.
        
    Returns:
        A list representing the generated itinerary.
    """
    # Read the entire file content
    with open(directions_file, 'r') as file:
        directions_content = file.read()

    # Prepare system message for LLM
    system_message = SystemMessage(content=f"""
    Create a detailed one day travel itinerary based on the following directions:
    {directions_content}
    Ensure the output includes key attractions and travel tips for each stop.
    """)

    # Invoke LLM to generate the itinerary
    response = llm.invoke([system_message])

    return response.content

# Main Execution
if __name__ == "__main__":
    # Define origins and destinations
    origins = ["40.714224,-73.961452", "34.052235,-118.243683"]  # New York, Los Angeles
    destinations = ["41.878113,-87.629799", "36.162664,-86.781602"]  # Chicago, Nashville

    # Step 1: Fetch distance matrix
    distance_matrix_response = fetch_distance_matrix(origins, destinations)

    # Step 2: Extract route information
    routes = extract_routes(distance_matrix_response, origins, destinations)

    # Step 3: Optimize routes using LLM
    optimized_routes = optimize_routes_with_llm(routes)
    print("Optimized Routes:", optimized_routes)
    # Step 4: Fetch directions for optimized routes
    detailed_routes = get_route_details_for_optimized_path(optimized_routes['optimized_path'], gmaps_api_key)
    
    # Save detailed routes to a file
    directions_file = "detailed_routes.txt"
    with open(directions_file, 'w') as file:
        json.dump(detailed_routes, file, indent=2)

    # Step 5: Generate itinerary using LLM
    itinerary = generate_itinerary_with_llm(directions_file)

    # for direction in directions:
    #     print(f"Origin: {direction['origin']}")
    #     print(f"Destination: {direction['destination']}")
    #     print(f"Distance: {direction['distance']}")
    #     print(f"Duration: {direction['duration']}")
    #     print("Steps:")
    #     for step in direction['steps']:
    #         print(step['html_instructions'])
    #     print("-" * 20)
    # # Step 5: Generate itinerary using LLM
    # itinerary = generate_itinerary_with_llm(directions)
    print("Generated Itinerary:", itinerary)
