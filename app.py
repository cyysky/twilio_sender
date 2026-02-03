#!/usr/bin/env python3
"""
WhatsApp Messenger Web Application
Supports text, images, PDFs, and media files
"""

import os
import json
from flask import Flask, render_template, request, jsonify, flash, redirect, url_for, send_from_directory
from functools import wraps
from dotenv import load_dotenv
from twilio.rest import Client
from werkzeug.utils import secure_filename
import base64
import uuid

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.urandom(24)

PHONEBOOK_FILE = 'phonebook.json'
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'pdf', 'mp4', 'avi', 'mov', 'mp3', 'wav', 'ogg', 'webp'}

# Create uploads directory
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


class WhatsAppSender:
    def __init__(self):
        self.account_sid = os.getenv('TWILIO_ACCOUNT_SID')
        self.auth_token = os.getenv('TWILIO_AUTH_TOKEN')
        self.twilio_number = os.getenv('TWILIO_PHONE_NUMBER')

        if not all([self.account_sid, self.auth_token, self.twilio_number]):
            raise ValueError("Missing Twilio credentials in .env file")

        self.client = Client(self.account_sid, self.auth_token)

    def send_message(self, to_number, message, media_url=None):
        """Send WhatsApp message with optional media"""
        try:
            # Format number for WhatsApp
            if not to_number.startswith('whatsapp:'):
                to_number = f"whatsapp:{to_number}"

            from_number = f"whatsapp:{self.twilio_number}"

            message_params = {
                'from_': from_number,
                'body': message,
                'to': to_number
            }

            if media_url:
                message_params['media_url'] = media_url

            msg = self.client.messages.create(**message_params)
            return True, msg.sid
        except Exception as e:
            return False, str(e)


def load_phonebook():
    """Load contacts from phonebook.json"""
    if os.path.exists(PHONEBOOK_FILE):
        try:
            with open(PHONEBOOK_FILE, 'r') as f:
                data = json.load(f)
                return data.get('contacts', [])
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error loading phonebook: {e}")
            return []
    return []


def save_phonebook(contacts):
    """Save contacts to phonebook.json"""
    try:
        with open(PHONEBOOK_FILE, 'w') as f:
            json.dump({'contacts': contacts}, f, indent=2)
        return True
    except IOError as e:
        print(f"Error saving phonebook: {e}")
        return False


# Initialize sender
sender = None
try:
    sender = WhatsAppSender()
except ValueError as e:
    print(f"Error initializing WhatsApp sender: {e}")

# Authentication configuration
AUTH_USERNAME = os.getenv('AUTH_USERNAME', '')
AUTH_PASSWORD = os.getenv('AUTH_PASSWORD', '')


def check_auth(username, password):
    """Verify username and password against .env credentials"""
    if not AUTH_USERNAME or not AUTH_PASSWORD:
        return True  # No auth configured, allow all
    return username == AUTH_USERNAME and password == AUTH_PASSWORD


def requires_auth(f):
    """Decorator to require HTTP Basic Authentication"""
    @wraps(f)
    def decorated(*args, **kwargs):
        # Skip auth if not configured
        if not AUTH_USERNAME or not AUTH_PASSWORD:
            return f(*args, **kwargs)

        auth_header = request.headers.get('Authorization')

        if not auth_header:
            return authenticate()

        try:
            # Parse Basic Auth header
            auth_type, auth_string = auth_header.split(' ', 1)
            if auth_type.lower() != 'basic':
                return authenticate()

            decoded = base64.b64decode(auth_string).decode('utf-8')
            username, password = decoded.split(':', 1)

            if not check_auth(username, password):
                return authenticate()

            return f(*args, **kwargs)
        except Exception:
            return authenticate()

    return decorated


def authenticate():
    """Send 401 response with WWW-Authenticate header"""
    return jsonify({
        'success': False,
        'error': 'Authentication required'
    }), 401, {'WWW-Authenticate': 'Basic realm="WhatsApp Messenger"'}


@app.route('/')
@requires_auth
def index():
    """Main page - Send Message"""
    contacts = load_phonebook()
    return render_template('index.html', contacts=contacts)


def get_base_url():
    """Get the correct base URL for file uploads"""
    domain = os.getenv('DOMAIN', '')
    port = os.getenv('PORT', '12888')

    if domain:
        return f"https://{domain}:{port}"
    return request.host_url.rstrip('/')


@app.route('/upload', methods=['POST'])
@requires_auth
def upload_file():
    """Handle file upload and return public URL"""
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file provided'})

    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected'})

    if file and allowed_file(file.filename):
        # Generate unique filename
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"{uuid.uuid4().hex}.{ext}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        # Build the public URL using domain if configured
        base_url = get_base_url()
        file_url = f"{base_url}/uploads/{filename}"

        return jsonify({
            'success': True,
            'url': file_url,
            'filename': file.filename
        })

    return jsonify({'success': False, 'error': 'File type not allowed'})


@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """Serve uploaded files - publicly accessible for Twilio"""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


@app.route('/send', methods=['POST'])
@requires_auth
def send_message():
    """Handle sending WhatsApp message"""
    if not sender:
        return jsonify({'success': False, 'error': 'Twilio not configured properly'})

    to_number = request.form.get('phone', '').strip()
    message = request.form.get('message', '').strip()
    media_url = request.form.get('media_url', '').strip()

    if not to_number:
        return jsonify({'success': False, 'error': 'Phone number is required'})

    if not message and not media_url:
        return jsonify({'success': False, 'error': 'Message or media is required'})

    success, result = sender.send_message(to_number, message, media_url if media_url else None)

    if success:
        return jsonify({'success': True, 'message_sid': result})
    else:
        return jsonify({'success': False, 'error': result})


@app.route('/contacts')
@requires_auth
def contacts():
    """Phone book page"""
    contacts = load_phonebook()
    return render_template('contacts.html', contacts=contacts)


@app.route('/contacts/add', methods=['POST'])
@requires_auth
def add_contact():
    """Add new contact"""
    name = request.form.get('name', '').strip()
    phone = request.form.get('phone', '').strip()

    if not name or not phone:
        flash('Name and phone number are required', 'error')
        return redirect(url_for('contacts'))

    if not phone.startswith('+'):
        flash('Phone number must start with + and country code', 'error')
        return redirect(url_for('contacts'))

    contacts = load_phonebook()
    contacts.append({'name': name, 'phone': phone})

    if save_phonebook(contacts):
        flash(f'Contact "{name}" added successfully', 'success')
    else:
        flash('Failed to save contact', 'error')

    return redirect(url_for('contacts'))


@app.route('/contacts/delete/<int:index>', methods=['POST'])
@requires_auth
def delete_contact(index):
    """Delete contact"""
    contacts = load_phonebook()

    if 0 <= index < len(contacts):
        deleted = contacts.pop(index)
        if save_phonebook(contacts):
            flash(f'Contact "{deleted["name"]}" deleted successfully', 'success')
        else:
            flash('Failed to delete contact', 'error')
    else:
        flash('Contact not found', 'error')

    return redirect(url_for('contacts'))


@app.route('/api/contacts')
@requires_auth
def api_contacts():
    """API endpoint to get contacts as JSON"""
    contacts = load_phonebook()
    return jsonify(contacts)


if __name__ == '__main__':
    import ssl

    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', '12888'))
    domain = os.getenv('DOMAIN', '')
    ssl_cert = os.getenv('SSL_CERT', '')
    ssl_key = os.getenv('SSL_KEY', '')

    # Determine base URL for file uploads
    if domain:
        base_url = f"https://{domain}:{port}"
    else:
        base_url = f"https://{host}:{port}"

    print(f"Starting WhatsApp Messenger...")
    print(f"Server: https://{host}:{port}")
    if domain:
        print(f"Domain: https://{domain}:{port}")

    # Show auth status
    if AUTH_USERNAME and AUTH_PASSWORD:
        print(f"Authentication: Enabled (username: {AUTH_USERNAME})")
    else:
        print(f"Authentication: Disabled")
    print()

    # Check SSL files exist
    if ssl_cert and ssl_key and os.path.exists(ssl_cert) and os.path.exists(ssl_key):
        ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ssl_context.load_cert_chain(ssl_cert, ssl_key)
        print(f"SSL enabled with certificates")
    else:
        ssl_context = None
        if ssl_cert or ssl_key:
            print(f"Warning: SSL certificates not found, running without SSL")
        print(f"SSL disabled")

    app.run(
        debug=True,
        host=host,
        port=port,
        ssl_context=ssl_context
    )
