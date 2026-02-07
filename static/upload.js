// Upload Management JavaScript

// Load rubrics for selection
async function loadRubricsForSelect() {
    const select = document.getElementById('rubric-select');
    
    try {
        const response = await fetch('/api/v1/rubrics');
        const rubrics = await response.json();
        
        select.innerHTML = '<option value="">-- Select a rubric --</option>';
        rubrics.forEach(rubric => {
            const option = document.createElement('option');
            option.value = rubric.id;
            option.textContent = rubric.name;
            select.appendChild(option);
        });
    } catch (error) {
        showMessage(`Error loading rubrics: ${error.message}`, 'error');
    }
}

// Handle file selection
document.getElementById('file-upload').addEventListener('change', (e) => {
    const file = e.target.files[0];
    const fileNameEl = document.getElementById('file-name');
    
    if (file) {
        fileNameEl.textContent = `Selected: ${file.name}`;
    } else {
        fileNameEl.textContent = '';
    }
});

// Submit upload form
document.getElementById('uploadForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const statusDiv = document.getElementById('processing-status');
    const progressFill = document.getElementById('progress-fill');
    
    // Validate rubric selection
    if (!formData.get('rubric_id')) {
        showMessage('Please select a rubric', 'error');
        return;
    }
    
    // Validate file selection
    if (!formData.get('file') || formData.get('file').size === 0) {
        showMessage('Please select a file to upload', 'error');
        return;
    }
    
    // Show processing status
    statusDiv.style.display = 'block';
    updateStatus('upload', 'processing');
    progressFill.style.width = '10%';
    
    try {
        // Upload file
        const response = await fetch('/api/v1/answer-sheets/upload', {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            const contentType = response.headers.get('content-type');
            if (contentType && contentType.includes('application/json')) {
                const error = await response.json();
                throw new Error(error.detail || 'Upload failed');
            } else {
                throw new Error(`Upload failed with status: ${response.status}`);
            }
        }
        
        const result = await response.json();
        updateStatus('upload', 'completed');
        progressFill.style.width = '25%';
        
        showMessage('File uploaded successfully! Processing started...', 'success');
        
        // Start processing and poll for status
        await pollProcessingStatus(result.id);
        
    } catch (error) {
        console.error('Upload error:', error);
        updateStatus('upload', 'failed');
        showMessage(`Error: ${error.message}`, 'error');
        progressFill.style.width = '0%';
    }
});

// Poll processing status
async function pollProcessingStatus(answerSheetId) {
    const progressFill = document.getElementById('progress-fill');
    let attempts = 0;
    const maxAttempts = 60; // 5 minutes max
    
    const interval = setInterval(async () => {
        attempts++;
        
        try {
            const response = await fetch(`/api/v1/answer-sheets/${answerSheetId}/status`);
            const status = await response.json();
            
            // Update status indicators
            if (status.ocr_status === 'completed') {
                updateStatus('ocr', 'completed');
                progressFill.style.width = '50%';
            } else if (status.ocr_status === 'processing') {
                updateStatus('ocr', 'processing');
            } else if (status.ocr_status === 'failed') {
                updateStatus('ocr', 'failed');
                clearInterval(interval);
                const errorMsg = status.error_message || 'OCR processing failed';
                showMessage(errorMsg, 'error');
                return;
            }
            
            if (status.segmentation_status === 'completed') {
                updateStatus('segmentation', 'completed');
                progressFill.style.width = '75%';
            } else if (status.segmentation_status === 'processing') {
                updateStatus('segmentation', 'processing');
            }
            
            if (status.evaluation_status === 'completed') {
                updateStatus('evaluation', 'completed');
                progressFill.style.width = '100%';
                clearInterval(interval);
                showMessage('Processing completed successfully!', 'success');
                loadRecentUploads();
                
                // Redirect to results after 2 seconds
                setTimeout(() => {
                    window.location.href = `/results?id=${answerSheetId}`;
                }, 2000);
            } else if (status.evaluation_status === 'processing') {
                updateStatus('evaluation', 'processing');
            } else if (status.evaluation_status === 'failed') {
                updateStatus('evaluation', 'failed');
                clearInterval(interval);
                const errorMsg = status.error_message || 'Evaluation failed';
                showMessage(errorMsg, 'error');
                return;
            }
            
            // Check overall status for failures
            if (status.status === 'failed' && !status.error_message) {
                clearInterval(interval);
                const errorMsg = status.error_message || 'Processing failed. Please try again.';
                showMessage(errorMsg, 'error');
                return;
            }
            
            if (attempts >= maxAttempts) {
                clearInterval(interval);
                showMessage('Processing timeout - please check results later', 'warning');
            }
        } catch (error) {
            clearInterval(interval);
            showMessage(`Error checking status: ${error.message}`, 'error');
        }
    }, 5000); // Poll every 5 seconds
}

// Update status indicator
function updateStatus(stage, status) {
    const statusEl = document.getElementById(`status-${stage}`);
    statusEl.textContent = status.charAt(0).toUpperCase() + status.slice(1);
    statusEl.className = `status-value ${status}`;
}

// Load recent uploads
async function loadRecentUploads() {
    const list = document.getElementById('uploads-list');
    list.innerHTML = '<p class="loading">Loading recent uploads...</p>';
    
    try {
        const response = await fetch('/api/v1/answer-sheets?limit=10');
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const uploads = await response.json();
        
        if (uploads.length === 0) {
            list.innerHTML = '<p class="loading">No uploads yet</p>';
            return;
        }
        
        list.innerHTML = '';
        uploads.forEach(upload => {
            const item = document.createElement('div');
            item.className = 'upload-item';
            item.innerHTML = `
                <div class="upload-info">
                    <h4>Student: ${upload.student_id || 'Unknown'}</h4>
                    <p class="upload-meta">Uploaded: ${upload.created_at ? new Date(upload.created_at).toLocaleString() : 'N/A'}</p>
                    <p class="upload-meta">Status: ${upload.status || 'Unknown'}</p>
                </div>
                <div class="upload-actions">
                    <button class="btn btn-primary" onclick="viewResults('${upload.id}')">View Results</button>
                </div>
            `;
            list.appendChild(item);
        });
    } catch (error) {
        console.error('Error loading uploads:', error);
        list.innerHTML = '<p class="loading">Error loading uploads. Please try again.</p>';
        showMessage(`Error: ${error.message}`, 'error');
    }
}

// View results
function viewResults(uploadId) {
    window.location.href = `/results?id=${uploadId}`;
}

// Show message
function showMessage(text, type) {
    const container = document.getElementById('message-container');
    const message = document.createElement('div');
    message.className = `message ${type}`;
    message.textContent = text;
    container.appendChild(message);
    
    setTimeout(() => {
        message.remove();
    }, 5000);
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    loadRubricsForSelect();
    loadRecentUploads();
});
