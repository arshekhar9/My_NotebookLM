const API_URL = '/api';

let currentSessionId = null;

// DOM references
let uploadSection, uploadZone, fileInput, browseBtn, uploadStatus;
let summarySection, summaryDocName, summaryText, replaceDocBtn;
let chatSection, chatMessages, chatInput, sendButton;
let themeToggle;
let infographicBtn, infographicModal, infographicContent, closeModal;

document.addEventListener('DOMContentLoaded', () => {
  uploadSection  = document.getElementById('uploadSection');
  uploadZone     = document.getElementById('uploadZone');
  fileInput      = document.getElementById('fileInput');
  browseBtn      = document.getElementById('browseBtn');
  uploadStatus   = document.getElementById('uploadStatus');
  summarySection = document.getElementById('summarySection');
  summaryDocName = document.getElementById('summaryDocName');
  summaryText    = document.getElementById('summaryText');
  replaceDocBtn  = document.getElementById('replaceDocBtn');
  chatSection    = document.getElementById('chatSection');
  chatMessages   = document.getElementById('chatMessages');
  chatInput      = document.getElementById('chatInput');
  sendButton        = document.getElementById('sendButton');
  themeToggle       = document.getElementById('themeToggle');
  infographicBtn    = document.getElementById('infographicBtn');
  infographicModal  = document.getElementById('infographicModal');
  infographicContent = document.getElementById('infographicContent');
  closeModal        = document.getElementById('closeModal');

  setupEventListeners();
  initializeTheme();
  checkExistingDocument();
});

// ── Event Listeners ────────────────────────────────────────

function setupEventListeners() {
  browseBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    fileInput.click();
  });

  uploadZone.addEventListener('click', () => fileInput.click());
  uploadZone.addEventListener('keypress', (e) => {
    if (e.key === 'Enter' || e.key === ' ') fileInput.click();
  });

  fileInput.addEventListener('change', () => {
    if (fileInput.files && fileInput.files[0]) {
      handleFileSelected(fileInput.files[0]);
    }
  });

  uploadZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadZone.classList.add('drag-over');
  });
  uploadZone.addEventListener('dragleave', () => uploadZone.classList.remove('drag-over'));
  uploadZone.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadZone.classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (file) handleFileSelected(file);
  });

  replaceDocBtn.addEventListener('click', showUploadZone);

  sendButton.addEventListener('click', sendMessage);
  chatInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });

  themeToggle.addEventListener('click', toggleTheme);

  infographicBtn.addEventListener('click', generateInfographic);
  closeModal.addEventListener('click', closeInfographicModal);
  infographicModal.addEventListener('click', (e) => {
    if (e.target === infographicModal) closeInfographicModal();
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !infographicModal.hidden) closeInfographicModal();
  });
}

// ── File Upload ────────────────────────────────────────────

async function handleFileSelected(file) {
  const allowedExtensions = ['.pdf', '.pptx', '.docx', '.doc'];
  const ext = file.name.substring(file.name.lastIndexOf('.')).toLowerCase();

  if (!allowedExtensions.includes(ext)) {
    showUploadStatus(`Unsupported file type. Please upload a PDF, PPTX, or DOCX file.`, 'error');
    return;
  }

  // Show uploading state
  setUploadingState(true);
  showUploadStatus('<span class="spinner"></span> Processing your document…');

  const formData = new FormData();
  formData.append('file', file);

  try {
    const response = await fetch(`${API_URL}/upload`, {
      method: 'POST',
      body: formData,
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || 'Upload failed.');
    }

    currentSessionId = null;
    displaySummary(data.summary, data.doc_name);
    showChatSection();
    clearChatMessages();
    addMessage(`Document loaded! I've read **${escapeHtml(data.doc_name)}** (${data.chunk_count} passages indexed). Ask me anything about it.`, 'assistant');

  } catch (err) {
    showUploadStatus(err.message || 'Upload failed. Please try again.', 'error');
    setUploadingState(false);
  }
}

function setUploadingState(uploading) {
  uploadZone.style.pointerEvents = uploading ? 'none' : '';
  uploadZone.style.opacity = uploading ? '0.6' : '';
  fileInput.value = '';
}

function showUploadStatus(html, type = '') {
  uploadStatus.innerHTML = html;
  uploadStatus.className = `upload-status${type ? ' ' + type : ''}`;
  uploadStatus.hidden = false;
}

// ── UI State ───────────────────────────────────────────────

function displaySummary(summaryMarkdown, docName) {
  summaryDocName.textContent = docName;
  summaryText.innerHTML = marked.parse(summaryMarkdown);
  summarySection.hidden = false;
}

function showChatSection() {
  uploadSection.hidden = true;
  chatSection.hidden = false;
  chatInput.disabled = false;
  sendButton.disabled = false;
  chatInput.focus();
}

function showUploadZone() {
  summarySection.hidden = true;
  chatSection.hidden = true;
  uploadSection.hidden = false;
  uploadStatus.hidden = true;
  setUploadingState(false);
  clearChatMessages();
  currentSessionId = null;
}

function clearChatMessages() {
  chatMessages.innerHTML = '';
}

// ── Chat ───────────────────────────────────────────────────

async function sendMessage() {
  const query = chatInput.value.trim();
  if (!query) return;

  chatInput.value = '';
  chatInput.disabled = true;
  sendButton.disabled = true;

  addMessage(query, 'user');

  const loadingEl = createLoadingMessage();
  chatMessages.appendChild(loadingEl);
  scrollToBottom();

  try {
    const response = await fetch(`${API_URL}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, session_id: currentSessionId }),
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || 'Something went wrong.');
    }

    currentSessionId = data.session_id;
    loadingEl.remove();
    addMessage(data.answer, 'assistant', data.sources);

  } catch (err) {
    loadingEl.remove();
    addMessage(`Error: ${err.message}`, 'assistant');
  } finally {
    chatInput.disabled = false;
    sendButton.disabled = false;
    chatInput.focus();
  }
}

function addMessage(content, type, sources = []) {
  const messageDiv = document.createElement('div');
  messageDiv.className = `message ${type}`;

  const contentDiv = document.createElement('div');
  contentDiv.className = 'message-content';

  if (type === 'assistant') {
    contentDiv.innerHTML = marked.parse(content);
  } else {
    contentDiv.textContent = content;
  }

  messageDiv.appendChild(contentDiv);

  if (sources && sources.length > 0) {
    const sourcesDiv = document.createElement('div');
    sourcesDiv.className = 'sources-container';
    sources.forEach((s) => {
      const badge = document.createElement('span');
      badge.className = 'source-badge';
      badge.textContent = s.text || `Passage ${s.chunk_index + 1}`;
      sourcesDiv.appendChild(badge);
    });
    messageDiv.appendChild(sourcesDiv);
  }

  chatMessages.appendChild(messageDiv);
  scrollToBottom();
}

function createLoadingMessage() {
  const div = document.createElement('div');
  div.className = 'message assistant loading';
  div.innerHTML = `
    <div class="message-content">
      <div class="loading-dot"></div>
      <div class="loading-dot"></div>
      <div class="loading-dot"></div>
    </div>`;
  return div;
}

function scrollToBottom() {
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

// ── Page Refresh Recovery ──────────────────────────────────

async function checkExistingDocument() {
  try {
    const response = await fetch(`${API_URL}/status`);
    if (!response.ok) return;
    const data = await response.json();
    if (data.has_document) {
      const summary = data.summary || '_Summary not available. Ask me questions about the document._';
      const docName = data.doc_name || 'Previously loaded document';
      displaySummary(summary, docName);
      showChatSection();
      addMessage('Your previously uploaded document is still loaded. Ask me anything about it!', 'assistant');
    }
  } catch (_) {
    // Server not ready yet — ignore
  }
}

// ── Infographic ────────────────────────────────────────────

async function generateInfographic() {
  infographicContent.innerHTML = `
    <div class="infographic-loading">
      <span class="spinner"></span> Generating infographic…
    </div>`;
  infographicModal.hidden = false;
  infographicBtn.disabled = true;

  try {
    const response = await fetch(`${API_URL}/infographic`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || 'Failed to generate infographic.');
    renderInfographic(data);
  } catch (err) {
    infographicContent.innerHTML = `<div class="infographic-loading" style="color:#f87171">Error: ${escapeHtml(err.message)}</div>`;
  } finally {
    infographicBtn.disabled = false;
  }
}

function renderInfographic(data) {
  const themesHtml = (data.key_themes || []).map(t => `
    <div class="theme-card">
      <div class="theme-emoji">${escapeHtml(t.emoji)}</div>
      <div class="theme-title">${escapeHtml(t.title)}</div>
      <div class="theme-desc">${escapeHtml(t.description)}</div>
    </div>`).join('');

  const factsHtml = (data.key_facts || []).map((f, i) => `
    <div class="fact-item">
      <span class="fact-number">${i + 1}</span>
      <span>${escapeHtml(f)}</span>
    </div>`).join('');

  infographicContent.innerHTML = `
    <div class="infographic-header">
      <span class="infographic-type-badge">${escapeHtml(data.document_type)}</span>
      <h2 class="infographic-title">${escapeHtml(data.title)}</h2>
      <p class="infographic-topic">${escapeHtml(data.main_topic)}</p>
    </div>

    <hr class="infographic-divider" />

    <div>
      <div class="infographic-themes-title">Key Themes</div>
      <div class="infographic-themes">${themesHtml}</div>
    </div>

    <hr class="infographic-divider" />

    <div>
      <div class="infographic-facts-title">Key Facts &amp; Findings</div>
      <div class="infographic-facts">${factsHtml}</div>
    </div>

    <hr class="infographic-divider" />

    <div class="infographic-takeaway">
      <div class="takeaway-label">Key Takeaway</div>
      <div class="takeaway-text">${escapeHtml(data.takeaway)}</div>
    </div>`;
}

function closeInfographicModal() {
  infographicModal.hidden = true;
}

// ── Theme ──────────────────────────────────────────────────

function initializeTheme() {
  const saved = localStorage.getItem('theme') || 'dark';
  setTheme(saved);
}

function toggleTheme() {
  const current = document.documentElement.getAttribute('data-theme') || 'dark';
  setTheme(current === 'dark' ? 'light' : 'dark');
}

function setTheme(theme) {
  document.documentElement.setAttribute('data-theme', theme);
  document.body.setAttribute('data-theme', theme);
  localStorage.setItem('theme', theme);
  updateThemeIcon(theme);
}

function updateThemeIcon(theme) {
  const moon = document.querySelectorAll('.moon-icon');
  const sun = document.querySelectorAll('.sun-icon');
  moon.forEach((el) => (el.style.display = theme === 'dark' ? 'block' : 'none'));
  sun.forEach((el) => (el.style.display = theme === 'light' ? 'block' : 'none'));
}

// ── Utility ────────────────────────────────────────────────

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}
