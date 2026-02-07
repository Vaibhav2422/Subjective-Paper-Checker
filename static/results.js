// Results Management JavaScript

// Load results
async function loadResults() {
    const list = document.getElementById('results-list');
    const studentFilter = document.getElementById('filter-student').value;
    
    list.innerHTML = '<p class="loading">Loading results...</p>';
    
    try {
        let url = '/api/v1/results';
        if (studentFilter) {
            url += `?student_id=${encodeURIComponent(studentFilter)}`;
        }
        
        const response = await fetch(url);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const results = await response.json();
        
        if (results.length === 0) {
            list.innerHTML = '<p class="loading">No results found</p>';
            return;
        }
        
        list.innerHTML = '';
        results.forEach(result => {
            const item = document.createElement('div');
            item.className = 'result-item';
            item.onclick = () => viewResultDetail(result.id);
            
            const percentage = result.max_marks > 0 ? ((result.total_marks / result.max_marks) * 100).toFixed(1) : 0;
            
            item.innerHTML = `
                <div class="result-header">
                    <div>
                        <h3>Student: ${result.student_id || 'Unknown'}</h3>
                        <p class="upload-meta">Evaluated: ${result.evaluation_time ? new Date(result.evaluation_time).toLocaleString() : 'N/A'}</p>
                    </div>
                    <div class="result-score">
                        ${result.total_marks} / ${result.max_marks}
                        <span style="font-size: 0.8em; color: var(--text-secondary);">(${percentage}%)</span>
                    </div>
                </div>
                <p class="upload-meta">Rubric: ${result.rubric_name || 'N/A'}</p>
            `;
            list.appendChild(item);
        });
    } catch (error) {
        console.error('Error loading results:', error);
        list.innerHTML = '<p class="loading">Error loading results. Please try again.</p>';
        showMessage(`Error: ${error.message}`, 'error');
    }
}

// View result detail
async function viewResultDetail(resultId) {
    const modal = document.getElementById('result-detail-modal');
    const content = document.getElementById('result-detail-content');
    
    content.innerHTML = '<p class="loading">Loading details...</p>';
    modal.style.display = 'flex';
    
    try {
        const response = await fetch(`/api/v1/results/${resultId}`);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const result = await response.json();
        
        let html = `
            <h2>Evaluation Results - ${result.student_id || 'Unknown'}</h2>
            <div class="result-summary">
                <p><strong>Total Score:</strong> ${result.total_marks} / ${result.max_marks}</p>
                <p><strong>Percentage:</strong> ${result.max_marks > 0 ? ((result.total_marks / result.max_marks) * 100).toFixed(1) : 0}%</p>
                <p><strong>Evaluated:</strong> ${result.created_at ? new Date(result.created_at).toLocaleString() : 'N/A'}</p>
            </div>
            <hr style="border-color: var(--border); margin: 2rem 0;">
        `;
        
        // Question results
        if (result.question_evaluations && result.question_evaluations.length > 0) {
            result.question_evaluations.forEach(qe => {
                html += `
                    <div class="question-result" style="margin-bottom: 2rem; padding: 1rem; background-color: var(--bg-tertiary); border-radius: 6px;">
                        <h3>Question ${qe.question_number || 'N/A'}</h3>
                        <p><strong>Question:</strong> ${qe.question_text || 'N/A'}</p>
                        <p><strong>Marks:</strong> ${qe.marks_awarded} / ${qe.max_marks || 0}</p>
                        ${qe.manual_override ? '<p style="color: var(--warning);">⚠️ Manually adjusted</p>' : ''}
                        
                        <div style="margin-top: 1rem;">
                            <h4>Student Answer:</h4>
                            <p style="background-color: var(--bg-secondary); padding: 1rem; border-radius: 4px; white-space: pre-wrap;">${qe.student_answer || 'No answer provided'}</p>
                        </div>
                        
                        <div style="margin-top: 1rem;">
                            <h4>Explanation:</h4>
                            <p style="background-color: var(--bg-secondary); padding: 1rem; border-radius: 4px; white-space: pre-wrap;">${qe.explanation || 'No explanation available'}</p>
                        </div>
                        
                        <div style="margin-top: 1rem;">
                            <label for="override-${qe.id}">Manual Override (marks):</label>
                            <input type="number" id="override-${qe.id}" value="${qe.marks_awarded}" min="0" max="${qe.max_marks || 100}" style="width: 100px; margin-right: 1rem;">
                            <button class="btn btn-primary" onclick="saveOverride('${resultId}', '${qe.id}', ${qe.max_marks || 100})">Save Override</button>
                        </div>
                    </div>
                `;
            });
        } else {
            html += '<p>No question evaluations found.</p>';
        }
        
        content.innerHTML = html;
    } catch (error) {
        console.error('Error loading result details:', error);
        content.innerHTML = '<p class="loading">Error loading result details. Please try again.</p>';
        showMessage(`Error: ${error.message}`, 'error');
    }
}

// Close result detail modal
function closeResultDetail() {
    document.getElementById('result-detail-modal').style.display = 'none';
}

// Save manual override
async function saveOverride(evaluationId, questionEvaluationId, maxMarks) {
    const input = document.getElementById(`override-${questionEvaluationId}`);
    const newMarks = parseInt(input.value);
    
    if (isNaN(newMarks) || newMarks < 0 || newMarks > maxMarks) {
        showMessage(`Marks must be between 0 and ${maxMarks}`, 'error');
        return;
    }
    
    try {
        const response = await fetch(`/api/v1/results/${evaluationId}/override`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                question_evaluation_id: questionEvaluationId,
                new_marks: newMarks,
                explanation: `Manual override to ${newMarks} marks`
            })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to save override');
        }
        
        const result = await response.json();
        showMessage('Override saved successfully!', 'success');
        
        // Reload the detail view
        viewResultDetail(evaluationId);
    } catch (error) {
        console.error('Error saving override:', error);
        showMessage(`Error: ${error.message}`, 'error');
    }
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

// Check for specific result ID in URL
document.addEventListener('DOMContentLoaded', () => {
    const urlParams = new URLSearchParams(window.location.search);
    const resultId = urlParams.get('id');
    
    if (resultId) {
        viewResultDetail(resultId);
    } else {
        loadResults();
    }
});
