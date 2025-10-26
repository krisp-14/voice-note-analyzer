# Voice Note Analyzer

A Flask web application for transcribing and analyzing voice notes using OpenAI Whisper and Claude AI.

## Features

- **Audio Upload or Text Input**: Upload audio files or paste text directly
- **Multiple Categories**: Work, Personal, or Curiosity analysis modes
- **Role-Based Analysis**: For work notes, specify a role for perspective-based analysis
- **AI-Powered**:
  - Transcription using OpenAI Whisper API
  - Analysis using Claude AI with category-specific prompts
- **Secure**: Uses ejson for encrypted secret management (no .env files)

## Security: ejson Setup

This app uses **ejson** for encrypted secret management instead of .env files.

### Install ejson

```bash
# macOS
brew install ejson

# Linux
# Download from: https://github.com/Shopify/ejson/releases
```

### Configure Secrets

1. **Generate an ejson keypair** (if you haven't already):
   ```bash
   ejson keygen
   ```
   This outputs a public/private key pair. Save the private key securely.

2. **Create `secrets.ejson`** based on the example:
   ```bash
   cp secrets.ejson.example secrets.ejson
   ```

3. **Edit `secrets.ejson`** with your public key:
   ```json
   {
     "_public_key": "YOUR_PUBLIC_KEY_FROM_KEYGEN",
     "ANTHROPIC_API_KEY": "sk-ant-...",
     "OPENAI_API_KEY": "sk-..."
   }
   ```

4. **Encrypt the secrets**:
   ```bash
   ejson encrypt secrets.ejson
   ```
   This encrypts the values in place.

5. **Set the private key** as an environment variable:
   ```bash
   # Add to ~/.zshrc or ~/.bash_profile
   export EJSON_KEYDIR=/opt/ejson/keys

   # Or use default location
   mkdir -p /opt/ejson/keys
   echo "YOUR_PRIVATE_KEY" > /opt/ejson/keys/YOUR_PUBLIC_KEY
   ```

## Installation

### 1. Create Virtual Environment

```bash
cd voice-note-analyzer
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Secrets

Follow the ejson setup instructions above.

### 4. Run the Application

```bash
python app.py
```

The app will be available at `http://localhost:5000`

## Usage

1. **Choose Input Method**:
   - Upload an audio file (MP3, WAV, M4A, etc.), OR
   - Paste text directly

2. **Add Context** (Optional):
   - Provide additional context or specific questions

3. **Select Category**:
   - **Work**: Professional analysis with optional role perspective
   - **Personal**: Reflective, growth-oriented analysis
   - **Curiosity**: Intellectual exploration and idea expansion

4. **Analyze**:
   - Click "Analyze" to get:
     - Structured thoughts
     - Critical feedback
     - Probing questions

## Project Structure

```
voice-note-analyzer/
├── app.py                    # Main Flask application
├── requirements.txt          # Python dependencies
├── secrets.ejson.example     # Template for encrypted secrets
├── secrets.ejson            # Your encrypted secrets (git ignored)
├── templates/
│   ├── base.html            # Base template
│   ├── index.html           # Upload page
│   └── results.html         # Results page
├── static/
│   └── style.css            # Styling
└── uploads/                 # Temporary audio storage (auto-created)
```

## API Keys Required

- **Anthropic API Key**: Get from https://console.anthropic.com/
- **OpenAI API Key**: Get from https://platform.openai.com/

## Notes

- Maximum file size: 25MB
- Supported audio formats: MP3, MP4, MPEG, MPGA, M4A, WAV, WEBM
- Uploaded audio files are deleted after transcription
- Uses Claude Sonnet 4 for analysis
- Uses Whisper-1 for transcription

## Security Best Practices

- Never commit `secrets.ejson` with real API keys
- Never commit the ejson private key
- Keep your ejson private key secure (treat it like a password)
- Add `secrets.ejson` to `.gitignore`
