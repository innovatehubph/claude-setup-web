#!/usr/bin/env python3
"""
Claude Setup Token Web App
A web interface for running 'claude setup-token' and capturing the API key.
"""

import os
import pty
import select
import subprocess
import re
import threading
from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit

app = Flask(__name__)
app.config['SECRET_KEY'] = 'claude-setup-secret-key-2024'

# Use threading mode instead of eventlet (more stable with Python 3.13)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Store for active sessions
sessions = {}

def run_claude_setup(session_id):
    """Run claude setup-token and capture output."""
    try:
        # Create a pseudo-terminal
        master_fd, slave_fd = pty.openpty()
        
        # Start the claude process directly (no chroot needed on VPS)
        process = subprocess.Popen(
            ['claude', 'setup-token'],
            stdin=slave_fd,
            stdout=slave_fd,
            stderr=slave_fd,
            close_fds=True
        )
        
        os.close(slave_fd)
        sessions[session_id] = {
            'process': process,
            'master_fd': master_fd,
            'api_key': None,
            'oauth_url': None
        }
        
        socketio.emit('output', {'data': 'Starting claude setup-token...\n'})
        socketio.emit('status', {'state': 'running'})
        
        # Read output from the process
        output_buffer = b''
        while True:
            ready, _, _ = select.select([master_fd], [], [], 0.1)
            if ready:
                try:
                    data = os.read(master_fd, 4096)
                    if not data:
                        break
                    output_buffer += data
                    text = data.decode('utf-8', errors='replace')
                    socketio.emit('output', {'data': text})
                    
                    # Check for OAuth URL - look for any URL with claude or anthropic
                    url_match = re.search(r'https://[^\s"]+(?:claude|anthropic)[^\s"]*', text, re.IGNORECASE)
                    if url_match:
                        sessions[session_id]['oauth_url'] = url_match.group(0)
                        socketio.emit('oauth_url', {'url': url_match.group(0)})
                        socketio.emit('status', {'state': 'waiting_token'})
                    
                    # Check for API key
                    key_match = re.search(r'sk-ant-[a-zA-Z0-9_-]+', text)
                    if key_match:
                        sessions[session_id]['api_key'] = key_match.group(0)
                        socketio.emit('api_key', {'key': key_match.group(0)})
                        socketio.emit('status', {'state': 'completed'})
                except OSError:
                    break
            
            if process.poll() is not None:
                # Read any remaining output
                try:
                    while True:
                        data = os.read(master_fd, 4096)
                        if not data:
                            break
                        text = data.decode('utf-8', errors='replace')
                        socketio.emit('output', {'data': text})
                except:
                    pass
                break
        
        os.close(master_fd)
        socketio.emit('complete', {'status': 'finished'})
        
    except Exception as e:
        socketio.emit('output', {'data': f'Error: {str(e)}\n'})
        socketio.emit('error', {'message': str(e)})
        socketio.emit('status', {'state': 'error'})

@app.route('/')
def index():
    return render_template('index.html')

@socketio.on('connect')
def handle_connect():
    emit('output', {'data': 'Connected to Claude Setup service.\n'})
    emit('status', {'state': 'idle'})

# Listen for 'start' event (matches frontend)
@socketio.on('start')
def handle_start_setup():
    session_id = request.sid
    thread = threading.Thread(target=run_claude_setup, args=(session_id,))
    thread.daemon = True
    thread.start()
    emit('output', {'data': 'Initializing claude setup-token...\n'})

# Listen for 'submit_token' event (matches frontend)
@socketio.on('submit_token')
def handle_submit_token(data):
    """Handle input from user (like token paste)."""
    session_id = request.sid
    if session_id in sessions:
        master_fd = sessions[session_id].get('master_fd')
        if master_fd:
            try:
                token = data.get('token', '')
                os.write(master_fd, (token + '\n').encode())
                emit('output', {'data': f'Token submitted...\n'})
            except Exception as e:
                emit('error', {'message': f'Failed to submit token: {str(e)}'})
    else:
        emit('error', {'message': 'No active session found'})

@socketio.on('disconnect')
def handle_disconnect():
    session_id = request.sid
    if session_id in sessions:
        session = sessions.pop(session_id)
        if 'master_fd' in session:
            try:
                os.close(session['master_fd'])
            except:
                pass
        if 'process' in session:
            try:
                session['process'].terminate()
            except:
                pass

if __name__ == '__main__':
    print('Starting Claude Setup Web App on port 5021...')
    socketio.run(app, host='0.0.0.0', port=5021, debug=False, allow_unsafe_werkzeug=True)
