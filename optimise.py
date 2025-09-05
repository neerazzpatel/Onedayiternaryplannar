import googlemaps
import json
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import SystemMessage

# Replace with your actual Google Maps API key
gmaps_api_key = ""

# Replace with your actual LLM API key
llm_api_key = ""

# Initialize Google Maps Client
gmaps = googlemaps.Client(key=gmaps_api_key)

# Initialize LLM
llm = ChatGroq(
    model_name="llama3-70b-8192",
    temperature=0.7,
    groq_api_key=llm_api_key
)

# Define origins and destinations
origins = ["40.714224,-73.961452", "34.052235,-118.243683"]  # New York, San Francisco
destinations = ["41.878113,-87.629799", "36.162664,-86.781602"]  # Chicago, Nashville

# Fetch distance matrix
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

# Extract routes from response
def extract_routes(distance_matrix_response):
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

# Optimize routes using LLM
def optimize_routes_with_llm(routes):
    system_message = SystemMessage(content=f"""
    You are an intelligent assistant. The user has provided the following routes:
    {json.dumps(routes, indent=2)}
    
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
    Ensure the response is concise and matches the provided format.
    """)
    response = llm.invoke([system_message])
    return json.loads(response.content)

# Main execution
if __name__ == "__main__":
    # Step 1: Fetch distance matrix
    distance_matrix_response = fetch_distance_matrix(origins, destinations)
    
    # Step 2: Extract route information
    routes = extract_routes(distance_matrix_response)
    
    # Step 3: Optimize routes using LLM
    optimized_routes = optimize_routes_with_llm(routes)
    
    # Step 4: Print the optimized routes
    print(json.dumps(optimized_routes, indent=2))
