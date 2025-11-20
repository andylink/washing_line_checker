# Is My Laundry Safe

A Flask web service that uses AI vision (via Ollama) to detect if laundry is hanging on a washing line from a camera snapshot.

## Features

- Uses a local AI vision model (Ollama) to analyze images
- Multiple checks per snapshot for robust voting
- Simple REST API for integration

## Requirements

- Python 3.8+
- [Ollama](https://ollama.com/) running locally with a vision model (e.g. `qwen2.5vl:7b` or `llava:7b`)
- A camera or snapshot URL (e.g. from Frigate, Home Assistant, or any IP camera with the facility)

## Installation

Clone the repository and install dependencies:

### (Recommended) Using a Virtual Environment

It is best practice to use a Python virtual environment to avoid dependency conflicts:

```bash
python3 -m venv venv
source venv/bin/activate
```

Then install dependencies:

```bash
git clone https://github.com/andylink/washing_line_checker.git
cd washing_line_checker
pip install -r requirements.txt
```

## Configuration

Edit `main.py` to set your camera snapshot URL and Ollama API endpoint:

```
# main.py
SNAPSHOT_URL = "http://<your-camera-ip>:<port>/api/<camera>/latest.jpg"
OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "qwen2.5vl:7b"  # or your preferred vision model
```

## Running the Service

### Development Mode

```bash
python main.py
```

The service will be available at `http://localhost:5003/check` by default.

### Production Mode (systemd example)

Create a systemd service file at `/etc/systemd/system/washing_line.service`:

```ini
[Unit]
Description=Washing Line Checker Service
After=network.target

[Service]
ExecStart=/usr/bin/python3 /path/to/washing_line_checker/main.py
WorkingDirectory=/path/to/washing_line_checker
Restart=always
User=youruser

[Install]
WantedBy=multi-user.target
```

Enable and start the service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now washing_line.service
```

Check service status:

```bash
sudo systemctl status washing_line.service
```

## API Usage

### Check Laundry

- **URL:** `http://localhost:5003/check`
- **Method:** `GET`
- **Response:**

```json
{
  "laundry_detected": "on",
  "votes": {
    "yes": 2,
    "no": 1
  }
}
```

## Example Usage

### Using curl

```bash
curl http://localhost:5003/check
```

## Notes

- The service expects your Ollama server to be running and accessible.
- The snapshot URL must return a valid image (JPEG recommended).
- Adjust the prompt or model in `main.py` for your specific scenario.
- Commented out print statements have been left to assist with debugging.
- For best results, run Ollama and this service on the same machine or fast local network.
