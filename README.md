# Claude Setup Token Web App

A web interface for running `claude setup-token` and capturing the API key through OAuth authentication.

## Features

- 🌐 Web-based interface for Claude CLI token setup
- 🔐 OAuth authentication flow with modal UI
- 📡 Real-time output streaming via WebSocket
- 🔑 Automatic API key extraction
- 📋 Copy-to-clipboard functionality

## Tech Stack

- **Backend**: Flask + Flask-SocketIO
- **Frontend**: HTML/CSS/JavaScript with Socket.io client
- **Process Management**: PTY (pseudo-terminal) for interactive CLI

## Prerequisites

- Python 3.8+
- Claude CLI installed (`npm install -g @anthropic-ai/claude-code`)

## Installation

```bash
# Clone the repository
git clone https://github.com/innovatehub/claude-setup-web.git
cd claude-setup-web

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the app
python app.py
```

## Usage

1. Open `http://localhost:5021` in your browser
2. Click **Start Setup**
3. A modal will appear with an OAuth URL
4. Click **Login with Claude** to open the OAuth page
5. Complete authentication in the new tab
6. Paste the token and submit
7. Your API key will be displayed!

## Configuration

The app runs on port 5021 by default. You can change this in `app.py`:

```python
socketio.run(app, host='0.0.0.0', port=5021)
```

## Production Deployment

For production, use a proper WSGI server like Gunicorn:

```bash
pip install gunicorn
gunicorn --worker-class eventlet -w 1 --bind 0.0.0.0:5021 app:app
```

### Nginx Configuration

```nginx
server {
    listen 443 ssl;
    server_name claude-setup.yourdomain.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location / {
        proxy_pass http://127.0.0.1:5021;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}
```

## License

MIT License

## Author

InnovateHub Team
