// Rubrics Management JavaScript

let questionCount = 1;
let keyPointCounts = { 0: 1 };

// Show/hide create rubric form
function showCreateRubricForm() {
    document.getElementById('create-rubric-form').style.display = 'block';
}

function hideCreateRubricForm() {
    document.getElementById('create-rubric-form').style.display = 'none';
    document.getElementById('rubricForm').reset();
    
    // Reset form submit handler
    document.getElementById('rubricForm').onsubmit = null;
    
    // Reset question counter and container
    questionCount = 1;
    keyPointCounts = { 0: 1 };
    
    // Reset questions container to initial state
    const container = document.getElementById('questions-container');
    container.innerHTML = `
        <h3>Questions</h3>
        <div class="question-item" data-question-index="0">
            <div class="form-group">
                <label>Question Number:</label>
                <input type="number" name="question_number_0" value="1" required>
            </div>
            <div class="form-group">
                <label>Question Text:</label>
                <textarea name="question_text_0" rows="3" required></textarea>
            </div>
            <div class="form-group">
                <label>Maximum Marks:</label>
                <input type="number" name="max_marks_0" required>
            </div>
            <div class="form-group">
                <label>Model Answer:</label>
                <textarea name="model_answer_0" rows="4"></textarea>
            </div>
            
            <div class="key-points-container">
                <h4>Key Points</h4>
                <div class="key-point-item" data-keypoint-index="0">
                    <div class="form-group">
                        <label>Key Point Description:</label>
                        <textarea name="keypoint_desc_0_0" rows="2" required></textarea>
                    </div>
                    <div class="form-group">
                        <label>Marks:</label>
                        <input type="number" name="keypoint_marks_0_0" required>
                    </div>
                    <div class="form-group">
                        <label>Keywords (comma-separated):</label>
                        <input type="text" name="keypoint_keywords_0_0">
                    </div>
                </div>
                <button type="button" class="btn btn-secondary" onclick="addKeyPoint(0)">+ Add Key Point</button>
            </div>
        </div>
    `;
}

// Add new question
function addQuestion() {
    const container = document.getElementById('questions-container');
    const questionIndex = questionCount;
    keyPointCounts[questionIndex] = 1;
    
    const questionHTML = `
        <div class="question-item" data-question-index="${questionIndex}">
            <div class="form-group">
                <label>Question Number:</label>
                <input type="number" name="question_number_${questionIndex}" value="${questionIndex + 1}" required>
            </div>
            <div class="form-group">
                <label>Question Text:</label>
                <textarea name="question_text_${questionIndex}" rows="3" required></textarea>
            </div>
            <div class="form-group">
                <label>Maximum Marks:</label>
                <input type="number" name="max_marks_${questionIndex}" required>
            </div>
            <div class="form-group">
                <label>Model Answer:</label>
                <textarea name="model_answer_${questionIndex}" rows="4"></textarea>
            </div>
            
            <div class="key-points-container">
                <h4>Key Points</h4>
                <div class="key-point-item" data-keypoint-index="0">
                    <div class="form-group">
                        <label>Key Point Description:</label>
                        <textarea name="keypoint_desc_${questionIndex}_0" rows="2" required></textarea>
                    </div>
                    <div class="form-group">
                        <label>Marks:</label>
                        <input type="number" name="keypoint_marks_${questionIndex}_0" required>
                    </div>
                    <div class="form-group">
                        <label>Keywords (comma-separated):</label>
                        <input type="text" name="keypoint_keywords_${questionIndex}_0">
                    </div>
                </div>
                <button type="button" class="btn btn-secondary" onclick="addKeyPoint(${questionIndex})">+ Add Key Point</button>
            </div>
        </div>
    `;
    
    container.insertAdjacentHTML('beforeend', questionHTML);
    questionCount++;
}

// Add new key point to a question
function addKeyPoint(questionIndex) {
    const question = document.querySelector(`.question-item[data-question-index="${questionIndex}"]`);
    const container = question.querySelector('.key-points-container');
    const keyPointIndex = keyPointCounts[questionIndex];
    
    const keyPointHTML = `
        <div class="key-point-item" data-keypoint-index="${keyPointIndex}">
            <div class="form-group">
                <label>Key Point Description:</label>
                <textarea name="keypoint_desc_${questionIndex}_${keyPointIndex}" rows="2" required></textarea>
            </div>
            <div class="form-group">
                <label>Marks:</label>
                <input type="number" name="keypoint_marks_${questionIndex}_${keyPointIndex}" required>
            </div>
            <div class="form-group">
                <label>Keywords (comma-separated):</label>
                <input type="text" name="keypoint_keywords_${questionIndex}_${keyPointIndex}">
            </div>
        </div>
    `;
    
    const addButton = container.querySelector('button');
    addButton.insertAdjacentHTML('beforebegin', keyPointHTML);
    keyPointCounts[questionIndex]++;
}

// Submit rubric form
document.getElementById('rubricForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const rubricData = {
        name: formData.get('name'),
        questions: []
    };
    
    // Parse questions
    const questions = document.querySelectorAll('.question-item');
    questions.forEach((questionEl, qIndex) => {
        const questionIndex = questionEl.dataset.questionIndex;
        const question = {
            question_number: parseInt(formData.get(`question_number_${questionIndex}`)),
            question_text: formData.get(`question_text_${questionIndex}`),
            max_marks: parseInt(formData.get(`max_marks_${questionIndex}`)),
            model_answer: formData.get(`model_answer_${questionIndex}`) || '',
            key_points: []
        };
        
        // Parse key points
        const keyPoints = questionEl.querySelectorAll('.key-point-item');
        keyPoints.forEach((kpEl, kpIndex) => {
            const keyPointIndex = kpEl.dataset.keypointIndex;
            const keywords = formData.get(`keypoint_keywords_${questionIndex}_${keyPointIndex}`);
            const keyPoint = {
                description: formData.get(`keypoint_desc_${questionIndex}_${keyPointIndex}`),
                marks: parseInt(formData.get(`keypoint_marks_${questionIndex}_${keyPointIndex}`)),
                keywords: keywords ? keywords.split(',').map(k => k.trim()) : []
            };
            question.key_points.push(keyPoint);
        });
        
        rubricData.questions.push(question);
    });
    
    try {
        const response = await fetch('/api/v1/rubrics', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(rubricData)
        });
        
        if (response.ok) {
            showMessage('Rubric created successfully!', 'success');
            hideCreateRubricForm();
            loadRubrics();
        } else {
            const error = await response.json();
            showMessage(`Error: ${error.detail || 'Failed to create rubric'}`, 'error');
        }
    } catch (error) {
        showMessage(`Error: ${error.message}`, 'error');
    }
});

// Load rubrics
async function loadRubrics() {
    const grid = document.getElementById('rubrics-grid');
    grid.innerHTML = '<p class="loading">Loading rubrics...</p>';
    
    try {
        const response = await fetch('/api/v1/rubrics');
        const rubrics = await response.json();
        
        if (rubrics.length === 0) {
            grid.innerHTML = '<p class="loading">No rubrics found. Create your first rubric!</p>';
            return;
        }
        
        grid.innerHTML = '';
        rubrics.forEach(rubric => {
            const card = document.createElement('div');
            card.className = 'rubric-card';
            card.innerHTML = `
                <h3>${rubric.name}</h3>
                <p class="rubric-info">Questions: ${rubric.questions.length}</p>
                <p class="rubric-info">Created: ${new Date(rubric.created_at).toLocaleDateString()}</p>
                <div class="rubric-actions">
                    <button class="btn btn-primary" onclick="viewRubric('${rubric.id}')">View</button>
                    <button class="btn btn-secondary" onclick="editRubric('${rubric.id}')">Edit</button>
                    <button class="btn btn-secondary" onclick="deleteRubric('${rubric.id}')">Delete</button>
                </div>
            `;
            grid.appendChild(card);
        });
    } catch (error) {
        grid.innerHTML = '<p class="loading">Error loading rubrics</p>';
        showMessage(`Error: ${error.message}`, 'error');
    }
}

// View rubric details
async function viewRubric(rubricId) {
    const modal = document.createElement('div');
    modal.className = 'modal';
    modal.style.display = 'flex';
    modal.innerHTML = `
        <div class="modal-content">
            <span class="close" onclick="this.closest('.modal').remove()">&times;</span>
            <div id="rubric-detail-content">
                <p class="loading">Loading rubric details...</p>
            </div>
        </div>
    `;
    document.body.appendChild(modal);
    
    try {
        const response = await fetch(`/api/v1/rubrics/${rubricId}`);
        const rubric = await response.json();
        
        let html = `
            <h2>${rubric.name}</h2>
            <p class="rubric-info">Created: ${new Date(rubric.created_at).toLocaleDateString()}</p>
            <hr style="border-color: var(--border); margin: 2rem 0;">
        `;
        
        rubric.questions.forEach(question => {
            html += `
                <div class="question-detail" style="margin-bottom: 2rem; padding: 1rem; background-color: var(--bg-tertiary); border-radius: 6px;">
                    <h3>Question ${question.question_number}</h3>
                    <p><strong>Question Text:</strong> ${question.question_text}</p>
                    <p><strong>Maximum Marks:</strong> ${question.max_marks}</p>
                    ${question.model_answer ? `<p><strong>Model Answer:</strong> ${question.model_answer}</p>` : ''}
                    
                    <h4 style="margin-top: 1rem;">Key Points:</h4>
                    <ul style="list-style: none; padding: 0;">
            `;
            
            question.key_points.forEach((kp, index) => {
                html += `
                    <li style="margin-bottom: 0.5rem; padding: 0.5rem; background-color: var(--bg-secondary); border-radius: 4px;">
                        <strong>${index + 1}. ${kp.description}</strong> (${kp.marks} marks)
                        ${kp.keywords && kp.keywords.length > 0 ? `<br><em>Keywords: ${kp.keywords.join(', ')}</em>` : ''}
                    </li>
                `;
            });
            
            html += `
                    </ul>
                </div>
            `;
        });
        
        document.getElementById('rubric-detail-content').innerHTML = html;
    } catch (error) {
        document.getElementById('rubric-detail-content').innerHTML = '<p class="loading">Error loading rubric details</p>';
        showMessage(`Error: ${error.message}`, 'error');
    }
}

// Edit rubric
async function editRubric(rubricId) {
    try {
        const response = await fetch(`/api/v1/rubrics/${rubricId}`);
        const rubric = await response.json();
        
        // Show the create form
        document.getElementById('create-rubric-form').style.display = 'block';
        
        // Populate form with existing data
        document.getElementById('rubric-name').value = rubric.name;
        
        // Clear existing questions
        const container = document.getElementById('questions-container');
        container.innerHTML = '<h3>Questions</h3>';
        
        // Reset counters
        questionCount = 0;
        keyPointCounts = {};
        
        // Add existing questions
        rubric.questions.forEach((question, qIndex) => {
            const questionIndex = questionCount;
            keyPointCounts[questionIndex] = 0;
            
            const questionHTML = `
                <div class="question-item" data-question-index="${questionIndex}">
                    <div class="form-group">
                        <label>Question Number:</label>
                        <input type="number" name="question_number_${questionIndex}" value="${question.question_number}" required>
                    </div>
                    <div class="form-group">
                        <label>Question Text:</label>
                        <textarea name="question_text_${questionIndex}" rows="3" required>${question.question_text}</textarea>
                    </div>
                    <div class="form-group">
                        <label>Maximum Marks:</label>
                        <input type="number" name="max_marks_${questionIndex}" value="${question.max_marks}" required>
                    </div>
                    <div class="form-group">
                        <label>Model Answer:</label>
                        <textarea name="model_answer_${questionIndex}" rows="4">${question.model_answer || ''}</textarea>
                    </div>
                    
                    <div class="key-points-container">
                        <h4>Key Points</h4>
                        ${question.key_points.map((kp, kpIndex) => {
                            keyPointCounts[questionIndex]++;
                            return `
                                <div class="key-point-item" data-keypoint-index="${kpIndex}">
                                    <div class="form-group">
                                        <label>Key Point Description:</label>
                                        <textarea name="keypoint_desc_${questionIndex}_${kpIndex}" rows="2" required>${kp.description}</textarea>
                                    </div>
                                    <div class="form-group">
                                        <label>Marks:</label>
                                        <input type="number" name="keypoint_marks_${questionIndex}_${kpIndex}" value="${kp.marks}" required>
                                    </div>
                                    <div class="form-group">
                                        <label>Keywords (comma-separated):</label>
                                        <input type="text" name="keypoint_keywords_${questionIndex}_${kpIndex}" value="${kp.keywords ? kp.keywords.join(', ') : ''}">
                                    </div>
                                </div>
                            `;
                        }).join('')}
                        <button type="button" class="btn btn-secondary" onclick="addKeyPoint(${questionIndex})">+ Add Key Point</button>
                    </div>
                </div>
            `;
            
            container.insertAdjacentHTML('beforeend', questionHTML);
            questionCount++;
        });
        
        // Change form submit to update instead of create
        const form = document.getElementById('rubricForm');
        form.onsubmit = async (e) => {
            e.preventDefault();
            await updateRubric(rubricId, e.target);
        };
        
        // Scroll to form
        document.getElementById('create-rubric-form').scrollIntoView({ behavior: 'smooth' });
        
    } catch (error) {
        showMessage(`Error loading rubric for editing: ${error.message}`, 'error');
    }
}

// Update rubric
async function updateRubric(rubricId, formElement) {
    const formData = new FormData(formElement);
    const rubricData = {
        name: formData.get('name'),
        questions: []
    };
    
    // Parse questions
    const questions = document.querySelectorAll('.question-item');
    questions.forEach((questionEl, qIndex) => {
        const questionIndex = questionEl.dataset.questionIndex;
        const question = {
            question_number: parseInt(formData.get(`question_number_${questionIndex}`)),
            question_text: formData.get(`question_text_${questionIndex}`),
            max_marks: parseInt(formData.get(`max_marks_${questionIndex}`)),
            model_answer: formData.get(`model_answer_${questionIndex}`) || '',
            key_points: []
        };
        
        // Parse key points
        const keyPoints = questionEl.querySelectorAll('.key-point-item');
        keyPoints.forEach((kpEl, kpIndex) => {
            const keyPointIndex = kpEl.dataset.keypointIndex;
            const keywords = formData.get(`keypoint_keywords_${questionIndex}_${keyPointIndex}`);
            const keyPoint = {
                description: formData.get(`keypoint_desc_${questionIndex}_${keyPointIndex}`),
                marks: parseInt(formData.get(`keypoint_marks_${questionIndex}_${keyPointIndex}`)),
                keywords: keywords ? keywords.split(',').map(k => k.trim()) : []
            };
            question.key_points.push(keyPoint);
        });
        
        rubricData.questions.push(question);
    });
    
    try {
        const response = await fetch(`/api/v1/rubrics/${rubricId}`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(rubricData)
        });
        
        if (response.ok) {
            showMessage('Rubric updated successfully!', 'success');
            hideCreateRubricForm();
            loadRubrics();
            
            // Reset form submit handler
            document.getElementById('rubricForm').onsubmit = null;
        } else {
            const error = await response.json();
            showMessage(`Error: ${error.detail || 'Failed to update rubric'}`, 'error');
        }
    } catch (error) {
        showMessage(`Error: ${error.message}`, 'error');
    }
}

// Delete rubric
async function deleteRubric(rubricId) {
    if (!confirm('Are you sure you want to delete this rubric?')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/v1/rubrics/${rubricId}`, {
            method: 'DELETE'
        });
        
        if (response.ok) {
            showMessage('Rubric deleted successfully!', 'success');
            loadRubrics();
        } else {
            showMessage('Error deleting rubric', 'error');
        }
    } catch (error) {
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

// Load rubrics on page load
document.addEventListener('DOMContentLoaded', loadRubrics);
