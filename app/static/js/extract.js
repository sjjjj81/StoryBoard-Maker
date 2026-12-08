/**
 * Local Video Transcriber - Frame Extraction Module
 * Job submission, polling, gallery rendering, and frame downloads
 */

(function() {
    'use strict';

    // State
    let currentJobId = null;
    let jobPoller = null;

    // DOM Elements
    let uploadZone = null;
    let fileInput = null;
    let fileInfo = null;
    let fileNameEl = null;
    let fileSizeEl = null;
    let removeBtn = null;
    let submitBtn = null;
    let intervalInput = null;
    let form = null;
    let progressContainer = null;
    let progressFill = null;
    let progressText = null;
    let stageText = null;
    let galleryContainer = null;
    let galleryGrid = null;
    let jobId = null;

    function initExtractPage() {
        // Get job ID from URL
        const urlParams = new URLSearchParams(window.location.search);
        jobId = urlParams.get('job');

        // Get DOM elements
        uploadZone = document.getElementById('extract-upload-zone');
        fileInput = document.getElementById('extract-file-input');
        fileInfo = document.getElementById('extract-file-info');
        fileNameEl = document.getElementById('extract-file-name');
        fileSizeEl = document.getElementById('extract-file-size');
        removeBtn = document.getElementById('extract-remove-file');
        submitBtn = document.getElementById('extract-submit');
        intervalInput = document.getElementById('extract-interval');
        form = document.getElementById('extract-form');
        progressContainer = document.getElementById('extract-progress');
        progressFill = document.getElementById('extract-progress-fill');
        progressText = document.getElementById('extract-progress-text');
        stageText = document.getElementById('extract-stage');
        galleryContainer = document.getElementById('extract-gallery');
        galleryGrid = document.getElementById('extract-gallery-grid');

        // Setup upload zone
        setupUploadZone();

        // Setup form submit
        if (form) {
            form.addEventListener('submit', handleSubmit);
        }

        // Setup remove button
        const removeBtn = document.getElementById('extract-remove-file');
        if (removeBtn) {
            removeBtn.addEventListener('click', handleRemoveFile);
        }

        // Get job ID from URL
        const urlParams = new URLSearchParams(window.location.search);
        const jobId = urlParams.get('job');

        if (jobId) {
            loadJob(jobId);
        }
    }

    function setupUploadZone() {
        const zone = document.getElementById('extract-upload-zone');
        if (!zone) return;

        const fileInput = document.getElementById('extract-file-input');
        const fileInfo = document.getElementById('extract-file-info');
        const fileNameEl = document.getElementById('extract-file-name');
        const fileSizeEl = document.getElementById('extract-file-size');
        const removeBtn = document.getElementById('extract-remove-file');

        // Drag and drop
        ['dragenter', 'dragover'].forEach(event => {
            zone.addEventListener(event, (e) => {
                e.preventDefault();
                e.stopPropagation();
                zone.classList.add('drag-over');
            });
        });

        ['dragleave', 'drop'].forEach(event => {
            zone.addEventListener(event, (e) => {
                e.preventDefault();
                e.stopPropagation();
                zone.classList.remove('drag-over');
            });
        });

        zone.addEventListener('drop', (e) => {
            e.preventDefault();
            e.stopPropagation();
            zone.classList.remove('drag-over');
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                handleFile(files[0]);
            }
        });

        // File input change
        const fileInput = document.getElementById('extract-file-input');
        if (fileInput) {
            fileInput.addEventListener('change', (e) => {
                if (e.target.files.length > 0) {
                    handleFile(e.target.files[0]);
                }
            });
        }

        // Remove button
        const removeBtn = document.getElementById('extract-remove-file');
        if (removeBtn) {
            removeBtn.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                clearFile();
            });
        }

        function handleFile(file) {
            // Validate video format
            const allowedExtensions = ['.mp4', '.mkv', '.mov', '.avi', '.webm'];
            const ext = '.' + file.name.split('.').pop().toLowerCase();
            if (!allowedExtensions.includes(ext)) {
                toast.error('Unsupported video format. Allowed: mp4, mkv, mov, avi, webm');
                return;
            }

            const maxSize = 2 * 1024 * 1024 * 1024;
            if (file.size > 2 * 1024 * 1024 * 1024) {
                toast.error('File size exceeds 2 GB limit');
                return;
            }

            const fileInput = document.getElementById('extract-file-input');
            const dt = new DataTransfer();
            dt.items.add(file);
            fileInput.files = dt.files;

            document.getElementById('extract-upload-zone').classList.add('has-file');
            document.getElementById('extract-file-name').textContent = file.name;
            document.getElementById('extract-file-size').textContent = formatFileSize(file.size);
            document.querySelector('#extract-upload-zone .upload-zone-content').style.display = 'none';
            document.getElementById('extract-file-info').style.display = 'flex';

            document.getElementById('extract-submit').disabled = false;
        }

        function clearFile() {
            const fileInput = document.getElementById('extract-file-input');
            fileInput.value = '';
            document.getElementById('extract-upload-zone').classList.remove('has-file');
            document.querySelector('#extract-upload-zone .upload-zone-content').style.display = 'flex';
            document.getElementById('extract-file-info').style.display = 'none';
            document.getElementById('extract-submit').disabled = true;
        }

        // Remove button
        const removeBtn = document.getElementById('extract-remove-file');
        if (removeBtn) {
            removeBtn.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                clearFile();
            });
        }

        // Click to open file dialog
        const zone = document.getElementById('extract-upload-zone');
        if (zone) {
            zone.addEventListener('click', (e) => {
                if (e.target === zone || e.target.closest('.upload-zone-content')) {
                    document.getElementById('extract-file-input').click();
                }
            });

            // Drag and drop
            ['dragenter', 'dragover'].forEach(event => {
                zone.addEventListener(event, (e) => {
                    e.preventDefault();
                    e.stopPropagation();
                    zone.classList.add('drag-over');
                });
            });

            ['dragleave', 'drop'].forEach(event => {
                zone.addEventListener(event, (e) => {
                    e.preventDefault();
                    e.stopPropagation();
                    zone.classList.remove('drag-over');
                });
            });

            zone.addEventListener('drop', (e) => {
                e.preventDefault();
                e.stopPropagation();
                zone.classList.remove('drag-over');
                const files = e.dataTransfer.files;
                if (files.length > 0) {
                    handleFile(files[0]);
                }
            });
        }

        // File input change
        const fileInput = document.getElementById('extract-file-input');
        if (fileInput) {
            fileInput.addEventListener('change', (e) => {
                if (e.target.files.length > 0) {
                    handleFile(e.target.files[0]);
                }
            });
        }

        // Remove button
        const removeBtn = document.getElementById('extract-remove-file');
        if (removeBtn) {
            removeBtn.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                clearFile();
            });
        }

        // Form submit
        const form = document.getElementById('extract-form');
        if (form) {
            form.addEventListener('submit', handleSubmit);
        }
    }

    function formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }

    async function handleSubmit(e) {
        e.preventDefault();

        const fileInput = document.getElementById('extract-file-input');
        if (!fileInput.files.length) {
            toast.error('Please select a video file');
            return;
        }

        const interval = parseFloat(document.getElementById('extract-interval').value);
        if (isNaN(interval) || interval < 1) {
            toast.error('Interval must be a number >= 1');
            return;
        }

        const submitBtn = document.getElementById('extract-submit');
        submitBtn.disabled = true;
        submitBtn.textContent = 'Starting...';

        try {
            const formData = new FormData(document.getElementById('extract-form'));
            const response = await fetch('/api/extract/jobs', {
                method: 'POST',
                body: new FormData(document.getElementById('extract-form'))
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'Failed to create job');
            }

            toast.success('Frame extraction job created');
            window.location.href = `/extract?job=${data.job_id}`;
        } catch (error) {
            toast.error(error.message || 'Failed to create job');
            document.getElementById('extract-submit').disabled = false;
            document.getElementById('extract-submit').textContent = 'Start Extraction';
        }
    }

    async function loadJob(jobId) {
        try {
            const response = await fetch(`/api/jobs/${jobId}/status`);
            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'Failed to load job');
            }

            displayJob(data);
        } catch (error) {
            toast.error('Failed to load job: ' + error.message);
        }
    }

    function displayJob(job) {
        // Show progress container
        const progressContainer = document.getElementById('extract-progress');
        if (progressContainer) progressContainer.style.display = 'block';

        updateProgress(job);

        if (job.status === 'completed') {
            showGallery(job);
        } else if (job.status === 'failed') {
            showError(job.error || 'Extraction failed');
        } else {
            // Start polling
            startPolling(job.job_id);
        }
    }

    function updateProgress(job) {
        const progressFill = document.getElementById('extract-progress-fill');
        const progressText = document.getElementById('extract-progress-text');
        const stageText = document.getElementById('extract-stage');

        if (progressFill) progressFill.style.width = job.progress + '%';
        if (progressText) progressText.textContent = job.progress + '%';
        if (stageText) stageText.textContent = job.stage || getStatusLabel(job.status);
    }

    function getStatusLabel(status) {
        const labels = {
            'queued': 'Queued',
            'running': 'Running',
            'completed': 'Completed',
            'failed': 'Failed',
            'cancelled': 'Cancelled'
        };
        return labels[status] || status;
    }

    function startPolling(jobId) {
        if (jobPoller) {
            jobPoller.stop();
        }

        jobPoller = new Poller(`/api/jobs/${jobId}/status`, {
            interval: 1000,
            maxInterval: 5000,
            backoff: 1.5,
            onStatus: (data) => {
                updateProgress(data);

                if (data.status === 'completed') {
                    jobPoller.stop();
                    showGallery(data);
                } else if (data.status === 'failed' || data.status === 'cancelled') {
                    jobPoller.stop();
                    showError(data.error || 'Extraction failed');
                }
            },
            onError: (error) => {
                toast.error('Polling error: ' + error.message);
            }
        });

        jobPoller.start();
    }

    function showGallery(job) {
        // Hide progress, show gallery
        const progressContainer = document.getElementById('extract-progress');
        if (progressContainer) progressContainer.style.display = 'none';

        const galleryContainer = document.getElementById('extract-gallery');
        if (galleryContainer) galleryContainer.style.display = 'block';

        // Render gallery
        renderGallery(job.result?.frames || []);
    }

    function renderGallery(frames) {
        const grid = document.getElementById('extract-gallery-grid');
        if (!grid) return;

        if (!frames || frames.length === 0) {
            grid.innerHTML = '<p class="text-muted text-center py-4">No frames extracted</p>';
            return;
        }

        grid.innerHTML = frames.map((frame, index) => `
            <div class="gallery-item" data-index="${index}">
                <img class="gallery-image"
                     src="/api/download/extract/${window.currentJobId}/${frame.filename}"
                     alt="Frame ${frame.frame_number}"
                     loading="lazy">
                <div class="gallery-info">
                    <div class="gallery-timestamp">Frame ${frame.frame_number}</div>
                    <div class="gallery-frame-number">${formatTime(frame.timestamp)}</div>
                </div>
            </div>
        `).join('');

        // Add click to open lightbox
        document.querySelectorAll('.gallery-item').forEach((item, index) => {
            item.addEventListener('click', () => openLightbox(index));
        });
    }

    function showError(message) {
        const progressContainer = document.getElementById('extract-progress');
        if (progressContainer) progressContainer.style.display = 'none';

        const galleryContainer = document.getElementById('extract-gallery');
        if (galleryContainer) {
            galleryContainer.style.display = 'block';
            galleryContainer.innerHTML = `
                <div class="card" style="border-color: var(--color-error);">
                    <div class="card-header">
                        <h3 class="card-title" style="color: var(--color-error);">Extraction Failed</h3>
                    </div>
                    <div class="p-4">
                        <p style="color: var(--color-error);">${escapeHtml(message)}</p>
                        <button class="btn btn-primary mt-3" onclick="window.location.reload()">Try Again</button>
                    </div>
                </div>
            `;
        }
    }

    function formatTime(seconds) {
        if (seconds < 0) seconds = 0;
        const hours = Math.floor(seconds / 3600);
        const minutes = Math.floor((seconds % 3600) / 60);
        const secs = Math.floor(seconds % 60);
        return `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }

    function deleteExtractOutputs() {
        if (!window.currentJobId) {
            toast.error('No active job');
            return;
        }

        if (!confirm('Are you sure you want to delete all extracted frames for this job? This cannot be undone.')) {
            return;
        }

        const deleteBtn = document.getElementById('extract-delete-btn');
        const originalText = deleteBtn.innerHTML;
        deleteBtn.disabled = true;
        deleteBtn.innerHTML = '<span class="spinner"></span> Deleting...';

        fetch(`/api/delete/extract/${window.currentJobId}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        })
        .then(response => response.json())
        .then(data => {
            if (!response.ok) {
                throw new Error(data.error || 'Failed to delete frames');
            }
            toast.success('Extracted frames deleted successfully');
            // Hide gallery and show initial state
            document.getElementById('extract-gallery').style.display = 'none';
            document.querySelector('.initial-state').style.display = 'block';
            window.currentJobId = null;
        })
        .catch(error => {
            toast.error(error.message || 'Failed to delete frames');
        })
        .finally(() => {
            deleteBtn.disabled = false;
            deleteBtn.innerHTML = originalText;
        });
    }

    // Poller class (if not in main.js)
    if (typeof Poller === 'undefined') {
        window.Poller = class Poller {
            constructor(url, options = {}) {
                this.url = url;
                this.interval = options.interval || 1000;
                this.maxInterval = options.maxInterval || 5000;
                this.backoff = options.backoff || 1.5;
                this.onStatus = options.onStatus || (() => {});
                this.onComplete = options.onComplete || (() => {});
                this.onError = options.onError || (() => {});

                this.currentInterval = this.interval;
                this.timer = null;
                this.aborted = false;
            }

            start() {
                this.aborted = false;
                this.poll();
            }

            stop() {
                this.aborted = true;
                if (this.timer) {
                    clearTimeout(this.timer);
                    this.timer = null;
                }
            }

            async poll() {
                if (this.aborted) return;

                try {
                    const response = await fetch(this.url);
                    if (!response.ok) throw new Error(`HTTP ${response.status}`);
                    const data = await response.json();
                    this.onStatus(data);

                    if (data.status === 'completed' || data.status === 'failed' || data.status === 'cancelled') {
                        this.onComplete(data);
                        return;
                    }

                    this.currentInterval = Math.min(this.currentInterval * this.backoff, this.maxInterval);
                } catch (error) {
                    this.onError(error);
                    return;
                }

                this.timer = setTimeout(() => this.poll(), this.currentInterval);
            }
        };
    }

    // Initialize on DOM ready
    document.addEventListener('DOMContentLoaded', initExtractPage);
})();