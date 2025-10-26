import os
import json
import subprocess
import markdown
from flask import Flask, render_template, request, redirect, url_for, flash
from werkzeug.utils import secure_filename
from anthropic import Anthropic
from openai import OpenAI

app = Flask(__name__)
app.secret_key = os.urandom(24)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 25 * 1024 * 1024  # 25MB max file size
app.config['ALLOWED_EXTENSIONS'] = {'mp3', 'mp4', 'mpeg', 'mpga', 'm4a', 'wav', 'webm'}

# Global variables for API clients
anthropic_client = None
openai_client = None


def decrypt_ejson():
    """Decrypt secrets.ejson and return the secrets as a dictionary."""
    try:
        result = subprocess.run(
            ['ejson', 'decrypt', 'secrets.ejson'],
            capture_output=True,
            text=True,
            check=True
        )
        return json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"Error decrypting ejson: {e}")
        print(f"stderr: {e.stderr}")
        raise
    except FileNotFoundError:
        raise Exception("ejson command not found. Please install ejson: brew install ejson")
    except json.JSONDecodeError as e:
        raise Exception(f"Error parsing decrypted JSON: {e}")


def initialize_api_clients():
    """Initialize API clients with decrypted secrets."""
    global anthropic_client, openai_client

    secrets = decrypt_ejson()

    anthropic_api_key = secrets.get('ANTHROPIC_API_KEY')
    openai_api_key = secrets.get('OPENAI_API_KEY')

    if not anthropic_api_key:
        raise Exception("ANTHROPIC_API_KEY not found in secrets.ejson")
    if not openai_api_key:
        raise Exception("OPENAI_API_KEY not found in secrets.ejson")

    anthropic_client = Anthropic(api_key=anthropic_api_key)
    openai_client = OpenAI(api_key=openai_api_key)

    print("API clients initialized successfully")


def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


def transcribe_audio(audio_path):
    """Transcribe audio file using OpenAI Whisper API."""
    try:
        with open(audio_path, 'rb') as audio_file:
            transcript = openai_client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                response_format="text"
            )
        return transcript
    except Exception as e:
        raise Exception(f"Transcription failed: {str(e)}")


def get_analysis_prompt(category, role=None):
    """Get the appropriate analysis prompt based on category."""

    if category == "Work":
        role_context = f" from the perspective of a {role}" if role else ""
        return f"""You are analyzing a work-related voice note{role_context}. Provide a comprehensive analysis using proper markdown formatting.

Structure your response as follows:

## Structured Thoughts
Organize the key ideas and concepts in a clear, logical structure. Use bullet points, numbered lists, or subheadings as needed.

## Critical Feedback
Provide constructive criticism. Identify potential issues, gaps in reasoning, or areas that need more consideration. Use **bold** for key points.

## Probing Questions
Ask 3-5 thought-provoking questions that challenge assumptions and deepen understanding. Number each question.

Be direct, insightful, and don't shy away from pointing out flaws or weaknesses in thinking. Use markdown formatting throughout (headings, bold, lists, etc.)."""

    elif category == "Personal":
        return """You are analyzing a personal voice note. Provide a thoughtful analysis using proper markdown formatting.

Structure your response as follows:

## Structured Thoughts
Organize the key themes, emotions, and ideas expressed. Use bullet points or numbered lists to present insights clearly.

## Critical Feedback
Offer honest, compassionate feedback about patterns, blind spots, or areas for personal growth. Use **bold** for important insights.

## Probing Questions
Ask 3-5 reflective questions that encourage deeper self-awareness and clarity. Number each question.

Be empathetic yet honest, supportive yet challenging. Use markdown formatting throughout (headings, bold, lists, etc.)."""

    else:  # Curiosity
        return """You are analyzing a curiosity-driven voice note about ideas, questions, or explorations. Provide a comprehensive analysis using proper markdown formatting.

Structure your response as follows:

## Structured Thoughts
Organize the concepts, questions, and connections made. Use bullet points, numbered lists, or subheadings to map out ideas.

## Critical Feedback
Evaluate the logical coherence, identify interesting angles not yet explored, suggest frameworks or concepts that might be relevant. Use **bold** for key insights.

## Probing Questions
Ask 3-5 questions that expand thinking in new directions or reveal deeper layers of inquiry. Number each question.

Be intellectually curious, connect ideas across domains, and push thinking further. Use markdown formatting throughout (headings, bold, lists, etc.)."""


def analyze_with_claude(text, category, role=None, additional_context=None):
    """Analyze text using Claude API with category-specific prompts."""

    system_prompt = get_analysis_prompt(category, role)

    user_message = f"Voice note content:\n\n{text}"
    if additional_context:
        user_message += f"\n\nAdditional context:\n{additional_context}"

    try:
        message = anthropic_client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=2048,
            system=system_prompt,
            messages=[
                {"role": "user", "content": user_message}
            ]
        )
        return message.content[0].text
    except Exception as e:
        raise Exception(f"Claude API analysis failed: {str(e)}")


@app.route('/')
def index():
    """Render the main upload page."""
    return render_template('index.html')


@app.route('/analyze', methods=['POST'])
def analyze():
    """Handle file upload or text input and perform analysis."""

    # Get form data
    category = request.form.get('category')
    role = request.form.get('role', '').strip()
    additional_context = request.form.get('context', '').strip()
    text_input = request.form.get('text_input', '').strip()

    if not category:
        flash('Please select a category', 'error')
        return redirect(url_for('index'))

    transcript = None

    # Check if user provided text directly
    if text_input:
        transcript = text_input
    # Otherwise, check for audio file
    elif 'audio_file' in request.files:
        file = request.files['audio_file']
        if file.filename == '':
            flash('Please upload an audio file or paste text', 'error')
            return redirect(url_for('index'))

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)

            try:
                # Transcribe audio
                transcript = transcribe_audio(filepath)
            except Exception as e:
                flash(f'Transcription error: {str(e)}', 'error')
                return redirect(url_for('index'))
            finally:
                # Clean up uploaded file
                if os.path.exists(filepath):
                    os.remove(filepath)
        else:
            flash('Invalid file type. Allowed types: mp3, mp4, mpeg, mpga, m4a, wav, webm', 'error')
            return redirect(url_for('index'))
    else:
        flash('Please upload an audio file or paste text', 'error')
        return redirect(url_for('index'))

    # Analyze with Claude
    try:
        analysis_markdown = analyze_with_claude(
            transcript,
            category,
            role if category == "Work" else None,
            additional_context if additional_context else None
        )
        # Convert markdown to HTML
        analysis_html = markdown.markdown(analysis_markdown, extensions=['extra', 'nl2br'])
    except Exception as e:
        flash(f'Analysis error: {str(e)}', 'error')
        return redirect(url_for('index'))

    return render_template('results.html',
                         transcript=transcript,
                         analysis=analysis_html,
                         category=category,
                         role=role,
                         context=additional_context)


if __name__ == '__main__':
    # Initialize API clients on startup
    try:
        initialize_api_clients()
    except Exception as e:
        print(f"Failed to initialize API clients: {e}")
        print("Please ensure secrets.ejson is properly configured and ejson is installed")
        exit(1)

    # Create uploads directory if it doesn't exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # Run the app
    app.run(debug=True, port=5000)
