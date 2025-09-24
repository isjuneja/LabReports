import os
import json
import tempfile
from datetime import datetime
from flask import Blueprint, render_template, request, flash, redirect, url_for, session, jsonify, send_file
from werkzeug.utils import secure_filename
import io

from app.lab_data_extractor import LabDataExtractor
from app.config import Config
from app.session_storage import ServerSideSessionStorage

main = Blueprint('main', __name__)

# Initialize the lab data extractor and session storage
lab_extractor = None
session_storage = None


def get_lab_extractor():
    """Get or create lab data extractor instance"""
    global lab_extractor
    if lab_extractor is None:
        lab_extractor = LabDataExtractor()
    return lab_extractor


def get_session_storage():
    """Get or create session storage instance"""
    global session_storage
    if session_storage is None:
        session_storage = ServerSideSessionStorage()
    return session_storage


def allowed_file(filename):
    """Check if file has allowed extension"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS


def allowed_file_type(mime_type):
    """Check if file MIME type is allowed"""
    return mime_type in Config.ALLOWED_IMAGE_TYPES or mime_type in Config.ALLOWED_PDF_TYPES


@main.route('/')
def index():
    """Main upload page"""
    return render_template('index.html')


@main.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload and analysis"""
    try:
        # Check if file was uploaded
        if 'file' not in request.files:
            flash('No file uploaded', 'error')
            return redirect(url_for('main.index'))
        
        file = request.files['file']
        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(url_for('main.index'))
        
        # Validate file
        if not allowed_file(file.filename):
            flash('File type not allowed. Please upload JPG, PNG, or PDF files only.', 'error')
            return redirect(url_for('main.index'))
        
        if not allowed_file_type(file.content_type):
            flash('Invalid file format detected.', 'error')
            return redirect(url_for('main.index'))
        
        # Get confidence threshold from form
        confidence_threshold = float(request.form.get('confidence', 0.7))
        
        # Read file content
        file_content = file.read()
        
        # Initialize extractor
        extractor = get_lab_extractor()
        
        # Process the file
        if file.content_type.startswith('image/'):
            results = extractor.extract_from_image(file_content, file.content_type)
        else:  # PDF
            results = extractor.extract_from_pdf(file_content)
        
        # Add processing metadata
        results['processing_info'] = {
            'filename': secure_filename(file.filename),
            'file_size': len(file_content),
            'content_type': file.content_type,
            'processed_at': datetime.now().isoformat(),
            'confidence_threshold': confidence_threshold
        }
        
        # Store results in secure server-side session
        storage = get_session_storage()
        session_data = {
            'analysis_results': results,
            'original_filename': file.filename
        }
        
        # Create or update session
        current_session_id = session.get('lab_session_id')
        if current_session_id and storage.get_session_data(current_session_id):
            storage.update_session_data(current_session_id, session_data)
        else:
            session_id = storage.create_session(session_data)
            session['lab_session_id'] = session_id
        
        flash('Analysis completed successfully!', 'success')
        return redirect(url_for('main.results'))
        
    except Exception as e:
        flash(f'Error processing file: {str(e)}', 'error')
        return redirect(url_for('main.index'))


@main.route('/results')
def results():
    """Display analysis results"""
    # Get results from secure server-side session
    session_id = session.get('lab_session_id')
    storage = get_session_storage()
    
    if not session_id:
        flash('No analysis results found. Please upload a file first.', 'warning')
        return redirect(url_for('main.index'))
    
    session_data = storage.get_session_data(session_id)
    if not session_data:
        flash('Session expired. Please upload a file again.', 'warning')
        return redirect(url_for('main.index'))
    
    results = session_data.get('analysis_results')
    original_filename = session_data.get('original_filename', 'unknown')
    
    if not results:
        flash('No analysis results found. Please upload a file first.', 'warning')
        return redirect(url_for('main.index'))
    
    # Get confidence threshold for filtering
    confidence_threshold = request.args.get('confidence', 0.7, type=float)
    
    # Filter tests by confidence
    lab_tests = results.get('lab_tests', [])
    filtered_tests = [
        test for test in lab_tests 
        if test.get('confidence', 1.0) >= confidence_threshold
    ]
    
    # Calculate statistics
    stats = {
        'total_tests': len(lab_tests),
        'filtered_tests': len(filtered_tests),
        'abnormal_tests': len([t for t in filtered_tests if t.get('status') in ['high', 'low', 'abnormal']]),
        'avg_confidence': sum(t.get('confidence', 0) for t in lab_tests) / len(lab_tests) if lab_tests else 0
    }
    
    return render_template('results.html', 
                         results=results, 
                         filtered_tests=filtered_tests,
                         original_filename=original_filename,
                         confidence_threshold=confidence_threshold,
                         stats=stats)


@main.route('/download/json')
def download_json():
    """Download analysis results as JSON"""
    # Get results from secure server-side session
    session_id = session.get('lab_session_id')
    storage = get_session_storage()
    
    if not session_id:
        flash('No analysis results to download', 'error')
        return redirect(url_for('main.index'))
    
    session_data = storage.get_session_data(session_id)
    if not session_data:
        flash('Session expired', 'error')
        return redirect(url_for('main.index'))
    
    results = session_data.get('analysis_results')
    original_filename = session_data.get('original_filename', 'analysis')
    
    # Create JSON content
    json_content = json.dumps(results, indent=2, ensure_ascii=False)
    
    # Create in-memory file
    buffer = io.BytesIO()
    buffer.write(json_content.encode('utf-8'))
    buffer.seek(0)
    
    # Generate filename
    base_name = os.path.splitext(original_filename)[0]
    filename = f"{base_name}_analysis.json"
    
    return send_file(
        buffer,
        as_attachment=True,
        download_name=filename,
        mimetype='application/json'
    )


@main.route('/download/csv')
def download_csv():
    """Download analysis results as CSV"""
    # Get results from secure server-side session
    session_id = session.get('lab_session_id')
    storage = get_session_storage()
    
    if not session_id:
        flash('No analysis results to download', 'error')
        return redirect(url_for('main.index'))
    
    session_data = storage.get_session_data(session_id)
    if not session_data:
        flash('Session expired', 'error')
        return redirect(url_for('main.index'))
    
    results = session_data.get('analysis_results')
    original_filename = session_data.get('original_filename', 'analysis')
    
    # Get confidence threshold for filtering
    confidence_threshold = request.args.get('confidence', 0.7, type=float)
    
    # Filter tests
    lab_tests = results.get('lab_tests', [])
    filtered_tests = [
        test for test in lab_tests 
        if test.get('confidence', 1.0) >= confidence_threshold
    ]
    
    # Create CSV content
    csv_lines = ["Test Name,Value,Unit,Reference Range,Status,Confidence"]
    for test in filtered_tests:
        line = f"{test.get('test_name', '')},{test.get('value', '')},{test.get('unit', '')},{test.get('reference_range', '')},{test.get('status', '')},{test.get('confidence', 1.0):.3f}"
        csv_lines.append(line)
    
    csv_content = "\n".join(csv_lines)
    
    # Create in-memory file
    buffer = io.BytesIO()
    buffer.write(csv_content.encode('utf-8'))
    buffer.seek(0)
    
    # Generate filename
    base_name = os.path.splitext(original_filename)[0]
    filename = f"{base_name}_analysis.csv"
    
    return send_file(
        buffer,
        as_attachment=True,
        download_name=filename,
        mimetype='text/csv'
    )


@main.route('/api/validate', methods=['POST'])
def validate_results():
    """API endpoint to validate analysis results"""
    # Get results from secure server-side session
    session_id = session.get('lab_session_id')
    storage = get_session_storage()
    
    if not session_id:
        return jsonify({'error': 'No session found'}), 400
    
    session_data = storage.get_session_data(session_id)
    if not session_data:
        return jsonify({'error': 'Session expired'}), 400
    
    results = session_data.get('analysis_results')
    
    if not results:
        return jsonify({'error': 'No analysis results found'}), 400
    
    extractor = get_lab_extractor()
    validation_report = extractor.validate_results(results)
    
    return jsonify(validation_report)


@main.route('/clear')
def clear_session():
    """Clear session data and redirect to home"""
    # Clear server-side session
    session_id = session.get('lab_session_id')
    if session_id:
        storage = get_session_storage()
        storage.delete_session(session_id)
    
    session.clear()
    flash('Session cleared successfully', 'info')
    return redirect(url_for('main.index'))