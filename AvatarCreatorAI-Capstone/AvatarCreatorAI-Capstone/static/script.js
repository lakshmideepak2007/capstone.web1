const promptInput = document.getElementById('prompt');
const styleInput = document.getElementById('style');
const moodInput = document.getElementById('mood');
const generateBtn = document.getElementById('generateBtn');
const avatarImage = document.getElementById('avatarImage');
const emptyState = document.getElementById('emptyState');
const loadingState = document.getElementById('loadingState');
const resultStatus = document.getElementById('resultStatus');
const message = document.getElementById('message');
const downloadBtn = document.getElementById('downloadBtn');
let currentImage = '';
let currentMode = '';
let selectedRating = 0;

promptInput.addEventListener('input', () => {
  document.getElementById('charCount').textContent = `${promptInput.value.length} / 500`;
});

document.querySelectorAll('.preset').forEach(button => {
  button.addEventListener('click', () => {
    document.querySelectorAll('.preset').forEach(item => item.classList.remove('selected'));
    button.classList.add('selected');
    promptInput.value = button.dataset.prompt;
    styleInput.value = button.dataset.style;
    document.getElementById('charCount').textContent = `${promptInput.value.length} / 500`;
  });
});

async function checkStatus() {
  try {
    const response = await fetch('/api/config');
    const config = await response.json();
    document.getElementById('aiStatus').textContent = config.ai_enabled ? 'AI image generation enabled' : 'SVG demo mode · AI key optional';
  } catch {
    document.getElementById('aiStatus').textContent = 'Generator status unavailable';
  }
}

function showMessage(text, isError = false) {
  message.textContent = text;
  message.classList.toggle('error', isError);
}

generateBtn.addEventListener('click', async () => {
  const prompt = promptInput.value.trim();
  if (!prompt) {
    showMessage('Please describe your avatar or choose one of the presets.', true);
    promptInput.focus();
    return;
  }
  generateBtn.disabled = true;
  generateBtn.innerHTML = '<span>✦</span> Creating your avatar…';
  emptyState.hidden = true;
  avatarImage.hidden = true;
  loadingState.hidden = false;
  downloadBtn.disabled = true;
  resultStatus.textContent = 'Generating…';
  showMessage('');
  try {
    const response = await fetch('/api/generate', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({prompt: `${prompt}. Mood: ${moodInput.value}.`, style: styleInput.value})
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Avatar generation failed.');
    currentImage = result.image;
    currentMode = result.mode;
    avatarImage.src = currentImage;
    avatarImage.hidden = false;
    loadingState.hidden = true;
    resultStatus.textContent = result.mode === 'ai' ? 'AI avatar generated' : 'Avatar generated (SVG demo)';
    downloadBtn.disabled = false;
    showMessage(result.message || 'Your avatar is ready.');
  } catch (error) {
    loadingState.hidden = true;
    emptyState.hidden = false;
    resultStatus.textContent = 'Could not generate';
    showMessage(error.message, true);
  } finally {
    generateBtn.disabled = false;
    generateBtn.innerHTML = '<span>✦</span> Generate my avatar <span class="btn-arrow">↗</span>';
  }
});

downloadBtn.addEventListener('click', () => {
  if (!currentImage) return;
  const extension = currentMode === 'svg' ? 'svg' : 'png';
  const link = document.createElement('a');
  link.href = currentImage;
  link.download = `avatar-creator-ai.${extension}`;
  document.body.appendChild(link);
  link.click();
  link.remove();
});

document.querySelectorAll('.rating button').forEach(button => {
  button.addEventListener('click', () => {
    selectedRating = Number(button.dataset.rating);
    document.querySelectorAll('.rating button').forEach(item => item.classList.toggle('active', Number(item.dataset.rating) <= selectedRating));
  });
});

document.getElementById('feedbackBtn').addEventListener('click', async () => {
  if (!selectedRating) { showMessage('Please select a star rating first.', true); return; }
  try {
    const response = await fetch('/api/feedback', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({rating:selectedRating})});
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Could not send feedback.');
    showMessage(result.message);
  } catch (error) { showMessage(error.message, true); }
});
checkStatus();
