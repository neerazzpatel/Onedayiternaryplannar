import requests
import json

def get_directions(optimized_path, api_key):
  """
  Fetches directions for each leg of the optimized path using the Google Maps Directions API.

  Args:
    optimized_path: A list of dictionaries, where each dictionary represents a leg 
                     of the journey with keys: 'origin', 'destination', 'distance', 'duration'.
    api_key: Your Google Maps API key.

  Returns:
    A list of dictionaries, where each dictionary contains the directions for a leg 
    of the journey, including:
      - 'origin': The origin coordinates.
      - 'destination': The destination coordinates.
      - 'distance': The distance of the leg.
      - 'duration': The duration of the leg.
      - 'steps': A list of steps in the directions.
  """

  directions = []
  for leg in optimized_path:
    origin = leg['origin']
    destination = leg['destination']

    url = f"https://maps.googleapis.com/maps/api/directions/json?" \
          f"origin={origin}&destination={destination}&key={api_key}"

    response = requests.get(url)
    response_json = response.json()

    if response_json['status'] == 'OK':
      route = response_json['routes'][0]
      legs = route['legs']

      for leg in legs:
        directions.append({
            'origin': origin,
            'destination': destination,
            'distance': leg['distance']['text'],
            'duration': leg['duration']['text'],
            'steps': leg['steps']
        })
    else:
      print(f"Error fetching directions for {origin} to {destination}: {response_json['status']}")

  return directions

# Example Usage
optimized_path = [
    {
        "origin": "34.052235,-118.243683",
        "destination": "36.162664,-86.781602",
        "distance": "3,226 km",
        "duration": "1 day 5 hours"
    },
    {
        "origin": "36.162664,-86.781602",
        "destination": "40.714224,-73.961452",
        "distance": "1,442 km",
        "duration": "13 hours 31 mins"
    }
]

# Replace with your actual API key
api_key = "" 

directions = get_directions(optimized_path, api_key)

# Print the directions (or use them as needed)
for direction in directions:
  print(f"Origin: {direction['origin']}")
  print(f"Destination: {direction['destination']}")
  print(f"Distance: {direction['distance']}")
  print(f"Duration: {direction['duration']}")
  print("Steps:")
  for step in direction['steps']:
    print(step['html_instructions'])
  print("-" * 20)