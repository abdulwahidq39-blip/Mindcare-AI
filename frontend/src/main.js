// ============================================================
// MindCare AI — Patient Frontend & Conversational Chatbot
// Main Application Coordinator & Psychiatric Intake Flow
// ============================================================

import './style.css';
import {
  checkGatewayHealth,
  sendChatMessage,
  submitPHQ9Assessment,
  submitGAD7Assessment
} from './api.js';
import { AssessmentController } from './assessments.js';
import { SomaticBreathingController } from './exercises.js';
import { VoiceInputController } from './voice.js';
import { DashboardController } from './dashboard.js';

// DOM References
const chatMessagesContainer = document.getElementById('chatMessagesContainer');
const chatInput = document.getElementById('chatInput');
const sendBtn = document.getElementById('sendBtn');
const typingIndicator = document.getElementById('typingIndicator');

// Right Metrics Panel References
const liveDiagStatus = document.getElementById('liveDiagStatus');
const diagConditionBadge = document.getElementById('diagConditionBadge');
const confidenceBar = document.getElementById('confidenceBar');
const confidenceText = document.getElementById('confidenceText');
const diagSeverityPill = document.getElementById('diagSeverityPill');
const diagPolyvagalPill = document.getElementById('diagPolyvagalPill');
const zoneVentral = document.getElementById('zoneVentral');
const zoneSympathetic = document.getElementById('zoneSympathetic');
const zoneDorsal = document.getElementById('zoneDorsal');

// Consultation Intake Phase Trackers
const intakePhasePill = document.getElementById('intakePhasePill');
const pillStage1 = document.getElementById('pillStage1');
const pillStage2 = document.getElementById('pillStage2');
const pillStage3 = document.getElementById('pillStage3');
const pillStage4 = document.getElementById('pillStage4');
const phaseDescriptionText = document.getElementById('phaseDescriptionText');
const criteriaStatusBadge = document.getElementById('criteriaStatusBadge');

// In-Chat Criteria Meters
const phq9ScoreVal = document.getElementById('phq9ScoreVal');
const phq9MeterFill = document.getElementById('phq9MeterFill');
const phq9Label = document.getElementById('phq9Label');
const gad7ScoreVal = document.getElementById('gad7ScoreVal');
const gad7MeterFill = document.getElementById('gad7MeterFill');
const gad7Label = document.getElementById('gad7Label');

// Welcome Card Flow Steps
const flowStep1Badge = document.getElementById('flowStep1Badge');
const flowStep2Badge = document.getElementById('flowStep2Badge');
const flowStep3Badge = document.getElementById('flowStep3Badge');

// Header Status
const statusDot = document.getElementById('statusDot');
const statusLabelText = document.getElementById('statusLabelText');
const statusLatencyText = document.getElementById('statusLatencyText');

// Emergency elements
const emergencyBanner = document.getElementById('emergencyBanner');
const dismissEmergencyBtn = document.getElementById('dismissEmergencyBtn');
const navEmergencyBtn = document.getElementById('navEmergencyBtn');
const crisisAlertModal = document.getElementById('crisisAlertModal');
const closeCrisisModalBtn = document.getElementById('closeCrisisModalBtn');

// Nav Buttons
const navBreathingBtn = document.getElementById('navBreathingBtn');
const launchSighBtn = document.getElementById('launchSighBtn');

// Disclaimer Modal elements
const navDisclaimerBtn = document.getElementById('navDisclaimerBtn');
const disclaimerModal = document.getElementById('disclaimerModal');
const closeDisclaimerModalBtn = document.getElementById('closeDisclaimerModalBtn');
const acknowledgeDisclaimerBtn = document.getElementById('acknowledgeDisclaimerBtn');

// Instantiate Breathing Controller
const breathingCtrl = new SomaticBreathingController((completedCycles) => {
  appendBotMessage({
    bot_response: `Excellent work! You completed **${completedCycles} cycles** of the Physiological Sigh. Your vagal brake is activated, signaling to your brainstem that you are physically safe. Notice the natural release in your muscles.`,
    analysis: {
      detected_condition: 'Somatic Reset Complete',
      confidence: 1.0,
      severity: 'MILD',
      polyvagal_state: 'VENTRAL_VAGAL'
    },
    treatment_plan: {
      framework: 'Polyvagal Somatics',
      intervention_type: 'DOWN_REGULATION',
      exercise: null,
      recommended_video: null
    },
    crisis_flag: false
  });
  updateDiagnosticPanel({
    detected_condition: 'Regulated Baseline',
    confidence: 0.96,
    severity: 'MILD',
    polyvagal_state: 'VENTRAL_VAGAL'
  }, 3);
});

// Voice Controller
const voiceCtrl = new VoiceInputController(chatInput, (transcript) => {
  if (transcript.trim()) {
    handleSendMessage(transcript.trim());
  }
});

// Dashboard Controller
const dashboardCtrl = new DashboardController();

// ============================================================
// Event Bindings
// ============================================================
function initApp() {
  // Chat send triggers
  sendBtn.addEventListener('click', () => {
    const text = chatInput.value.trim();
    if (text) handleSendMessage(text);
  });

  chatInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      const text = chatInput.value.trim();
      if (text) handleSendMessage(text);
    }
  });

  // Auto-resize chat textarea
  chatInput.addEventListener('input', () => {
    chatInput.style.height = 'auto';
    chatInput.style.height = Math.min(chatInput.scrollHeight, 140) + 'px';
  });

  // Modals launch
  if (navBreathingBtn) {
    navBreathingBtn.addEventListener('click', () => breathingCtrl.showModal());
  }
  if (launchSighBtn) {
    launchSighBtn.addEventListener('click', () => breathingCtrl.showModal());
  }

  // Emergency triggers
  if (navEmergencyBtn) {
    navEmergencyBtn.addEventListener('click', () => {
      crisisAlertModal.classList.remove('hidden');
    });
  }
  if (closeCrisisModalBtn) {
    closeCrisisModalBtn.addEventListener('click', () => {
      crisisAlertModal.classList.add('hidden');
    });
  }
  if (crisisAlertModal) {
    crisisAlertModal.addEventListener('click', (e) => {
      if (e.target === crisisAlertModal) crisisAlertModal.classList.add('hidden');
    });
  }
  if (dismissEmergencyBtn) {
    dismissEmergencyBtn.addEventListener('click', () => {
      emergencyBanner.classList.add('hidden');
    });
  }

  // Disclaimer Modal triggers
  if (navDisclaimerBtn) {
    navDisclaimerBtn.addEventListener('click', () => {
      disclaimerModal.classList.remove('hidden');
    });
  }
  if (closeDisclaimerModalBtn) {
    closeDisclaimerModalBtn.addEventListener('click', () => {
      disclaimerModal.classList.add('hidden');
    });
  }
  if (acknowledgeDisclaimerBtn) {
    acknowledgeDisclaimerBtn.addEventListener('click', () => {
      disclaimerModal.classList.add('hidden');
    });
  }
  if (disclaimerModal) {
    disclaimerModal.addEventListener('click', (e) => {
      if (e.target === disclaimerModal) disclaimerModal.classList.add('hidden');
    });
  }

  // Health poll
  runHealthCheck();
  setInterval(runHealthCheck, 8000);
}

// Health Check Runner
async function runHealthCheck() {
  const result = await checkGatewayHealth();
  if (result.online) {
    statusDot.className = 'status-dot online';
    statusLabelText.textContent = 'Connected (:8001)';
    statusLatencyText.textContent = `${result.latency}ms`;
  } else {
    statusDot.className = 'status-dot';
    statusLabelText.textContent = 'Active (Psychiatric Intake Engine)';
    statusLatencyText.textContent = `Local 0ms`;
  }
}

// ============================================================
// Message Handling & Transmission
// ============================================================
async function handleSendMessage(text) {
  chatInput.value = '';
  chatInput.style.height = 'auto';

  // 1. Render User Message
  appendUserMessage(text);

  // 2. Show Typing Indicator & disable send button
  typingIndicator.classList.remove('hidden');
  sendBtn.disabled = true;
  chatMessagesContainer.scrollTop = chatMessagesContainer.scrollHeight;

  try {
    // 3. Request API (Communicates with gateway or local psychiatric intake engine)
    const response = await sendChatMessage(text);
    const data = response.data;

    // 4. Render Bot Response
    appendBotMessage(data);

    // 5. Update Diagnostic Panel & Consultation Stages
    if (data.analysis) {
      updateDiagnosticPanel(data.analysis, data.stage_number || 1, data.stage_label);
    }

    // 6. Handle Crisis Alert
    if (data.crisis_flag) {
      emergencyBanner.classList.remove('hidden');
      if (crisisAlertModal) crisisAlertModal.classList.remove('hidden');
    }
  } catch (err) {
    console.error('Chat processing error:', err);
  } finally {
    typingIndicator.classList.add('hidden');
    sendBtn.disabled = false;
    chatMessagesContainer.scrollTop = chatMessagesContainer.scrollHeight;
  }
}

// ============================================================
// UI Renderers
// ============================================================
function appendUserMessage(text) {
  const msgCard = document.createElement('div');
  msgCard.className = 'message-card user';

  const bubble = document.createElement('div');
  bubble.className = 'user-bubble';
  bubble.textContent = text;

  const meta = document.createElement('div');
  meta.className = 'message-meta';
  meta.textContent = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

  msgCard.appendChild(bubble);
  msgCard.appendChild(meta);
  chatMessagesContainer.appendChild(msgCard);
  chatMessagesContainer.scrollTop = chatMessagesContainer.scrollHeight;
}

function appendBotMessage(data) {
  const msgCard = document.createElement('div');
  msgCard.className = 'message-card bot';

  // Header with avatar and framework
  const headerMeta = document.createElement('div');
  headerMeta.className = 'bot-header-meta';

  const avatar = document.createElement('div');
  avatar.className = 'bot-avatar';
  avatar.textContent = '🧠';

  const name = document.createElement('span');
  name.className = 'bot-name';
  name.textContent = 'MindCare Clinical AI';

  headerMeta.appendChild(avatar);
  headerMeta.appendChild(name);

  if (data.treatment_plan?.framework) {
    const fwBadge = document.createElement('span');
    fwBadge.className = 'bot-framework-badge';
    fwBadge.textContent = data.treatment_plan.framework;
    headerMeta.appendChild(fwBadge);
  }

  // Bubble
  const bubble = document.createElement('div');
  bubble.className = 'bot-bubble';

  // Format message text with linebreaks and bold
  const formattedHtml = formatBotResponse(data.bot_response);
  const textContainer = document.createElement('div');
  textContainer.innerHTML = formattedHtml;
  bubble.appendChild(textContainer);

  // Diagnostic mini pills inside bubble
  if (data.analysis && data.stage_number && data.stage_number >= 3) {
    const pillBar = document.createElement('div');
    pillBar.className = 'bot-diagnostic-pillbar';

    const condPill = document.createElement('span');
    condPill.className = 'diag-pill-item condition';
    condPill.innerHTML = `Condition: <strong>${data.analysis.detected_condition}</strong> (${Math.round((data.analysis.confidence || 0.9) * 100)}%)`;
    pillBar.appendChild(condPill);

    const sevPill = document.createElement('span');
    sevPill.className = `diag-pill-item severity-${data.analysis.severity}`;
    sevPill.textContent = `Severity: ${data.analysis.severity}`;
    pillBar.appendChild(sevPill);

    const polyState = data.analysis.polyvagal_state || 'VENTRAL_VAGAL';
    const polyPill = document.createElement('span');
    polyPill.className = `diag-pill-item poly-${polyState.toLowerCase().replace('_', '-')}`;
    polyPill.textContent = `Autonomic: ${polyState}`;
    pillBar.appendChild(polyPill);

    bubble.appendChild(pillBar);
  }

  // Interactive Coping Exercise Card (Only rendered on Stage 3+ when clear diagnosis is established)
  if (data.treatment_plan?.exercise && data.treatment_plan.exercise.steps?.length) {
    const exerciseCard = createInteractiveExerciseCard(data.treatment_plan.exercise);
    bubble.appendChild(exerciseCard);
  }

  // ByeByePanic / Video Recommendation Card (Only rendered on Stage 3+)
  if (data.treatment_plan?.recommended_video && data.treatment_plan.recommended_video.title) {
    const videoCard = createVideoCard(data.treatment_plan.recommended_video);
    bubble.appendChild(videoCard);
  }

  msgCard.appendChild(headerMeta);
  msgCard.appendChild(bubble);

  const meta = document.createElement('div');
  meta.className = 'message-meta';
  meta.textContent = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  msgCard.appendChild(meta);

  chatMessagesContainer.appendChild(msgCard);
  chatMessagesContainer.scrollTop = chatMessagesContainer.scrollHeight;
}

// Interactive Exercise Card Builder
function createInteractiveExerciseCard(exercise) {
  const card = document.createElement('div');
  card.className = 'interactive-exercise-card';

  const header = document.createElement('div');
  header.className = 'exercise-header';

  const title = document.createElement('div');
  title.className = 'exercise-title';
  title.innerHTML = `<span>🛠️</span> <span>${exercise.title}</span>`;

  const tag = document.createElement('span');
  tag.className = 'exercise-framework-tag';
  tag.textContent = exercise.framework || 'Somatic Intervention';

  header.appendChild(title);
  header.appendChild(tag);
  card.appendChild(header);

  // Steps with interactive checkmarks
  const stepsList = document.createElement('div');
  stepsList.className = 'exercise-steps-list';

  exercise.steps.forEach((stepText) => {
    const stepRow = document.createElement('label');
    stepRow.className = 'exercise-step-row';

    const check = document.createElement('input');
    check.type = 'checkbox';
    check.className = 'step-check';
    check.addEventListener('change', () => {
      if (check.checked) {
        stepRow.style.opacity = '0.6';
        stepRow.style.textDecoration = 'line-through';
      } else {
        stepRow.style.opacity = '1';
        stepRow.style.textDecoration = 'none';
      }
    });

    const text = document.createElement('span');
    text.textContent = stepText;

    stepRow.appendChild(check);
    stepRow.appendChild(text);
    stepsList.appendChild(stepRow);
  });
  card.appendChild(stepsList);

  // Reflection Prompt
  if (exercise.reflection_prompt) {
    const refl = document.createElement('div');
    refl.className = 'exercise-reflection';
    refl.innerHTML = `<strong>Reflection:</strong> ${exercise.reflection_prompt}`;
    card.appendChild(refl);
  }

  // Action Footer
  const footer = document.createElement('div');
  footer.className = 'exercise-action-footer';

  const btn = document.createElement('button');
  btn.className = 'btn-mini-practice';
  btn.innerHTML = `<span>🫁 Open Interactive Guide</span>`;
  btn.addEventListener('click', () => {
    breathingCtrl.showModal();
  });

  footer.appendChild(btn);
  card.appendChild(footer);

  return card;
}

// Curated Video Card Builder
function createVideoCard(video) {
  const card = document.createElement('div');
  card.className = 'video-recommendation-card';

  const header = document.createElement('div');
  header.className = 'video-card-header';

  const channelBadge = document.createElement('span');
  channelBadge.className = 'video-channel-badge';
  channelBadge.innerHTML = `▶ ${video.channel || 'ByeByePanic'}`;

  const topic = document.createElement('span');
  topic.style.fontSize = '0.75rem';
  topic.style.color = '#94a3b8';
  topic.textContent = video.topic || 'Anxiety Recovery';

  header.appendChild(channelBadge);
  header.appendChild(topic);
  card.appendChild(header);

  const titleLink = document.createElement('a');
  titleLink.className = 'video-title-link';
  titleLink.href = video.url || 'https://www.youtube.com/@byebyepanic';
  titleLink.target = '_blank';
  titleLink.rel = 'noopener noreferrer';
  titleLink.innerHTML = `${video.title} <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>`;
  card.appendChild(titleLink);

  if (video.key_takeaway) {
    const takeaway = document.createElement('div');
    takeaway.className = 'video-takeaway-box';
    takeaway.innerHTML = `<strong>Key Clinical Takeaway:</strong> "${video.key_takeaway}"`;
    card.appendChild(takeaway);
  }

  const actionLink = document.createElement('a');
  actionLink.className = 'video-link-action';
  actionLink.href = video.url || 'https://www.youtube.com/@byebyepanic';
  actionLink.target = '_blank';
  actionLink.rel = 'noopener noreferrer';
  actionLink.innerHTML = `<span>Watch on YouTube</span> <span>&rarr;</span>`;
  card.appendChild(actionLink);

  return card;
}

// Update Right Metrics Panel & Consultation Stages
function updateDiagnosticPanel(analysis, stageNumber = 1, stageLabel) {
  // Update Intake Stage Pills
  if (intakePhasePill) {
    intakePhasePill.textContent = stageLabel || (stageNumber === 1 ? 'STAGE 1: INTAKE' : stageNumber === 2 ? 'STAGE 2: CRITERIA' : 'STAGE 3: TREATMENT');
  }

  [pillStage1, pillStage2, pillStage3, pillStage4].forEach(p => {
    if (p) p.className = 'stage-step-pill';
  });

  if (stageNumber === 1) {
    if (pillStage1) pillStage1.classList.add('active');
    if (phaseDescriptionText) {
      phaseDescriptionText.textContent = "Actively exploring chief complaint, symptom onset, and somatic sensations through empathetic clinical inquiry.";
    }
    if (flowStep1Badge) flowStep1Badge.classList.add('active');
    if (flowStep2Badge) flowStep2Badge.classList.remove('active');
    if (flowStep3Badge) flowStep3Badge.classList.remove('active');
    if (liveDiagStatus) liveDiagStatus.textContent = 'EXPLORING';
  } else if (stageNumber === 2) {
    if (pillStage1) pillStage1.classList.add('completed');
    if (pillStage2) pillStage2.classList.add('active');
    if (phaseDescriptionText) {
      phaseDescriptionText.textContent = "Screening specific DSM-5, GAD-7, and PHQ-9 criteria conversationally within chat.";
    }
    if (flowStep1Badge) flowStep1Badge.classList.add('completed');
    if (flowStep2Badge) flowStep2Badge.classList.add('active');
    if (flowStep3Badge) flowStep3Badge.classList.remove('active');
    if (liveDiagStatus) liveDiagStatus.textContent = 'SCREENING';
  } else if (stageNumber === 3) {
    if (pillStage1) pillStage1.classList.add('completed');
    if (pillStage2) pillStage2.classList.add('completed');
    if (pillStage3) pillStage3.classList.add('active');
    if (phaseDescriptionText) {
      phaseDescriptionText.textContent = "Clinical formulation verified: presenting case synthesis, somatic intervention, and curated video resources.";
    }
    if (flowStep1Badge) flowStep1Badge.classList.add('completed');
    if (flowStep2Badge) flowStep2Badge.classList.add('completed');
    if (flowStep3Badge) flowStep3Badge.classList.add('active');
    if (liveDiagStatus) liveDiagStatus.textContent = 'FORMULATED';
  } else {
    if (pillStage1) pillStage1.classList.add('completed');
    if (pillStage2) pillStage2.classList.add('completed');
    if (pillStage3) pillStage3.classList.add('completed');
    if (pillStage4) pillStage4.classList.add('active');
    if (phaseDescriptionText) {
      phaseDescriptionText.textContent = "Active psychiatric practice & neuroplastic retraining: integrating somatic regulation and eliminating safety behaviors.";
    }
    if (flowStep1Badge) flowStep1Badge.classList.add('completed');
    if (flowStep2Badge) flowStep2Badge.classList.add('completed');
    if (flowStep3Badge) flowStep3Badge.classList.add('active');
    if (liveDiagStatus) liveDiagStatus.textContent = 'ACTIVE CARE';
  }

  // Update Diagnostic Card
  if (diagConditionBadge && analysis.detected_condition) {
    diagConditionBadge.textContent = analysis.detected_condition;
  }

  const conf = Math.round((analysis.confidence || 0.35) * 100);
  if (confidenceBar) {
    confidenceBar.style.setProperty('--conf-width', `${conf}%`);
  }
  if (confidenceText) {
    confidenceText.textContent = `${conf}%`;
  }

  if (diagSeverityPill && analysis.severity) {
    diagSeverityPill.textContent = analysis.severity;
    diagSeverityPill.className = `severity-pill ${analysis.severity}`;
  }

  const polyState = analysis.polyvagal_state || 'VENTRAL_VAGAL';
  if (diagPolyvagalPill) {
    diagPolyvagalPill.textContent = polyState;
    diagPolyvagalPill.className = `polyvagal-pill ${polyState}`;
  }

  // Update Visual Polyvagal Gauge Highlights
  [zoneVentral, zoneSympathetic, zoneDorsal].forEach(z => z?.classList.remove('active'));

  if (polyState === 'VENTRAL_VAGAL') {
    zoneVentral?.classList.add('active');
  } else if (polyState === 'SYMPATHETIC') {
    zoneSympathetic?.classList.add('active');
  } else if (polyState === 'DORSAL_VAGAL') {
    zoneDorsal?.classList.add('active');
  }

  // Update In-Chat Screened Scorecard Meters
  if (analysis.phq9_estimate !== undefined && phq9ScoreVal) {
    phq9ScoreVal.textContent = `${analysis.phq9_estimate} / 27`;
    if (phq9MeterFill) {
      const pct = Math.min(100, Math.round((analysis.phq9_estimate / 27) * 100));
      phq9MeterFill.style.width = `${pct}%`;
    }
    if (phq9Label) {
      phq9Label.textContent = `In-chat assessment: ${analysis.phq9_estimate >= 15 ? 'Moderate-Severe' : analysis.phq9_estimate >= 10 ? 'Moderate' : analysis.phq9_estimate >= 5 ? 'Mild' : 'Screening...'}`;
    }
  }

  if (analysis.gad7_estimate !== undefined && gad7ScoreVal) {
    gad7ScoreVal.textContent = `${analysis.gad7_estimate} / 21`;
    if (gad7MeterFill) {
      const pct = Math.min(100, Math.round((analysis.gad7_estimate / 21) * 100));
      gad7MeterFill.style.width = `${pct}%`;
    }
    if (gad7Label) {
      gad7Label.textContent = `In-chat assessment: ${analysis.gad7_estimate >= 15 ? 'Severe' : analysis.gad7_estimate >= 10 ? 'Moderate' : analysis.gad7_estimate >= 5 ? 'Mild' : 'Screening...'}`;
    }
  }
}

// Markdown Formatter Helper
function formatBotResponse(text) {
  if (!text) return '';
  return text
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.*?)\*/g, '<em>$1</em>')
    .replace(/\n\n/g, '</p><p>')
    .replace(/\n/g, '<br/>')
    .replace(/^/, '<p>')
    .replace(/$/, '</p>');
}

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', initApp);
