/**
 * Local Video Transcriber - Transcription Module
 * Job submission, polling, results rendering, and exports
 */

(function() {
    'use strict';

    // State
    let currentJobId = null;
    let poller = null;

    // DOM Elements
    let resultsContainer = null;
    let progressContainer = null;
    let progressFill = null;
    let progressText = null;
    let stageText = null;
    let resultsList = null;
    let exportsContainer = null;
    let jobId = null;

    function initTranscribePage() {
        // Get job ID from URL
        const urlParams = new URLSearchParams(window.location.search);
        jobId = urlParams.get('job');

        resultsContainer = document.getElementById('transcribe-results');
        progressContainer = document.getElementById('transcribe-progress');
        progressFill = document.getElementById('transcribe-progress-fill');
        progressText = document.getElementById('transcribe-progress-text');
        stageText = document.getElementById('transcribe-stage');
        resultsList = document.getElementById('transcribe-results-list');
        exportsContainer = document.getElementById('transcribe-exports');

        if (jobId) {
            // Load existing job
            loadJob(jobId);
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
        const progressContainer = document.getElementById('transcribe-progress');
        if (progressContainer) progressContainer.style.display = 'block';

        updateProgress(job);

        if (job.status === 'completed') {
            showResults(job);
        } else if (job.status === 'failed') {
            showError(job.error || 'Transcription failed');
        } else {
            // Start polling
            startPolling(job.job_id);
        }
    }

    function updateProgress(job) {
        const progressFill = document.getElementById('transcribe-progress-fill');
        const progressText = document.getElementById('transcribe-progress-text');
        const stageText = document.getElementById('transcribe-stage');
        const statusBadge = document.getElementById('job-status-badge');

        if (progressFill) progressFill.style.width = job.progress + '%';
        if (progressText) progressText.textContent = job.progress + '%';
        if (stageText) stageText.textContent = job.stage || getStatusLabel(job.status);

        // Update status badge
        const badge = document.getElementById('job-status-badge');
        if (badge) {
            badge.className = 'badge badge-' + job.status;
            badge.textContent = getStatusLabel(job.status);
        }

        // Update progress ring/circle if exists
        const progressRing = document.querySelector('.progress-ring-fill');
        if (progressRing) {
            const circumference = 2 * Math.PI * 45; // r=45
            const offset = circumference - (job.progress / 100) * circumference;
            progressRing.style.strokeDashoffset = offset;
        }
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
        if (window.jobPoller) {
            window.jobPoller.stop();
        }

        window.jobPoller = new Poller(`/api/jobs/${jobId}/status`, {
            interval: 1000,
            maxInterval: 5000,
            backoff: 1.5,
            onStatus: (data) => {
                updateProgress(data);

                if (data.status === 'completed') {
                    window.jobPoller.stop();
                    showResults(data);
                } else if (data.status === 'failed' || data.status === 'cancelled') {
                    window.jobPoller.stop();
                    showError(data.error || 'Job failed');
                }
            },
            onError: (error) => {
                toast.error('Polling error: ' + error.message);
            }
        });

        window.jobPoller.start();
    }

    function showResults(job) {
        // Hide progress, show results
        const progressContainer = document.getElementById('transcribe-progress');
        if (progressContainer) progressContainer.style.display = 'none';

        const resultsContainer = document.getElementById('transcribe-results');
        if (resultsContainer) resultsContainer.style.display = 'block';

        // Render sentences
        renderSentences(job.result?.sentences || []);

        // Render export buttons
        renderExports(job.result?.exports || {});
    }

    function renderSentences(sentences) {
        const container = document.getElementById('transcribe-results-list');
        if (!container) return;

        if (!sentences || sentences.length === 0) {
            container.innerHTML = '<p class="text-muted text-center py-4">No transcription results</p>';
            return;
        }

        container.innerHTML = sentences.map((sentence, index) => `
            <div class="sentence-item" data-index="${index}">
                <div class="sentence-header">
                    <span class="sentence-number">${index + 1}</span>
                    <span class="sentence-time">[${formatTime(sentence.start)} - ${formatTime(sentence.end)}]</span>
                </div>
                <div class="sentence-text">${escapeHtml(sentence.text)}</div>
            </div>
        `).join('');

        // Add copy functionality
        document.querySelectorAll('.sentence-item').forEach((item, index) => {
            item.addEventListener('click', () => copySentence(index));
            item.title = 'Click to copy';
        });
    }

    function renderSentencesOld(sentences) {
        const container = document.getElementById('transcribe-results-list');
        if (!container) return;

        if (!sentences || sentences.length === 0) {
            container.innerHTML = '<p class="text-muted text-center py-4">No transcription results</p>';
            return;
        }

        container.innerHTML = sentences.map((sentence, index) => `
            <div class="sentence-item" data-index="${index}" title="Click to copy">
                <div class="sentence-header">
                    <span class="sentence-number">${index + 1}</span>
                    <span class="sentence-time">[${formatTime(sentence.start)} - ${formatTime(sentence.end)}]</span>
                </div>
                <div class="sentence-text">${escapeHtml(sentence.text)}</div>
            </div>
        `).join('');

        // Add click-to-copy
        document.querySelectorAll('.sentence-item').forEach((item, index) => {
            item.addEventListener('click', () => copySentence(index));
        });
    }

    function renderExports(exports) {
        const container = document.getElementById('transcribe-exports');
        if (!container) return;

        const formats = [
            { key: 'txt', label: 'TXT', icon: '📄' },
            { key: 'srt', label: 'SRT', icon: '🎬' },
            { key: 'docx', label: 'DOCX', icon: '📝' },
            { key: 'json', label: 'JSON', icon: '📋' }
        ];

        container.innerHTML = formats.map(fmt => {
            const available = fmt.key in exports;
            return `
                <button class="btn btn-secondary btn-sm export-btn"
                        data-format="${fmt.key}"
                        ${!available ? 'disabled' : ''}
                        onclick="downloadExport('${fmt.key}')">
                    <span>${fmt.icon}</span>
                    <span>${fmt.label}</span>
                    ${!available ? '<span class="badge badge-queued">N/A</span>' : ''}
                </button>
            `;
        }).join('');
    }

    function downloadExport(format) {
        if (!jobId) return;

        const btn = document.querySelector(`.export-btn[data-format="${format}"]`);
        if (btn.disabled) return;

        const originalText = btn.innerHTML;
        btn.innerHTML = '<span class="spinner"></span> Downloading...';
        btn.disabled = true;

        fetch(`/api/download/transcribe/${jobId}/${format}`)
            .then(response => {
                if (!response.ok) throw new Error('Download failed');
                return response.blob();
            })
            .then(blob => {
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `transcript_${jobId}.${format}`;
                a.click();
                window.URL.revokeObjectURL(url);
                toast.success(`${format.toUpperCase()} downloaded`);
            })
            .catch(error => {
                toast.error('Download failed: ' + error.message);
            })
            .finally(() => {
                // Restore button
                const btn = document.querySelector(`.export-btn[data-format="${format}"]`);
                if (btn) {
                    btn.innerHTML = originalText;
                    btn.disabled = false;
                }
            });
    }

    function showResults(job) {
        // Store jobId globally
        window.currentJobId = job.job_id;

        // Hide progress, show results
        const progressContainer = document.getElementById('transcribe-progress');
        if (progressContainer) progressContainer.style.display = 'none';

        const resultsContainer = document.getElementById('transcribe-results');
        if (resultsContainer) resultsContainer.style.display = 'block';

        // Render sentences
        renderSentences(job.result?.sentences || []);

        // Render export buttons
        renderExports(job.result?.exports || {});
    }

    function showError(message) {
        const progressContainer = document.getElementById('transcribe-progress');
        if (progressContainer) progressContainer.style.display = 'none';

        const resultsContainer = document.getElementById('transcribe-results');
        if (resultsContainer) {
            resultsContainer.style.display = 'block';
            resultsContainer.innerHTML = `
                <div class="card" style="border-color: var(--color-error);">
                    <div class="card-header">
                        <h3 class="card-title" style="color: var(--color-error);">Transcription Failed</h3>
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

    function copySentence(index) {
        const sentences = document.querySelectorAll('.sentence-item');
        const item = sentences[index];
        if (!item) return;

        const text = item.querySelector('.sentence-text').textContent;
        navigator.clipboard.writeText(text).then(() => {
            toast.success('Sentence copied to clipboard');
        }).catch(() => {
            toast.error('Failed to copy');
        });
    }

    // Initialize when DOM ready
    document.addEventListener('DOMContentLoaded', initTranscribePage);

    // Export for inline handlers
    window.downloadExport = function(format) {
        if (!window.currentJobId) return;

        const originalText = event.target.innerHTML;
        const btn = event.target.closest('.export-btn');
        if (btn.disabled) return;

        btn.innerHTML = '<span class="spinner"></span> Downloading...';
        btn.disabled = true;

        fetch(`/api/download/transcribe/${window.currentJobId}/${format}`)
            .then(response => {
                if (!response.ok) throw new Error('Download failed');
                return response.blob();
            })
            .then(blob => {
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `transcript.${format}`;
                a.click();
                window.URL.revokeObjectURL(url);
                toast.success(`${format.toUpperCase()} downloaded`);
            })
            .catch(error => {
                toast.error('Download failed: ' + error.message);
            })
            .finally(() => {
                const btn = document.querySelector(`.export-btn[data-format="${format}"]`);
                if (btn) {
                    btn.innerHTML = originalText;
                    btn.disabled = false;
                }
            });
    };

    window.copySentence = function(index) {
        const sentences = document.querySelectorAll('.sentence-item');
        const item = sentences[index];
        if (!item) return;

        const text = item.querySelector('.sentence-text').textContent;
        navigator.clipboard.writeText(text).then(() => {
            toast.success('Sentence copied to clipboard');
        }).catch(() => {
            toast.error('Failed to copy');
        });
    };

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
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            // Check for job ID in URL
            const urlParams = new URLSearchParams(window.location.search);
            const jobId = urlParams.get('job');
            if (jobId) {
                loadJob(jobId);
            }
        });
    } else {
        const urlParams = new URLSearchParams(window.location.search);
        const jobId = urlParams.get('job');
        if (jobId) {
            loadJob(jobId);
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
        const progressContainer = document.getElementById('transcribe-progress');
        if (progressContainer) progressContainer.style.display = 'block';

        updateProgress(job);

        if (job.status === 'completed') {
            showResults(job);
        } else if (job.status === 'failed') {
            showError(job.error || 'Transcription failed');
        } else {
            startPolling(job.job_id);
        }
    }

    function updateProgress(job) {
        const progressFill = document.getElementById('transcribe-progress-fill');
        const progressText = document.getElementById('transcribe-progress-text');
        const stageText = document.getElementById('transcribe-stage');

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
        if (window.jobPoller) {
            window.jobPoller.stop();
        }

        window.jobPoller = new Poller(`/api/jobs/${jobId}/status`, {
            interval: 1000,
            maxInterval: 5000,
            backoff: 1.5,
            onStatus: (data) => {
                updateProgress(data);

                if (data.status === 'completed') {
                    window.jobPoller.stop();
                    showResults(data);
                } else if (data.status === 'failed' || data.status === 'cancelled') {
                    window.jobPoller.stop();
                    showError(data.error || 'Job failed');
                }
            },
            onError: (error) => {
                toast.error('Polling error: ' + error.message);
            }
        });

        window.jobPoller.start();
    }

    function showResults(job) {
        window.currentJobId = job.job_id;

        const progressContainer = document.getElementById('transcribe-progress');
        if (progressContainer) progressContainer.style.display = 'none';

        const resultsContainer = document.getElementById('transcribe-results');
        if (resultsContainer) resultsContainer.style.display = 'block';

        renderSentences(job.result?.sentences || []);
        renderExports(job.result?.exports || {});
    }

    function showError(message) {
        const progressContainer = document.getElementById('transcribe-progress');
        if (progressContainer) progressContainer.style.display = 'none';

        const resultsContainer = document.getElementById('transcribe-results');
        if (resultsContainer) {
            resultsContainer.style.display = 'block';
            resultsContainer.innerHTML = `
                <div class="card" style="border-color: var(--color-error);">
                    <div class="card-header">
                        <h3 class="card-title" style="color: var(--color-error);">Transcription Failed</h3>
                    </div>
                    <div class="p-4">
                        <p style="color: var(--color-error);">${escapeHtml(message)}</p>
                        <button class="btn btn-primary mt-3" onclick="window.location.reload()">Try Again</button>
                    </div>
                </div>
            `;
        }
    }
})();