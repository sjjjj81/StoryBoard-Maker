/**
 * Local Video Transcriber - Main JavaScript
 * Core utilities, toast notifications, and shared functionality
 */

(function() {
    'use strict';

    // ==========================================================================
    // Toast Notifications
    // ==========================================================================

    const toastContainer = document.createElement('div');
    toastContainer.className = 'toast-container';
    document.body.appendChild(toastContainer);

    window.toast = {
        success(message) {
            showToast(message, 'success');
        },
        error(message) {
            showToast(message, 'error');
        },
        info(message) {
            showToast(message, 'info');
        }
    };

    function showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.innerHTML = `
            <span class="toast-message">${escapeHtml(message)}</span>
            <button class="toast-close" aria-label="Close">&times;</button>
        `;

        const closeBtn = toast.querySelector('.toast-close');
        closeBtn.addEventListener('click', () => toast.remove());

        toastContainer.appendChild(toast);

        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (toast.parentElement) {
                toast.style.animation = 'slideIn 0.3s ease reverse';
                setTimeout(() => toast.remove(), 300);
            }
        }, 5000);
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    // ==========================================================================
    // API Utilities
    // ==========================================================================

    window.api = {
        async request(url, options = {}) {
            const optionsWithDefaults = {
                headers: {
                    'Content-Type': 'application/json',
                    ...options.headers
                },
                ...options
            };

            const response = await fetch(url, optionsWithDefaults);

            if (!response.ok) {
                const error = await response.json().catch(() => ({ error: 'Request failed' }));
                throw new Error(error.error || `HTTP ${response.status}`);
            }

            return response.json();
        },

        get(url) {
            return this.request(url, { method: 'GET' });
        },

        post(url, data) {
            return this.request(url, {
                method: 'POST',
                body: data instanceof FormData ? data : JSON.stringify(data)
            });
        }
    };

    // ==========================================================================
    // Polling Utility
    // ==========================================================================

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
                const data = await api.get(this.url);
                this.onStatus(data);

                if (data.status === 'completed' || data.status === 'failed' || data.status === 'cancelled') {
                    this.onComplete(data);
                    return;
                }

                // Exponential backoff
                this.currentInterval = Math.min(this.currentInterval * this.backoff, this.maxInterval);
            } catch (error) {
                this.onError(error);
                return;
            }

            this.timer = setTimeout(() => this.poll(), this.currentInterval);
        }
    };

    // ==========================================================================
    // Upload Helpers
    // ==========================================================================

    function setupUploadZone(zoneElement, options = {}) {
        const input = zoneElement.querySelector('.upload-zone-input');
        const content = zoneElement.querySelector('.upload-zone-content');
        const fileInfo = zoneElement.querySelector('.upload-file-info');
        const fileNameEl = zoneElement.querySelector('.upload-file-name');
        const fileSizeEl = zoneElement.querySelector('.upload-file-size');
        const removeBtn = zoneElement.querySelector('.upload-remove');

        let selectedFile = null;

        const onFileSelect = options.onFileSelect || (() => {});
        const onFileRemove = options.onFileRemove || (() => {});

        // Click to open file dialog
        zoneElement.addEventListener('click', (e) => {
            if (e.target === zoneElement || e.target === content || e.target.closest('.upload-zone-content')) {
                input.click();
            }
        });

        // Drag and drop
        ['dragenter', 'dragover'].forEach(event => {
            zoneElement.addEventListener(event, (e) => {
                e.preventDefault();
                e.stopPropagation();
                zoneElement.classList.add('drag-over');
            });
        });

        ['dragleave', 'drop'].forEach(event => {
            zoneElement.addEventListener(event, (e) => {
                e.preventDefault();
                e.stopPropagation();
                zoneElement.classList.remove('drag-over');
            });
        });

        zoneElement.addEventListener('drop', (e) => {
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                handleFile(files[0]);
            }
        });

        input.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                handleFile(e.target.files[0]);
            }
        });

        function handleFile(file) {
            // Validate file type
            const allowedTypes = options.allowedTypes || [];
            if (allowedTypes.length && !allowedTypes.some(t => file.name.toLowerCase().endsWith(t))) {
                toast.error(`Unsupported file type. Allowed: ${allowedTypes.join(', ')}`);
                return;
            }

            // Validate file size (2GB)
            const maxSize = 2 * 1024 * 1024 * 1024;
            if (file.size > maxSize) {
                toast.error('File size exceeds 2 GB limit');
                return;
            }

            selectedFile = file;
            zoneElement.classList.add('has-file');
            zoneElement.classList.remove('drag-over');

            fileNameEl.textContent = file.name;
            fileSizeEl.textContent = formatFileSize(file.size);
            content.style.display = 'none';
            fileInfo.style.display = 'flex';

            onFileSelect(file);
        }

        removeBtn.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            clearFile();
        });

        function clearFile() {
            selectedFile = null;
            input.value = '';
            zoneElement.classList.remove('has-file');
            content.style.display = 'flex';
            fileInfo.style.display = 'none';
            fileNameEl.textContent = '';
            fileSizeEl.textContent = '';
            onFileRemove();
        }

        function getFile() {
            return selectedFile;
        }

        return {
            getFile,
            clearFile,
            element: zoneElement
        };
    }

    function formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }

    // Expose utilities
    window.UploadZone = setupUploadZone;
    window.formatFileSize = formatFileSize;

})();