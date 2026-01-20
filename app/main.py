from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse
from app.core.config import get_settings
from app.api.routes import router as api_router

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"success": False, "error": "Internal server error", "detail": str(exc) if settings.DEBUG else None},
    )


DEMO_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Marksheet Extractor</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github-dark.min.css">
    <script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js"></script>
</head>
<body class="bg-gray-900 text-gray-100 min-h-screen">
    <div class="container mx-auto px-4 py-8 max-w-6xl">
        <header class="text-center mb-8">
            <h1 class="text-4xl font-bold text-blue-400 mb-2">📄 Marksheet Extractor</h1>
            <p class="text-gray-400">AI-powered extraction of marksheet data with confidence scores</p>
        </header>

        <div class="grid md:grid-cols-2 gap-6">
            <!-- Upload Section -->
            <div class="bg-gray-800 rounded-lg p-6 shadow-lg">
                <h2 class="text-xl font-semibold mb-4 text-blue-300">Upload Marksheet</h2>
                
                <div id="dropZone" class="border-2 border-dashed border-gray-600 rounded-lg p-8 text-center hover:border-blue-500 transition-colors cursor-pointer">
                    <input type="file" id="fileInput" accept=".jpg,.jpeg,.png,.pdf" class="hidden" multiple>
                    <div class="text-gray-400">
                        <svg class="w-12 h-12 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"></path>
                        </svg>
                        <p class="mb-2">Drag & drop or click to upload</p>
                        <p class="text-sm">JPG, PNG, PDF (max 10MB)</p>
                    </div>
                </div>

                <div id="fileList" class="mt-4 space-y-2"></div>

                <button id="extractBtn" class="w-full mt-4 bg-blue-600 hover:bg-blue-700 text-white font-semibold py-3 px-6 rounded-lg disabled:opacity-50 disabled:cursor-not-allowed transition-colors" disabled>
                    Extract Data
                </button>

                <div id="loading" class="hidden mt-4 text-center">
                    <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500 mx-auto"></div>
                    <p class="mt-2 text-gray-400">Processing...</p>
                </div>
            </div>

            <!-- Preview Section -->
            <div class="bg-gray-800 rounded-lg p-6 shadow-lg">
                <h2 class="text-xl font-semibold mb-4 text-blue-300">Preview</h2>
                <div id="preview" class="bg-gray-700 rounded-lg p-4 h-64 flex items-center justify-center">
                    <p class="text-gray-500">Upload a file to preview</p>
                </div>
            </div>
        </div>

        <!-- Results Section -->
        <div id="resultsSection" class="hidden mt-8 bg-gray-800 rounded-lg p-6 shadow-lg">
            <div class="flex justify-between items-center mb-4">
                <h2 class="text-xl font-semibold text-blue-300">Extracted Data</h2>
                <button id="copyBtn" class="bg-gray-700 hover:bg-gray-600 px-4 py-2 rounded text-sm">
                    📋 Copy JSON
                </button>
            </div>
            
            <!-- Summary Cards -->
            <div id="summaryCards" class="grid md:grid-cols-3 gap-4 mb-6"></div>
            
            <!-- JSON Output -->
            <div class="bg-gray-900 rounded-lg p-4 overflow-x-auto">
                <pre><code id="jsonOutput" class="language-json text-sm"></code></pre>
            </div>
        </div>

        <!-- API Info -->
        <div class="mt-8 bg-gray-800 rounded-lg p-6 shadow-lg">
            <h2 class="text-xl font-semibold mb-4 text-blue-300">API Endpoints</h2>
            <div class="space-y-4 text-sm">
                <div class="bg-gray-700 rounded p-4">
                    <code class="text-green-400">POST</code>
                    <code class="text-gray-300 ml-2">/api/v1/extract</code>
                    <p class="text-gray-400 mt-2">Extract data from a single marksheet</p>
                </div>
                <div class="bg-gray-700 rounded p-4">
                    <code class="text-green-400">POST</code>
                    <code class="text-gray-300 ml-2">/api/v1/extract/batch</code>
                    <p class="text-gray-400 mt-2">Extract data from multiple marksheets (max 10)</p>
                </div>
                <div class="bg-gray-700 rounded p-4">
                    <code class="text-blue-400">GET</code>
                    <code class="text-gray-300 ml-2">/api/v1/health</code>
                    <p class="text-gray-400 mt-2">Health check endpoint</p>
                </div>
            </div>
            <p class="mt-4 text-gray-400">
                📚 Full API documentation: <a href="/docs" class="text-blue-400 hover:underline">/docs</a>
            </p>
        </div>
    </div>

    <script>
        const dropZone = document.getElementById('dropZone');
        const fileInput = document.getElementById('fileInput');
        const fileList = document.getElementById('fileList');
        const extractBtn = document.getElementById('extractBtn');
        const loading = document.getElementById('loading');
        const preview = document.getElementById('preview');
        const resultsSection = document.getElementById('resultsSection');
        const jsonOutput = document.getElementById('jsonOutput');
        const summaryCards = document.getElementById('summaryCards');
        const copyBtn = document.getElementById('copyBtn');

        let selectedFiles = [];

        dropZone.addEventListener('click', () => fileInput.click());
        dropZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            dropZone.classList.add('border-blue-500');
        });
        dropZone.addEventListener('dragleave', () => {
            dropZone.classList.remove('border-blue-500');
        });
        dropZone.addEventListener('drop', (e) => {
            e.preventDefault();
            dropZone.classList.remove('border-blue-500');
            handleFiles(e.dataTransfer.files);
        });
        fileInput.addEventListener('change', () => handleFiles(fileInput.files));

        function handleFiles(files) {
            selectedFiles = Array.from(files).slice(0, 10);
            updateFileList();
            updatePreview();
            extractBtn.disabled = selectedFiles.length === 0;
        }

        function updateFileList() {
            fileList.innerHTML = selectedFiles.map((f, i) => `
                <div class="flex items-center justify-between bg-gray-700 rounded p-2">
                    <span class="text-sm truncate">${f.name}</span>
                    <button onclick="removeFile(${i})" class="text-red-400 hover:text-red-300 ml-2">✕</button>
                </div>
            `).join('');
        }

        function removeFile(index) {
            selectedFiles.splice(index, 1);
            updateFileList();
            updatePreview();
            extractBtn.disabled = selectedFiles.length === 0;
        }

        function updatePreview() {
            if (selectedFiles.length === 0) {
                preview.innerHTML = '<p class="text-gray-500">Upload a file to preview</p>';
                return;
            }
            const file = selectedFiles[0];
            if (file.type.startsWith('image/')) {
                const reader = new FileReader();
                reader.onload = (e) => {
                    preview.innerHTML = `<img src="${e.target.result}" class="max-h-full max-w-full object-contain rounded">`;
                };
                reader.readAsDataURL(file);
            } else {
                preview.innerHTML = `<div class="text-center"><p class="text-4xl mb-2">📄</p><p class="text-gray-400">${file.name}</p></div>`;
            }
        }

        extractBtn.addEventListener('click', async () => {
            if (selectedFiles.length === 0) return;

            extractBtn.disabled = true;
            loading.classList.remove('hidden');
            resultsSection.classList.add('hidden');

            try {
                const formData = new FormData();
                if (selectedFiles.length === 1) {
                    formData.append('file', selectedFiles[0]);
                    const response = await fetch('/api/v1/extract', {
                        method: 'POST',
                        body: formData
                    });
                    const data = await response.json();
                    displayResults(data);
                } else {
                    selectedFiles.forEach(f => formData.append('files', f));
                    const response = await fetch('/api/v1/extract/batch', {
                        method: 'POST',
                        body: formData
                    });
                    const data = await response.json();
                    displayResults(data);
                }
            } catch (error) {
                alert('Error: ' + error.message);
            } finally {
                extractBtn.disabled = false;
                loading.classList.add('hidden');
            }
        });

        function displayResults(data) {
            resultsSection.classList.remove('hidden');
            jsonOutput.textContent = JSON.stringify(data, null, 2);
            hljs.highlightElement(jsonOutput);

            // Summary cards
            if (data.data) {
                const d = data.data;
                summaryCards.innerHTML = `
                    <div class="bg-gray-700 rounded-lg p-4">
                        <h3 class="text-sm text-gray-400 mb-1">Candidate</h3>
                        <p class="font-semibold">${d.candidate_details?.name?.value || 'N/A'}</p>
                        <p class="text-xs text-gray-500">Confidence: ${(d.candidate_details?.name?.confidence * 100).toFixed(0)}%</p>
                    </div>
                    <div class="bg-gray-700 rounded-lg p-4">
                        <h3 class="text-sm text-gray-400 mb-1">Roll Number</h3>
                        <p class="font-semibold">${d.candidate_details?.roll_number?.value || 'N/A'}</p>
                        <p class="text-xs text-gray-500">Confidence: ${(d.candidate_details?.roll_number?.confidence * 100).toFixed(0)}%</p>
                    </div>
                    <div class="bg-gray-700 rounded-lg p-4">
                        <h3 class="text-sm text-gray-400 mb-1">Result</h3>
                        <p class="font-semibold">${d.overall_result?.result?.value || 'N/A'}</p>
                        <p class="text-xs text-gray-500">Confidence: ${(d.overall_result?.result?.confidence * 100).toFixed(0)}%</p>
                    </div>
                `;
            } else if (data.results) {
                summaryCards.innerHTML = `
                    <div class="bg-gray-700 rounded-lg p-4">
                        <h3 class="text-sm text-gray-400 mb-1">Total Files</h3>
                        <p class="font-semibold text-2xl">${data.total_files}</p>
                    </div>
                    <div class="bg-green-900 rounded-lg p-4">
                        <h3 class="text-sm text-gray-400 mb-1">Successful</h3>
                        <p class="font-semibold text-2xl text-green-400">${data.successful_extractions}</p>
                    </div>
                    <div class="bg-red-900 rounded-lg p-4">
                        <h3 class="text-sm text-gray-400 mb-1">Failed</h3>
                        <p class="font-semibold text-2xl text-red-400">${data.failed_extractions}</p>
                    </div>
                `;
            }
        }

        copyBtn.addEventListener('click', () => {
            navigator.clipboard.writeText(jsonOutput.textContent);
            copyBtn.textContent = '✓ Copied!';
            setTimeout(() => copyBtn.textContent = '📋 Copy JSON', 2000);
        });
    </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
async def demo_page():
    """Serve the demo frontend page."""
    return DEMO_HTML
