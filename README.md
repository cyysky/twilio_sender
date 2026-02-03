# WhatsApp Messenger Web App

A Flask web application to send WhatsApp messages with support for text, images, PDFs, and media files using Twilio.

## Features

- **Web Interface**: Modern, responsive web UI
- **Phone Book**: Manage contacts in a JSON file
- **Message Types**:
  - Text messages
  - Images (PNG, JPG, GIF, etc.)
  - PDF documents
  - Videos and audio files
- **Media Support**: Send media via public URL

## Setup

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Twilio credentials** in `.env` file:
   ```
   TWILIO_ACCOUNT_SID=your_account_sid
   TWILIO_AUTH_TOKEN=your_auth_token
   TWILIO_PHONE_NUMBER=your_twilio_whatsapp_number
   ```

3. **Set up WhatsApp Sandbox** (if using Twilio's sandbox):
   - Go to [Twilio Console](https://console.twilio.com/)
   - Navigate to Messaging > Try it out > Send a WhatsApp message
   - Join the sandbox by sending the join code from your phone

## Usage

### Setup SSL certificates (if using HTTPS):

Place your SSL certificate files in the `ssl/` directory:
```
ssl/
├── cert.pem    # Your SSL certificate
└── key.pem     # Your SSL private key
```

### Configure .env:

Edit `.env` with your settings:
```
DOMAIN=yourdomain.com
SSL_CERT=/path/to/cert.pem
SSL_KEY=/path/to/key.pem
PORT=12888
HOST=0.0.0.0

# Authentication (leave blank to disable)
AUTH_USERNAME=admin
AUTH_PASSWORD=your_secure_password
```

### Run the application:

**Option 1: Using the launcher script**
```bash
./run.sh
```

**Option 2: Direct Python**
```bash
python app.py
```

### Access the web app:

- Local: **https://localhost:12888**
- Domain: **https://sunmaggie.asuscomm.com:12888** (or your configured domain)

**Authentication:** If `AUTH_USERNAME` and `AUTH_PASSWORD` are set in `.env`, the browser will prompt for credentials before accessing the app.

Make sure to port forward 12888 in your router to access from outside.

### Sending Messages:

1. **Select Contact**: Choose from phone book or enter number manually
2. **Enter Message**: Type your text message
3. **Add Media** (optional): Paste a direct link to an image/PDF/media file
4. **Click Send**

### Managing Contacts:

1. Go to the "Phone Book" tab
2. **Add Contact**: Enter name and phone number (+country code)
3. **Delete Contact**: Click the delete button next to a contact

## Important Notes

### Media Files:
Twilio WhatsApp API requires media files to be hosted at publicly accessible URLs. For local files, you have these options:

1. **Use a public URL**: Upload your file to a public hosting service and paste the URL
2. **Use Twilio Assets**: Upload files to Twilio's asset hosting
3. **Use ngrok**: For testing, you can expose local files using ngrok
4. **Use the media_uploader.py script**: Uploads to temporary hosting

### Phone Number Format:
Always include the country code with `+`:
- ✅ `+1234567890` (US)
- ✅ `+447123456789` (UK)
- ❌ `1234567890` (missing country code)

### WhatsApp Sandbox:
If using Twilio's WhatsApp sandbox, recipients must:
1. Opt-in by sending the sandbox join code
2. Be added to your sandbox participants

## File Structure

```
.
├── .env                    # Twilio credentials
├── requirements.txt        # Python dependencies
├── phonebook.json         # Contact list storage
├── app.py                 # Flask application
├── run.sh                 # Launcher script
├── media_uploader.py      # Helper to upload local files
├── templates/
│   ├── base.html          # Base template
│   ├── index.html         # Send message page
│   └── contacts.html      # Phone book page
└── README.md              # This file
```

## Uploading Local Media Files

Use the helper script to get a temporary public URL for local files:

```bash
python media_uploader.py yourfile.jpg
```

This will upload the file and return a public URL you can paste into the web app.

## Troubleshooting

### "Authentication Error":
- Check your Account SID and Auth Token in `.env`
- Ensure credentials are correct and active

### "Message failed to send":
- Verify the recipient has opted into WhatsApp sandbox
- Check phone number format includes country code
- Ensure media URL is publicly accessible

### "Media not delivered":
- File must be publicly accessible
- Check that the URL is a direct link (not a redirect)
- Supported formats: JPEG, PNG, GIF, PDF, MP4, MP3

### "Port already in use":
- Change the port in `app.py`: `app.run(debug=True, host='0.0.0.0', port=5001)`
- Or kill the existing process: `pkill -f "python app.py"`

## Security Notes

- Never commit `.env` file with real credentials
- Keep your Auth Token secure
- Rotate tokens if accidentally exposed
- The Flask debug mode should be disabled in production

## License

MIT License
