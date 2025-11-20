# Flask web server for detecting laundry on a washing line using local (Ollama) AI vision
#Why?  Because I can.
from flask import Flask, jsonify
import requests
import base64
import json
import time
import os
from datetime import datetime

# Initialize Flask application
app = Flask(__name__)

# =============================================================================
# CONFIGURATION
# =============================================================================


# URL to fetch a CCTV camera snapshot (e.g. Frigate)
# Example: "http://YOUR_FRIGATE_IP:PORT/api/YourCam/latest.jpg"
SNAPSHOT_URL = "SNAPSHOT_URL_PLACEHOLDER"


# Ollama API endpoint
# Example: "http://YOUR_OLLAMA_SERVER_IP:11434/api/generate"
OLLAMA_URL = "OLLAMA_URL_PLACEHOLDER"

# AI vision model to use for image analysis
# qwen2.5vl:7b is a 7-billion parameter vision-language model
# OLLAMA_MODEL = "llava:7b"
OLLAMA_MODEL = "qwen2.5vl:7b"

# The instruction prompt to send to the AI model
# This needs adapting your specific scenario, I had to tweak it a few times to get reliable results
PROMPT = (
    "You are given a photo of a garden with a washing line with multiple different coloured pegs attached. "
    "Does this image show any laundry, clothing, or fabric items hanging on the line? "
    "Ignore pegs, trees, shadows, ropes, and any objects that are not clearly laundry. "
    "Answer only 'yes' or 'no'."
)

# Number of times to check each snapshot
# Multiple checks help reduce false positives/negatives through voting
# Alhough more checks increase reliability, they also increase processing time and GPU load
CHECKS = 3

# Directory to save snapshots
SNAPSHOT_DIR = "snapshots"

# Ensure snapshot directory exists
os.makedirs(SNAPSHOT_DIR, exist_ok=True)


def check_laundry():
    #print(f"check_laundry() called at {datetime.now().isoformat()}", flush=True)
    """
    Main function that checks if laundry is hanging on the line.
    
    Process:
    1. Fetches camera snapshot
    2. Sends image to AI model the specified number of times as set in CHECKS variable
    3. Collects yes/no votes from each AI response
    4. Returns a majority decision -  yes/no
    
    Returns:
        tuple: (result_string, votes_dict)
            - result_string: "on" if laundry detected, "off" if not
            - votes_dict: {"yes": count, "no": count}
    """
    # Initialize vote counter
    votes = {"yes": 0, "no": 0}

    # Run multiple AI checks on the same snapshot for reliability
    for _ in range(CHECKS):
        # =================================================================
        # STEP 1: Fetch the camera snapshot
        # =================================================================
        resp = requests.get(SNAPSHOT_URL)
        resp.raise_for_status()  # Raise error if snapshot fetch fails
        image_bytes = resp.content
        
        # Save snapshot to disk (overwrite previous snapshot)
        snapshot_path = os.path.join(SNAPSHOT_DIR, "latest_snapshot.jpg")
        with open(snapshot_path, "wb") as f:
            f.write(image_bytes)
        # print(f"Saved snapshot to {snapshot_path}")
        
        # Convert image to base64 format (text representation of binary data)
        # This is required by Ollama's API for sending images
        image_b64 = base64.b64encode(image_bytes).decode("utf-8")

        # =================================================================
        # STEP 2: Send image and prompt to Ollama AI model
        # =================================================================
        payload = {
            "model": OLLAMA_MODEL,      # Which AI model to use
            "prompt": PROMPT,            # The question we're asking
            "images": [image_b64]        # The image to analyze (base64 encoded)
        }
        #print(f"POST to Ollama for check: {json.dumps(payload)[:200]}...", flush=True)
        r = requests.post(OLLAMA_URL, json=payload, timeout=60)
        r.raise_for_status()  # Raise error if API call fails

        # STEP 3: Parse the AI's response
        response_text = ""
        for line in r.text.strip().splitlines():
            try:
                data = json.loads(line)
                resp = data.get("response", "").strip()
                if resp:
                    #print(f"AI raw chunk: {resp}", flush=True)
                    response_text += resp + " "
            except json.JSONDecodeError:
                continue
        response_text = response_text.lower().strip()
        #print(f"AI response: {response_text}", flush=True)
        first_word = response_text.split()[0] if response_text else "no"
        # STEP 4: Record the vote
        if first_word == "yes":
            votes["yes"] += 1
        else:
            votes["no"] += 1
        # Small delay between requests to allow GPU memory cleanup
        if _ < CHECKS - 1:
            time.sleep(0.5)

    # =================================================================
    # STEP 5: Determine final result using majority voting
    # =================================================================
    # If more "yes" votes than "no", laundry is on the line
    result = "on" if votes["yes"] > votes["no"] else "off"
    
    # =================================================================
    # STEP 6: Clean up GPU memory
    # =================================================================
    # Unload the model from GPU memory by setting keep_alive to 0
    # This frees up resources for other processes
    cleanup_payload = {"model": OLLAMA_MODEL, "keep_alive": 0}
    #print(f"POST to Ollama for cleanup: {json.dumps(cleanup_payload)}", flush=True)
    try:
        resp = requests.post(OLLAMA_URL, json=cleanup_payload, timeout=5)
        print(f"Cleanup response: {resp.status_code} {resp.text}", flush=True)
    except Exception as e:
        #print(f"Cleanup POST failed: {e}", flush=True)
        pass  # Ignore errors when unloading - not critical if this fails
    
    return result, votes


# =============================================================================
# API ENDPOINTS
# =============================================================================

@app.route('/check', methods=['GET'])
def check():
    """
    Main API endpoint for laundry detection.

    Usage: GET http://your-server:5003/check

    Returns:
        HTTP 200: JSON object with keys:
            - "laundry_detected": "on" or "off" depending on whether laundry is detected
            - "votes": dictionary with counts, e.g. {"yes": 2, "no": 1}
        HTTP 500: JSON object with error details if something goes wrong
    """
    try:
        result, votes = check_laundry()
        return jsonify({
            "laundry_detected": result,
            "votes": votes
        }), 200
    except Exception as e:
        # Return error details if something goes wrong
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

# =============================================================================
# APPLICATION STARTUP
# =============================================================================

if __name__ == '__main__':
    # Start the Flask web server
    # host='0.0.0.0' makes it accessible from other devices on the network
    # port=5003 is the port number where the service will listen
    app.run(host='0.0.0.0', port=5003)
