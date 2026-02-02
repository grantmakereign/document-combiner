/**
 * Document Combiner - Frontend JavaScript
 */

// DOM Elements
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const fileListSection = document.getElementById('fileListSection');
const fileList = document.getElementById('fileList');
const fileCount = document.getElementById('fileCount');
const clearAllBtn = document.getElementById('clearAllBtn');
const optionsSection = document.getElementById('optionsSection');
const actionsSection = document.getElementById('actionsSection');
const addSeparators = document.getElementById('addSeparators');
const previewBtn = document.getElementById('previewBtn');
const combineBtn = document.getElementById('combineBtn');
const previewModal = document.getElementById('previewModal');
const closePreview = document.getElementById('closePreview');
const previewContent = document.getElementById('previewContent');
const loadingOverlay = document.getElementById('loadingOverlay');
const toast = document.getElementById('toast');

// State
let files = [];
let sortable = null;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initializeUpload();
    initializeFileList();
    initializeActions();
    initializeModal();
    loadExistingFiles();
});

// Upload functionality
function initializeUpload() {
    // Click to upload
    uploadArea.addEventListener('click', () => fileInput.click());

    // File input change
    fileInput.addEventListener('change', (e) => {
        handleFiles(e.target.files);
        fileInput.value = ''; // Reset to allow re-uploading same files
    });

    // Drag and drop
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('drag-over');
    });

    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('drag-over');
    });

    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('drag-over');
        handleFiles(e.dataTransfer.files);
    });
}

// Handle file uploads
async function handleFiles(fileList) {
    if (fileList.length === 0) return;

    showLoading();

    const formData = new FormData();
    for (const file of fileList) {
        formData.append('files', file);
    }

    try {
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (data.uploaded && data.uploaded.length > 0) {
            files.push(...data.uploaded);
            updateFileList();
            showToast(`${data.uploaded.length} file(s) uploaded`, 'success');
        }

        if (data.errors && data.errors.length > 0) {
            showToast(data.errors.join(', '), 'error');
        }
    } catch (error) {
        showToast('Failed to upload files', 'error');
        console.error('Upload error:', error);
    } finally {
        hideLoading();
    }
}

// File list functionality
function initializeFileList() {
    // Initialize Sortable.js for drag-and-drop reordering
    sortable = new Sortable(fileList, {
        animation: 150,
        handle: '.drag-handle',
        ghostClass: 'sortable-ghost',
        dragClass: 'sortable-drag',
        onEnd: (evt) => {
            // Update files array to match new order
            const item = files.splice(evt.oldIndex, 1)[0];
            files.splice(evt.newIndex, 0, item);
        }
    });
}

// Update file list UI
function updateFileList() {
    fileList.innerHTML = '';

    files.forEach((file, index) => {
        const li = document.createElement('li');
        li.className = 'file-item';
        li.dataset.id = file.id;

        li.innerHTML = `
            <span class="drag-handle">
                <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <line x1="8" y1="6" x2="21" y2="6"/>
                    <line x1="8" y1="12" x2="21" y2="12"/>
                    <line x1="8" y1="18" x2="21" y2="18"/>
                    <line x1="3" y1="6" x2="3.01" y2="6"/>
                    <line x1="3" y1="12" x2="3.01" y2="12"/>
                    <line x1="3" y1="18" x2="3.01" y2="18"/>
                </svg>
            </span>
            <span class="file-icon">
                <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                    <polyline points="14 2 14 8 20 8"/>
                    <line x1="16" y1="13" x2="8" y2="13"/>
                    <line x1="16" y1="17" x2="8" y2="17"/>
                    <polyline points="10 9 9 9 8 9"/>
                </svg>
            </span>
            <div class="file-info">
                <div class="file-name">${escapeHtml(file.name)}</div>
                <div class="file-size">${formatFileSize(file.size)}</div>
            </div>
            <button class="remove-btn" data-id="${file.id}" title="Remove file">
                <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <line x1="18" y1="6" x2="6" y2="18"/>
                    <line x1="6" y1="6" x2="18" y2="18"/>
                </svg>
            </button>
        `;

        fileList.appendChild(li);
    });

    // Update file count
    fileCount.textContent = `${files.length} file${files.length !== 1 ? 's' : ''}`;

    // Show/hide sections based on file count
    const hasFiles = files.length > 0;
    fileListSection.style.display = hasFiles ? 'block' : 'none';
    optionsSection.style.display = hasFiles ? 'block' : 'none';
    actionsSection.style.display = hasFiles ? 'flex' : 'none';

    // Add remove button event listeners
    document.querySelectorAll('.remove-btn').forEach(btn => {
        btn.addEventListener('click', () => removeFile(btn.dataset.id));
    });
}

// Remove a single file
async function removeFile(fileId) {
    try {
        const response = await fetch(`/files/${fileId}`, {
            method: 'DELETE'
        });

        if (response.ok) {
            files = files.filter(f => f.id !== fileId);
            updateFileList();
            showToast('File removed', 'success');
        }
    } catch (error) {
        showToast('Failed to remove file', 'error');
        console.error('Remove error:', error);
    }
}

// Load existing files from server
async function loadExistingFiles() {
    try {
        const response = await fetch('/files');
        const data = await response.json();

        if (data.files && data.files.length > 0) {
            files = data.files;
            updateFileList();
        }
    } catch (error) {
        console.error('Failed to load existing files:', error);
    }
}

// Actions
function initializeActions() {
    // Clear all files
    clearAllBtn.addEventListener('click', async () => {
        if (files.length === 0) return;

        if (confirm('Are you sure you want to remove all files?')) {
            showLoading();
            try {
                const response = await fetch('/clear', {
                    method: 'DELETE'
                });

                if (response.ok) {
                    files = [];
                    updateFileList();
                    showToast('All files cleared', 'success');
                }
            } catch (error) {
                showToast('Failed to clear files', 'error');
            } finally {
                hideLoading();
            }
        }
    });

    // Preview
    previewBtn.addEventListener('click', async () => {
        if (files.length === 0) return;

        showLoading();
        try {
            const response = await fetch('/preview', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    file_ids: files.map(f => f.id)
                })
            });

            const data = await response.json();

            if (data.error) {
                showToast(data.error, 'error');
                return;
            }

            // Display preview
            previewContent.innerHTML = data.previews.map(p => `
                <div class="preview-document">
                    <h3>${escapeHtml(p.name)}</h3>
                    <pre>${escapeHtml(p.text)}</pre>
                </div>
            `).join('');

            previewModal.classList.add('active');
        } catch (error) {
            showToast('Failed to generate preview', 'error');
            console.error('Preview error:', error);
        } finally {
            hideLoading();
        }
    });

    // Combine and download
    combineBtn.addEventListener('click', async () => {
        if (files.length === 0) return;

        showLoading();
        try {
            const response = await fetch('/combine', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    file_ids: files.map(f => f.id),
                    add_separators: addSeparators.checked
                })
            });

            if (!response.ok) {
                const data = await response.json();
                showToast(data.error || 'Failed to combine documents', 'error');
                return;
            }

            // Download the PDF
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'combined_document.pdf';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);

            showToast('PDF downloaded successfully!', 'success');
        } catch (error) {
            showToast('Failed to combine documents', 'error');
            console.error('Combine error:', error);
        } finally {
            hideLoading();
        }
    });
}

// Modal
function initializeModal() {
    closePreview.addEventListener('click', () => {
        previewModal.classList.remove('active');
    });

    previewModal.addEventListener('click', (e) => {
        if (e.target === previewModal) {
            previewModal.classList.remove('active');
        }
    });

    // Close on Escape key
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && previewModal.classList.contains('active')) {
            previewModal.classList.remove('active');
        }
    });
}

// Utility functions
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function showLoading() {
    loadingOverlay.classList.add('active');
}

function hideLoading() {
    loadingOverlay.classList.remove('active');
}

function showToast(message, type = '') {
    toast.textContent = message;
    toast.className = 'toast active';
    if (type) {
        toast.classList.add(type);
    }

    setTimeout(() => {
        toast.classList.remove('active');
    }, 3000);
}
