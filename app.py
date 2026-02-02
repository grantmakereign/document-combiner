"""
Document Combiner Web Application

A Flask-based web application that allows users to upload multiple documents
and combine them into a single PDF.
"""

import os
import uuid
import shutil
import tempfile
from pathlib import Path
from datetime import datetime, timedelta

from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    send_file,
    session
)
from werkzeug.utils import secure_filename

from utils.combiner import combine_documents_in_memory
from utils.converters import get_supported_extensions

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

# Configuration - use system temp directory for cloud compatibility
UPLOAD_FOLDER = Path(tempfile.gettempdir()) / 'document-combiner-uploads'
ALLOWED_EXTENSIONS = {ext.lstrip('.') for ext in get_supported_extensions()}
MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50 MB max total upload size

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# Ensure upload folder exists
UPLOAD_FOLDER.mkdir(exist_ok=True)


def allowed_file(filename: str) -> bool:
    """Check if the file has an allowed extension."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_session_folder() -> Path:
    """Get or create a session-specific upload folder."""
    if 'session_id' not in session:
        session['session_id'] = str(uuid.uuid4())

    session_folder = UPLOAD_FOLDER / session['session_id']
    session_folder.mkdir(exist_ok=True)
    return session_folder


def cleanup_old_sessions(max_age_hours: int = 24):
    """Remove session folders older than max_age_hours."""
    if not UPLOAD_FOLDER.exists():
        return

    cutoff_time = datetime.now() - timedelta(hours=max_age_hours)

    for folder in UPLOAD_FOLDER.iterdir():
        if folder.is_dir():
            try:
                folder_mtime = datetime.fromtimestamp(folder.stat().st_mtime)
                if folder_mtime < cutoff_time:
                    shutil.rmtree(folder)
            except Exception:
                pass  # Ignore errors during cleanup


@app.route('/')
def index():
    """Render the main page."""
    cleanup_old_sessions()
    return render_template('index.html', extensions=sorted(ALLOWED_EXTENSIONS))


@app.route('/upload', methods=['POST'])
def upload_files():
    """Handle file uploads."""
    if 'files' not in request.files:
        return jsonify({'error': 'No files provided'}), 400

    files = request.files.getlist('files')
    session_folder = get_session_folder()

    uploaded = []
    errors = []

    for file in files:
        if file.filename == '':
            continue

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            # Add unique prefix to avoid conflicts
            unique_filename = f"{uuid.uuid4().hex[:8]}_{filename}"
            file_path = session_folder / unique_filename

            file.save(file_path)
            uploaded.append({
                'id': unique_filename,
                'name': filename,
                'size': file_path.stat().st_size
            })
        else:
            errors.append(f"'{file.filename}' - unsupported file type")

    response = {'uploaded': uploaded}
    if errors:
        response['errors'] = errors

    return jsonify(response)


@app.route('/files', methods=['GET'])
def list_files():
    """List all uploaded files for the current session."""
    session_folder = get_session_folder()

    files = []
    for file_path in session_folder.iterdir():
        if file_path.is_file():
            # Extract original filename (remove unique prefix)
            parts = file_path.name.split('_', 1)
            original_name = parts[1] if len(parts) > 1 else file_path.name

            files.append({
                'id': file_path.name,
                'name': original_name,
                'size': file_path.stat().st_size
            })

    return jsonify({'files': files})


@app.route('/files/<file_id>', methods=['DELETE'])
def delete_file(file_id: str):
    """Delete a specific uploaded file."""
    session_folder = get_session_folder()
    file_path = session_folder / secure_filename(file_id)

    if file_path.exists() and file_path.is_file():
        file_path.unlink()
        return jsonify({'success': True})

    return jsonify({'error': 'File not found'}), 404


@app.route('/clear', methods=['DELETE'])
def clear_files():
    """Clear all uploaded files for the current session."""
    session_folder = get_session_folder()

    try:
        shutil.rmtree(session_folder)
        session_folder.mkdir(exist_ok=True)
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/combine', methods=['POST'])
def combine():
    """Combine uploaded documents into a single PDF."""
    data = request.get_json()

    if not data or 'file_ids' not in data:
        return jsonify({'error': 'No files specified'}), 400

    file_ids = data['file_ids']
    add_separators = data.get('add_separators', True)

    if not file_ids:
        return jsonify({'error': 'No files to combine'}), 400

    session_folder = get_session_folder()

    # Resolve file paths in the specified order
    file_paths = []
    for file_id in file_ids:
        file_path = session_folder / secure_filename(file_id)
        if file_path.exists() and file_path.is_file():
            file_paths.append(str(file_path))
        else:
            return jsonify({'error': f'File not found: {file_id}'}), 404

    try:
        pdf_buffer = combine_documents_in_memory(file_paths, add_separators)

        return send_file(
            pdf_buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name='combined_document.pdf'
        )
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        import traceback
        print(f"Combine error: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'error': f'Failed to combine documents: {str(e)}'}), 500


@app.route('/preview', methods=['POST'])
def preview():
    """Generate a preview of the combined document (returns text content)."""
    data = request.get_json()

    if not data or 'file_ids' not in data:
        return jsonify({'error': 'No files specified'}), 400

    file_ids = data['file_ids']

    if not file_ids:
        return jsonify({'error': 'No files to preview'}), 400

    session_folder = get_session_folder()

    from utils.converters import extract_text

    preview_texts = []
    for file_id in file_ids:
        file_path = session_folder / secure_filename(file_id)
        if file_path.exists() and file_path.is_file():
            try:
                text = extract_text(str(file_path))
                # Extract original filename
                parts = file_path.name.split('_', 1)
                original_name = parts[1] if len(parts) > 1 else file_path.name

                # Truncate long text for preview
                if len(text) > 2000:
                    text = text[:2000] + '...'

                preview_texts.append({
                    'name': original_name,
                    'text': text
                })
            except Exception as e:
                preview_texts.append({
                    'name': file_path.name,
                    'text': f'Error extracting text: {str(e)}'
                })

    return jsonify({'previews': preview_texts})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
