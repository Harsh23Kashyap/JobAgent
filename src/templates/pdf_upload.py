"""
Web interface components for PDF upload and field editing
"""

PDF_UPLOAD_HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Resume PDF Upload</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 800px;
            margin: 0 auto;
            background: white;
            border-radius: 12px;
            box-shadow: 0 15px 35px rgba(0, 0, 0, 0.1);
            overflow: hidden;
        }

        .header {
            background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }

        .header h1 {
            font-size: 2rem;
            margin-bottom: 10px;
        }

        .header p {
            opacity: 0.9;
            font-size: 1.1rem;
        }

        .upload-section {
            padding: 40px;
        }

        .drag-drop-area {
            border: 2px dashed #d1d5db;
            border-radius: 8px;
            padding: 60px 20px;
            text-align: center;
            transition: all 0.3s ease;
            cursor: pointer;
            background: #f9fafb;
        }

        .drag-drop-area.dragover {
            border-color: #4f46e5;
            background: #eef2ff;
        }

        .drag-drop-area:hover {
            border-color: #6b7280;
            background: #f3f4f6;
        }

        .upload-icon {
            font-size: 3rem;
            margin-bottom: 20px;
            color: #6b7280;
        }

        .upload-text {
            font-size: 1.2rem;
            color: #374151;
            margin-bottom: 10px;
        }

        .upload-subtext {
            color: #6b7280;
            font-size: 0.9rem;
        }

        .file-input {
            display: none;
        }

        .upload-btn {
            background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
            color: white;
            padding: 12px 24px;
            border: none;
            border-radius: 6px;
            font-size: 1rem;
            cursor: pointer;
            margin-top: 20px;
            transition: transform 0.2s;
        }

        .upload-btn:hover {
            transform: translateY(-2px);
        }

        .progress-container {
            margin-top: 30px;
            display: none;
        }

        .progress-bar {
            width: 100%;
            height: 8px;
            background: #e5e7eb;
            border-radius: 4px;
            overflow: hidden;
        }

        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, #4f46e5, #7c3aed);
            width: 0%;
            transition: width 0.3s ease;
        }

        .progress-text {
            text-align: center;
            margin-top: 10px;
            color: #6b7280;
        }

        .results-section {
            display: none;
            padding: 0 40px 40px;
        }

        .section-title {
            font-size: 1.5rem;
            color: #374151;
            margin-bottom: 20px;
            border-bottom: 2px solid #e5e7eb;
            padding-bottom: 10px;
        }

        .field-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }

        .field-group {
            background: #f9fafb;
            padding: 20px;
            border-radius: 8px;
            border: 1px solid #e5e7eb;
        }

        .field-label {
            display: block;
            font-weight: 600;
            color: #374151;
            margin-bottom: 8px;
            text-transform: capitalize;
        }

        .field-input {
            width: 100%;
            padding: 10px;
            border: 1px solid #d1d5db;
            border-radius: 6px;
            font-size: 14px;
        }

        .field-textarea {
            width: 100%;
            padding: 10px;
            border: 1px solid #d1d5db;
            border-radius: 6px;
            font-size: 14px;
            resize: vertical;
            min-height: 80px;
        }

        .confidence-badge {
            display: inline-block;
            padding: 4px 8px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: 600;
            margin-left: 10px;
        }

        .confidence-high { background: #d1fae5; color: #065f46; }
        .confidence-medium { background: #fef3c7; color: #92400e; }
        .confidence-low { background: #fee2e2; color: #991b1b; }

        .suggestions-section {
            background: #fffbeb;
            border: 1px solid #fed7aa;
            border-radius: 8px;
            padding: 20px;
            margin: 20px 0;
        }

        .suggestion-item {
            margin: 8px 0;
            color: #92400e;
            font-size: 14px;
        }

        .action-buttons {
            display: flex;
            gap: 15px;
            justify-content: center;
            margin-top: 30px;
        }

        .btn {
            padding: 12px 24px;
            border: none;
            border-radius: 6px;
            font-size: 1rem;
            cursor: pointer;
            transition: all 0.2s;
        }

        .btn-primary {
            background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
            color: white;
        }

        .btn-secondary {
            background: #6b7280;
            color: white;
        }

        .btn:hover {
            transform: translateY(-2px);
        }

        .error-message {
            background: #fee2e2;
            border: 1px solid #fecaca;
            color: #991b1b;
            padding: 15px;
            border-radius: 8px;
            margin: 20px 0;
        }

        .success-message {
            background: #d1fae5;
            border: 1px solid #a7f3d0;
            color: #065f46;
            padding: 15px;
            border-radius: 8px;
            margin: 20px 0;
        }

        @media (max-width: 768px) {
            .field-grid {
                grid-template-columns: 1fr;
            }

            .action-buttons {
                flex-direction: column;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📄 Resume Parser</h1>
            <p>Upload your PDF resume for intelligent field extraction</p>
        </div>

        <div class="upload-section">
            <div class="drag-drop-area" id="dragDropArea">
                <div class="upload-icon">📁</div>
                <div class="upload-text">Drag and drop your PDF resume here</div>
                <div class="upload-subtext">or click to browse files (Max 50MB)</div>
                <input type="file" class="file-input" id="fileInput" accept=".pdf">
                <button class="upload-btn" onclick="document.getElementById('fileInput').click()">
                    Choose File
                </button>
            </div>

            <div class="progress-container" id="progressContainer">
                <div class="progress-bar">
                    <div class="progress-fill" id="progressFill"></div>
                </div>
                <div class="progress-text" id="progressText">Processing...</div>
            </div>

            <div id="errorMessage"></div>
            <div id="successMessage"></div>
        </div>

        <div class="results-section" id="resultsSection">
            <h2 class="section-title">📝 Extracted Information</h2>

            <div id="suggestionsSection"></div>

            <div class="field-grid" id="fieldsGrid">
                <!-- Fields will be populated dynamically -->
            </div>

            <div class="action-buttons">
                <button class="btn btn-primary" id="saveBtn">💾 Save Resume</button>
                <button class="btn btn-secondary" id="editBtn">✏️ Edit More</button>
                <button class="btn btn-secondary" id="newUploadBtn">🔄 Upload Another</button>
            </div>
        </div>
    </div>

    <script>
        let currentResumeId = null;
        let extractedData = null;

        // Drag and drop functionality
        const dragDropArea = document.getElementById('dragDropArea');
        const fileInput = document.getElementById('fileInput');
        const progressContainer = document.getElementById('progressContainer');
        const progressFill = document.getElementById('progressFill');
        const progressText = document.getElementById('progressText');
        const resultsSection = document.getElementById('resultsSection');

        dragDropArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            dragDropArea.classList.add('dragover');
        });

        dragDropArea.addEventListener('dragleave', (e) => {
            e.preventDefault();
            dragDropArea.classList.remove('dragover');
        });

        dragDropArea.addEventListener('drop', (e) => {
            e.preventDefault();
            dragDropArea.classList.remove('dragover');

            const files = e.dataTransfer.files;
            if (files.length > 0) {
                handleFile(files[0]);
            }
        });

        fileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                handleFile(e.target.files[0]);
            }
        });

        function handleFile(file) {
            if (!file.name.toLowerCase().endsWith('.pdf')) {
                showError('Please upload a PDF file.');
                return;
            }

            if (file.size > 50 * 1024 * 1024) { // 50MB
                showError('File size must be less than 50MB.');
                return;
            }

            uploadFile(file);
        }

        async function uploadFile(file) {
            const formData = new FormData();
            formData.append('file', file);
            formData.append('auto_save', 'false');

            showProgress(true);
            clearMessages();

            try {
                const response = await fetch('/api/v1/upload/resume/pdf', {
                    method: 'POST',
                    body: formData
                });

                if (!response.ok) {
                    const error = await response.json();
                    throw new Error(error.detail || 'Upload failed');
                }

                const result = await response.json();

                if (result.success) {
                    currentResumeId = result.resume_id;
                    extractedData = result.extracted_fields;

                    showSuccess(`Resume processed successfully! Processing time: ${result.processing_time.toFixed(2)}ms`);
                    displayResults(result);
                } else {
                    throw new Error('Processing failed');
                }

            } catch (error) {
                showError(`Error: ${error.message}`);
            } finally {
                showProgress(false);
            }
        }

        function showProgress(show) {
            progressContainer.style.display = show ? 'block' : 'none';

            if (show) {
                let progress = 0;
                const interval = setInterval(() => {
                    progress += Math.random() * 15;
                    if (progress >= 100) {
                        progress = 100;
                        clearInterval(interval);
                    }
                    progressFill.style.width = progress + '%';
                    progressText.textContent = progress < 100 ? 'Processing PDF...' : 'Extracting fields...';
                }, 200);
            }
        }

        function displayResults(result) {
            resultsSection.style.display = 'block';

            // Show suggestions if any
            if (result.suggestions && result.suggestions.length > 0) {
                const suggestionsHtml = `
                    <div class="suggestions-section">
                        <h3 style="margin-bottom: 10px;">💡 Suggestions for Improvement</h3>
                        ${result.suggestions.map(suggestion =>
                            `<div class="suggestion-item">• ${suggestion}</div>`
                        ).join('')}
                    </div>
                `;
                document.getElementById('suggestionsSection').innerHTML = suggestionsHtml;
            }

            // Display extracted fields
            const fieldsGrid = document.getElementById('fieldsGrid');
            fieldsGrid.innerHTML = '';

            const fields = result.extracted_fields;
            const confidenceScores = result.confidence_scores;

            Object.keys(fields).forEach(fieldName => {
                if (fieldName === 'metadata') return;

                const fieldValue = fields[fieldName];
                const confidence = confidenceScores[fieldName] || 0;

                const fieldGroup = createFieldElement(fieldName, fieldValue, confidence);
                fieldsGrid.appendChild(fieldGroup);
            });

            // Set up action buttons
            setupActionButtons();
        }

        function createFieldElement(fieldName, fieldValue, confidence) {
            const fieldGroup = document.createElement('div');
            fieldGroup.className = 'field-group';

            const confidenceClass = confidence >= 0.7 ? 'confidence-high' :
                                  confidence >= 0.4 ? 'confidence-medium' : 'confidence-low';

            const confidenceBadge = `<span class="confidence-badge ${confidenceClass}">${(confidence * 100).toFixed(0)}%</span>`;

            let inputElement;
            if (fieldName === 'skills' && Array.isArray(fieldValue)) {
                inputElement = `<input type="text" class="field-input" data-field="${fieldName}" value="${fieldValue.join(', ')}" placeholder="Enter skills separated by commas">`;
            } else if (fieldName === 'summary' || (typeof fieldValue === 'string' && fieldValue.length > 100)) {
                inputElement = `<textarea class="field-textarea" data-field="${fieldName}" placeholder="Enter ${fieldName}">${fieldValue || ''}</textarea>`;
            } else if (typeof fieldValue === 'object' && fieldValue !== null) {
                inputElement = `<textarea class="field-textarea" data-field="${fieldName}" placeholder="Enter ${fieldName}">${JSON.stringify(fieldValue, null, 2)}</textarea>`;
            } else {
                inputElement = `<input type="text" class="field-input" data-field="${fieldName}" value="${fieldValue || ''}" placeholder="Enter ${fieldName}">`;
            }

            fieldGroup.innerHTML = `
                <label class="field-label">
                    ${fieldName.replace('_', ' ')}
                    ${confidenceBadge}
                </label>
                ${inputElement}
            `;

            return fieldGroup;
        }

        function setupActionButtons() {
            document.getElementById('saveBtn').onclick = saveResume;
            document.getElementById('editBtn').onclick = () => {
                // Allow further editing - maybe switch to advanced mode
                showSuccess('Continue editing the fields above, then click Save when ready.');
            };
            document.getElementById('newUploadBtn').onclick = () => {
                location.reload();
            };
        }

        async function saveResume() {
            if (!currentResumeId) {
                showError('No resume data to save.');
                return;
            }

            // Collect updated field values
            const fieldUpdates = {};
            const fieldInputs = document.querySelectorAll('[data-field]');

            fieldInputs.forEach(input => {
                const fieldName = input.getAttribute('data-field');
                let fieldValue = input.value;

                // Special handling for skills array
                if (fieldName === 'skills' && fieldValue) {
                    fieldValue = fieldValue.split(',').map(skill => skill.trim()).filter(skill => skill);
                }

                // Try to parse JSON for complex fields
                if (fieldValue && (fieldValue.startsWith('{') || fieldValue.startsWith('['))) {
                    try {
                        fieldValue = JSON.parse(fieldValue);
                    } catch (e) {
                        // Keep as string if not valid JSON
                    }
                }

                fieldUpdates[fieldName] = fieldValue;
            });

            try {
                const response = await fetch('/api/v1/upload/resume/update-fields', {
                    method: 'PUT',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        resume_id: currentResumeId,
                        field_updates: fieldUpdates,
                        save_to_profile: true
                    })
                });

                if (!response.ok) {
                    const error = await response.json();
                    throw new Error(error.detail || 'Save failed');
                }

                const result = await response.json();

                if (result.success) {
                    showSuccess(`Resume saved successfully! Resume ID: ${result.resume_id}`);

                    // Update save button
                    const saveBtn = document.getElementById('saveBtn');
                    saveBtn.textContent = '✅ Saved';
                    saveBtn.disabled = true;
                    saveBtn.style.background = '#10b981';
                } else {
                    throw new Error('Save failed');
                }

            } catch (error) {
                showError(`Error saving resume: ${error.message}`);
            }
        }

        function showError(message) {
            const errorDiv = document.getElementById('errorMessage');
            errorDiv.innerHTML = `<div class="error-message">${message}</div>`;
            document.getElementById('successMessage').innerHTML = '';
        }

        function showSuccess(message) {
            const successDiv = document.getElementById('successMessage');
            successDiv.innerHTML = `<div class="success-message">${message}</div>`;
            document.getElementById('errorMessage').innerHTML = '';
        }

        function clearMessages() {
            document.getElementById('errorMessage').innerHTML = '';
            document.getElementById('successMessage').innerHTML = '';
        }
    </script>
</body>
</html>
'''