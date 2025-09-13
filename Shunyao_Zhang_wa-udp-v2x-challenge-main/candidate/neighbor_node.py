#Author: Shunyao Zhang
#Date: 9/13/2025
#This should be the only file you edit. You are free to look at other files for reference, but do not change them.
#Below are are two methods which you must implement: euclidean_dist_to_origin and nearest_neighbor as well as the main function beacon handling. 
#Helper Functions are allowed, but not required. You must not change the imports, the main function signature, or the return value of the main function.


"""
Neighbor Table

Listen on UDP 127.0.0.1:5005 for beacon messages:
  {"id":"veh_XXX","pos":[x,y],"speed":mps,"ts":epoch_ms}

Collect beacons for ~1 second starting from the *first* message.
Then print exactly ONE JSON line and exit:

{
  "topic": "/v2x/neighbor_summary",
  "count": <int>,
  "nearest": {"id": "...", "dist": <float>} OR null,
  "ts": <now_ms>
}

Constraints:
- Python 3 stdlib only.
- Ignore malformed messages; don’t crash.
- Do NOT listen to ticks (5006).
"""

import socket, json, time, math, sys
from typing import Dict, Any, Optional, Tuple

HOST = "127.0.0.1"
PORT_BEACON = 5005
COLLECT_WINDOW_MS = 1000  # ~1 second

def now_ms() -> int:
    return int(time.time() * 1000)

def euclidean_dist_to_origin(pos) -> float:
    # validate pos is [x,y] of numbers; compute distance
    if ( # Shunyao Zhang: I do a thorough data validation and then perform the calculation
        len(pos) != 2
        or not isinstance(pos, list)
        or not all(isinstance(number, (int, float)) for number in pos)
        or pos == [0, 0] # Shunyao: To account for edge case where a neighbor transmits position as 0, 0 which shouldn't be possible
    ):
        return float(math.inf)
    
    x, y = pos
    return float(math.hypot(x, y))

def nearest_neighbor(neighbors: Dict[str, Dict[str, Any]]) -> Optional[Tuple[str, float]]:
    # neighbors[id] -> {"pos":[x,y], "speed": float, "last_ts": int}
    # iterate neighbors, compute min distance, return (id, dist) or None
    nearest_neighbor_distance = math.inf # Shunyao Zhang: I'm initializing the return values to infinity and None to handle errors within the function without crashing
    nearest_neighbor = None
    
    for neighbor_id, neighbor_info in neighbors.items(): # Shunyao Zhang: I iterate through each vehicle id, compare with the recorded nearest vehicle's distance, and save the new distance if it is less
        neighbor_distance = euclidean_dist_to_origin(neighbor_info["pos"])

        if neighbor_distance < nearest_neighbor_distance:
            nearest_neighbor_distance = neighbor_distance
            nearest_neighbor = (neighbor_id, neighbor_distance)
        
    return nearest_neighbor

def main() -> int:
    neighbors: Dict[str, Dict[str, Any]] = {}
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((HOST, PORT_BEACON))
    sock.settimeout(1.5) 

    first_ts: Optional[int] = None
    try:
        while True:
            try:
                data, _ = sock.recvfrom(4096)
            except socket.timeout:
                break  

            try:
                msg = json.loads(data.decode("utf-8"))
            except json.JSONDecodeError:
                continue  
            
            # Expect: {"id": "...", "pos":[x,y], "speed": float, "ts": int}
            # validate required keys/types defensively
            # If valid:
            #   neighbors[msg["id"]] = {"pos": msg["pos"], "speed": msg["speed"], "last_ts": msg["ts"]}
            #hint: beacon handling, check each message and store in neighbors, try to cover edge cases
            # try to avoid changing anything in the main function outside this TODO block
            
            if ( # Shunyao Zhang: This is my defensive check for incoming messages. I try to be exhaustive. I think there is a repetitive check on whether the ["pos"] key is a list of numbers.
                len(msg) == 4
                and ("id" in msg and isinstance(msg["id"], str))
                and ("pos" in msg and isinstance(msg["pos"], list) and len(msg["pos"]) == 2 and all(isinstance(value, (int, float)) for value in msg["pos"]))
                and ("speed" in msg and isinstance(msg["speed"], float))
                and ("ts" in msg and isinstance(msg["ts"], int))
            ):
                neighbors[msg["id"]] = {"pos": msg["pos"], "speed": msg["speed"], "last_ts": msg["ts"]}
            #END of TODO block
            now = now_ms()
            if first_ts is None:
                first_ts = now
            # stop after ~1 second from first message
            if first_ts is not None and (now - first_ts) >= COLLECT_WINDOW_MS:
                break

    finally:
        sock.close()

    # Build summary
    nn = nearest_neighbor(neighbors)
    summary = {
        "topic": "/v2x/neighbor_summary",
        "count": len(neighbors),
        "nearest": None if nn is None else {"id": nn[0], "dist": nn[1]},
        "ts": now_ms(),
    }
    print(json.dumps(summary), flush=True)
    return 0

if __name__ == "__main__":
    sys.exit(main())
