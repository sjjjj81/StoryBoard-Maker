/**
 * Local Video Transcriber - Upload Module
 * Drag-and-drop file upload with validation
 */

(function() {
    'use strict';

    function initTranscribeUpload() {
        const zone = document.getElementById('transcribe-upload-zone');
        const fileInput = zone.querySelector('.upload-zone-input');
        const fileInfo = zone.querySelector('.upload-file-info');
        const fileNameEl = zone.querySelector('.upload-file-name');
        const fileSizeEl = zone.querySelector('.upload-file-size');
        const removeBtn = zone.querySelector('.upload-remove');
        const modelSelect = document.getElementById('transcribe-model');
        const submitBtn = document.getElementById('transcribe-submit');
        const form = document.getElementById('transcribe-form');

        let selectedFile = null;

        // Drag and drop
        ['dragenter', 'dragover'].forEach(event => {
            document.getElementById('transcribe-upload-zone').addEventListener(event, (e) => {
                e.preventDefault();
                e.stopPropagation();
                e.currentTarget.classList.add('drag-over');
            });
        });

        ['dragleave', 'drop'].forEach(event => {
            document.getElementById('transcribe-upload-zone').addEventListener(event, (e) => {
                e.preventDefault();
                e.stopPropagation();
                document.getElementById('transcribe-upload-zone').classList.remove('drag-over');
            });
        });

        document.getElementById('transcribe-upload-zone').addEventListener('drop', (e) => {
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                handleFile(files[0]);
            }
        });

        document.getElementById('transcribe-file-input').addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                handleFile(e.target.files[0]);
            }
        });

        function handleFile(file) {
            // Validate file type
            const allowedExtensions = ['.mp4', '.mkv', '.mov', '.avi', '.webm', '.m4v', '.mp3', '.wav', '.m4a', '.aac', '.flac', '.ogg'];
            const ext = '.' + file.name.split('.').pop().toLowerCase();
            if (!allowedExtensions.includes(ext)) {
                toast.error(`Unsupported file type. Allowed: ${['.mp4', '.mkv', '.mov', '.avi', '.webm', '.m4v', '.mp3', '.wav', '.m4a', '.aac', '.flac', '.ogg'].join(', ')}`);
                return;
            }

            // Check file size (2GB)
            const maxSize = 2 * 1024 * 1024 * 1024;
            if (e.target.files[0].size > 2 * 1024 * 1024 * 1024) {
                toast.error('File size exceeds 2 GB limit');
                return;
            }

            const fileInput = document.getElementById('transcribe-file-input');
            // Create a new FileList-like object with the file
            const dt = new DataTransfer();
            dt.items.add(file);
            fileInput.files = dt.files;

            document.getElementById('transcribe-upload-zone').classList.add('has-file');
            document.getElementById('transcribe-file-name').textContent = file.name;
            document.getElementById('transcribe-file-size').textContent = formatFileSize(file.size);
            document.querySelector('.upload-zone-content').style.display = 'none';
            document.getElementById('transcribe-file-info').style.display = 'flex';

            document.getElementById('transcribe-submit').disabled = false;
        }

        // File input change
        document.getElementById('transcribe-file-input').addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                handleFile(e.target.files[0]);
            }
        });

        // Remove file
        document.getElementById('transcribe-remove-file').addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            const fileInput = document.getElementById('transcribe-file-input');
            fileInput.value = '';
            document.getElementById('transcribe-upload-zone').classList.remove('has-file');
            document.getElementById('transcribe-submit').disabled = true;
        });

        // Form submit
        document.getElementById('transcribe-form').addEventListener('submit', async (e) => {
            e.preventDefault();

            const fileInput = document.getElementById('transcribe-file-input');
            if (!fileInput.files.length) {
                toast.error('Please select a file');
                return;
            }

            const model = document.getElementById('transcribe-model').value;
            const formData = new FormData();
            formData.append('file', fileInput.files[0]);
            formData.append('model', document.getElementById('transcribe-model').value);

            const submitBtn = document.getElementById('transcribe-submit');
            submitBtn.disabled = true;
            submitBtn.textContent = 'Starting...';

            try {
                const response = await fetch('/api/transcribe/jobs', {
                    method: 'POST',
                    body: new FormData(document.getElementById('transcribe-form'))
                });

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.error || 'Failed to create job');
                }

                toast.success('Transcription job created');
                window.location.href = `/transcribe?job=${data.job_id}`;
            } catch (error) {
                toast.error(error.message || 'Failed to create job');
                document.getElementById('transcribe-submit').disabled = false;
                document.getElementById('transcribe-submit').textContent = 'Start Transcription';
            }
        });
    }

    function initExtractUpload() {
        const zone = document.getElementById('extract-upload-zone');
        const removeBtn = document.getElementById('extract-remove-file');
        const submitBtn = document.getElementById('extract-submit');
        const intervalInput = document.getElementById('extract-interval');

        // Drag and drop
        const zone = document.getElementById('extract-upload-zone');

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
                handleExtractFile(files[0]);
            }
        });

        document.getElementById('extract-file-input').addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                handleExtractFile(e.target.files[0]);
            });
        });

        function handleExtractFile(file) {
            // Validate video format
            const allowedExtensions = ['.mp4', '.mkv', '.mov', '.avi', '.webm'];
            const ext = '.' + file.name.split('.').pop().toLowerCase();
            if (!['.mp4', '.mkv', '.mov', '.avi', '.webm'].includes(ext)) {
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

        document.getElementById('extract-file-input').addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                handleExtractFile(e.target.files[0]);
            });
        });

        document.getElementById('extract-remove-file').addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            const fileInput = document.getElementById('extract-file-input');
            fileInput.value = '';
            document.getElementById('extract-upload-zone').classList.remove('has-file');
            document.getElementById('extract-submit').disabled = true;
        });

        // Form submit
        document.getElementById('extract-form').addEventListener('submit', async (e) => {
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
        });
    }

    // Initialize on DOM ready
    document.addEventListener('DOMContentLoaded', () => {
        initTranscribeUpload();
        initExtractUpload();
    });