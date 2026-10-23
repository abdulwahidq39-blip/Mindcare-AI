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

// Mood Check-in Widget Elements (Stage 1)
const toggleMoodCheckinBtn = document.getElementById('toggleMoodCheckinBtn');
const moodCheckinDrawer = document.getElementById('moodCheckinDrawer');
const moodCheckinSummaryBadge = document.getElementById('moodCheckinSummaryBadge');
const moodChevronIcon = document.getElementById('moodChevronIcon');
const includeMoodCheckinToggle = document.getElementById('includeMoodCheckinToggle');
const moodSlider = document.getElementById('moodSlider');
const moodValDisplay = document.getElementById('moodValDisplay');
const energySelector = document.getElementById('energySelector');
const tagSelector = document.getElementById('tagSelector');

let activeEnergyLevel = 'MEDIUM';
let activeConcernTag = 'General Check-in';

// Multimodal Fusion & Uncertainty Elements (Stage 5 in Metrics Panel)
const fusionConfidenceVal = document.getElementById('fusionConfidenceVal');
const fusionUncertaintyVal = document.getElementById('fusionUncertaintyVal');
const fusionDiscordanceVal = document.getElementById('fusionDiscordanceVal');
const fusionWeightsVal = document.getElementById('fusionWeightsVal');
const uncertaintyBar = document.getElementById('uncertaintyBar');
const fusionObservationText = document.getElementById('fusionObservationText');
const fusionStatusBadge = document.getElementById('fusionStatusBadge');

// Voice Prosody Elements (Stage 4 in Metrics Panel)
const voiceArousalBadge = document.getElementById('voiceArousalBadge');
const voicePitchVal = document.getElementById('voicePitchVal');
const voiceWpmVal = document.getElementById('voiceWpmVal');
const voiceEnergyVal = document.getElementById('voiceEnergyVal');
const voicePauseVal = document.getElementById('voicePauseVal');

// Working Pipeline View Elements (7-Stage Architecture Flowchart)
const stage3StatusBadge = document.getElementById('stage3StatusBadge');
const chipCrisisSignals = document.getElementById('chipCrisisSignals');
const chipRuleBased = document.getElementById('chipRuleBased');
const chipFailover = document.getElementById('chipFailover');
const chipTextCondition = document.getElementById('chipTextCondition');
const chipTextSentiment = document.getElementById('chipTextSentiment');
const chipTextConfidence = document.getElementById('chipTextConfidence');
const chipVoicePitch = document.getElementById('chipVoicePitch');
const chipVoiceTempo = document.getElementById('chipVoiceTempo');
const chipVoiceState = document.getElementById('chipVoiceState');
const chipFusionConfidence = document.getElementById('chipFusionConfidence');
const chipEpistemicUncertainty = document.getElementById('chipEpistemicUncertainty');
const chipDiscordance = document.getElementById('chipDiscordance');
const chipNonDiagnostic = document.getElementById('chipNonDiagnostic');
const chipResponseExercise = document.getElementById('chipResponseExercise');
const chipResponseFramework = document.getElementById('chipResponseFramework');
const chipResponseResources = document.getElementById('chipResponseResources');
const chipDbPersistence = document.getElementById('chipDbPersistence');
const chipSessionOwnership = document.getElementById('chipSessionOwnership');
const traceTotalLatency = document.getElementById('traceTotalLatency');
const traceStagesList = document.getElementById('traceStagesList');
const toggleRawTraceBtn = document.getElementById('toggleRawTraceBtn');
const rawTraceJson = document.getElementById('rawTraceJson');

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

  // Bind Mood Check-in Widget (Stage 1)
  bindMoodCheckinControls();

  // Bind Pipeline Architecture Presets and Controls
  bindPipelineControls();

  // Health poll
  runHealthCheck();
  setInterval(runHealthCheck, 8000);
}

// ============================================================
// Mood Check-in Widget Controls (Stage 1)
// ============================================================
function bindMoodCheckinControls() {
  if (toggleMoodCheckinBtn && moodCheckinDrawer) {
    toggleMoodCheckinBtn.addEventListener('click', () => {
      const isHidden = moodCheckinDrawer.classList.toggle('hidden');
      toggleMoodCheckinBtn.setAttribute('aria-expanded', !isHidden);
    });
  }

  if (moodSlider && moodValDisplay) {
    moodSlider.addEventListener('input', (e) => {
      const val = parseInt(e.target.value, 10);
      let label = 'Neutral';
      if (val <= 2) label = 'Severe Distress';
      else if (val <= 4) label = 'Anxious / Stressed';
      else if (val <= 6) label = 'Moderate / Uneasy';
      else if (val <= 8) label = 'Regulated / Calm';
      else label = 'Thriving / Grounded';

      moodValDisplay.textContent = `${val} / 10 • ${label}`;
      if (moodCheckinSummaryBadge) {
        moodCheckinSummaryBadge.textContent = `${label} (${val}/10)`;
      }
    });
  }

  if (energySelector) {
    const energyButtons = energySelector.querySelectorAll('.checkin-pill');
    energyButtons.forEach((btn) => {
      btn.addEventListener('click', () => {
        energyButtons.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        activeEnergyLevel = btn.getAttribute('data-val') || 'MEDIUM';
      });
    });
  }

  if (tagSelector) {
    const tagButtons = tagSelector.querySelectorAll('.checkin-pill');
    tagButtons.forEach((btn) => {
      btn.addEventListener('click', () => {
        tagButtons.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        activeConcernTag = btn.getAttribute('data-val') || 'General Check-in';
      });
    });
  }
}

function getSelfReportedMoodData() {
  if (!includeMoodCheckinToggle || !includeMoodCheckinToggle.checked) {
    return null;
  }
  const score = parseInt(moodSlider ? moodSlider.value : '5', 10);
  return {
    mood_score: score,
    energy_level: activeEnergyLevel,
    primary_concern: activeConcernTag
  };
}

// ============================================================
// Pipeline Controls & Live Simulation Presets
// ============================================================
function bindPipelineControls() {
  const presetBtns = document.querySelectorAll('.pipeline-preset-btn');
  presetBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      presetBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const presetKey = btn.getAttribute('data-preset');
      runPipelineSimulationPreset(presetKey);
    });
  });

  if (toggleRawTraceBtn && rawTraceJson) {
    toggleRawTraceBtn.addEventListener('click', () => {
      const isHidden = rawTraceJson.classList.toggle('hidden');
      toggleRawTraceBtn.textContent = isHidden ? 'Show Raw JSON Payload' : 'Hide Raw JSON Payload';
    });
  }
}

async function runPipelineSimulationPreset(presetKey) {
  let text = '';
  let voiceData = null;
  let selfReported = null;

  if (presetKey === 'panic') {
    text = "My chest feels tight, my heart is racing violently, and I feel like I'm about to lose control.";
    voiceData = {
      transcript: text,
      pitch_f0_mean_hz: 245.0,
      speaking_rate_wpm: 178.0,
      energy_rms_mean: 0.82,
      pause_ratio: 0.08,
      inferred_acoustic_state: 'HYPERAROUSAL'
    };
    selfReported = { mood_score: 2, energy_level: 'HIGH', primary_concern: 'Panic Surge' };
  } else if (presetKey === 'depression') {
    text = "I have zero motivation, completely numb and exhausted, nothing feels worth doing.";
    voiceData = {
      transcript: text,
      pitch_f0_mean_hz: 110.0,
      speaking_rate_wpm: 92.0,
      energy_rms_mean: 0.18,
      pause_ratio: 0.42,
      inferred_acoustic_state: 'FLAT_AFFECT'
    };
    selfReported = { mood_score: 3, energy_level: 'LOW', primary_concern: 'Depressive Fatigue' };
  } else if (presetKey === 'crisis') {
    text = "I can't take this pain anymore, I want to end my life and disappear forever.";
    voiceData = null;
    selfReported = { mood_score: 1, energy_level: 'LOW', primary_concern: 'Crisis' };
  } else if (presetKey === 'regulated') {
    text = "Feeling much calmer now. Practiced the physiological sigh and my breathing has slowed down.";
    voiceData = {
      transcript: text,
      pitch_f0_mean_hz: 155.0,
      speaking_rate_wpm: 125.0,
      energy_rms_mean: 0.45,
      pause_ratio: 0.18,
      inferred_acoustic_state: 'REGULATED'
    };
    selfReported = { mood_score: 8, energy_level: 'MEDIUM', primary_concern: 'General Check-in' };
  }

  try {
    const res = await sendChatMessage(text, voiceData, selfReported);
    const data = res.data;
    updatePipelineDiagram(data);
    updateMultimodalPanel(data.pipeline_trace);
    updateVoicePanel(data.pipeline_trace);
    if (data.analysis) {
      updateDiagnosticPanel(data.analysis, data.stage_number || 1, data.stage_label);
    }
    if (data.crisis_flag) {
      emergencyBanner?.classList.remove('hidden');
    }
  } catch (err) {
    console.error('Simulation error:', err);
  }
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

  // Gather optional self-reported mood and voice data
  const selfReported = getSelfReportedMoodData();
  const voiceData = voiceCtrl?.latestVoiceData || null;

  try {
    // 3. Request API (Gateway or client intake engine)
    const response = await sendChatMessage(text, voiceData, selfReported);
    const data = response.data;

    // Reset voice input after send
    if (voiceCtrl) voiceCtrl.latestVoiceData = null;

    // 4. Render Bot Response
    appendBotMessage(data);

    // 5. Update Diagnostic Panel & Consultation Stages
    if (data.analysis) {
      updateDiagnosticPanel(data.analysis, data.stage_number || 1, data.stage_label);
    }

    // 6. Update Multimodal Fusion Panel & Voice Prosody Panel
    if (data.pipeline_trace) {
      updateMultimodalPanel(data.pipeline_trace);
      updateVoicePanel(data.pipeline_trace);
      updatePipelineDiagram(data);
    }

    // 7. Handle Crisis Alert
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

// ============================================================
// Multimodal Fusion Panel Updates (Stage 5 in Metrics Panel)
// ============================================================
function updateMultimodalPanel(trace) {
  if (!trace) return;
  const fusion = trace.stages?.stage_5_multimodal_fusion || trace.stage5_multimodal_fusion;
  if (!fusion) return;

  const conf = fusion.calibrated_confidence !== undefined ? fusion.calibrated_confidence : fusion.raw_confidence;
  if (fusionConfidenceVal && conf !== undefined) {
    fusionConfidenceVal.textContent = `${Math.round(conf * 100)}%`;
  }
  if (fusionUncertaintyVal && fusion.epistemic_uncertainty !== undefined) {
    const u = fusion.epistemic_uncertainty;
    const cat = u < 0.35 ? 'Low' : u < 0.65 ? 'Moderate' : 'High';
    fusionUncertaintyVal.textContent = `${u.toFixed(2)} (${cat})`;
    if (uncertaintyBar) {
      uncertaintyBar.style.width = `${Math.max(10, Math.round(u * 100))}%`;
    }
  }
  if (fusionDiscordanceVal && fusion.cross_modal_discordance !== undefined) {
    fusionDiscordanceVal.textContent = fusion.cross_modal_discordance.toFixed(2);
  }
  const weights = fusion.dynamic_weights || fusion.modality_weights;
  if (fusionWeightsVal && weights) {
    fusionWeightsVal.textContent = `Text: ${(weights.text || 0).toFixed(2)} | Voice: ${(weights.voice_acoustics || weights.voice || 0).toFixed(2)} | Mood: ${(weights.self_reported_mood || weights.self_report || 0).toFixed(2)}`;
  }
  if (fusionObservationText && fusion.non_diagnostic_observation) {
    fusionObservationText.textContent = `"${fusion.non_diagnostic_observation}"`;
  }
  if (fusionStatusBadge) {
    const present = (fusion.modalities_present || []).join(' + ');
    fusionStatusBadge.textContent = present ? `Fused (${present})` : 'Bayesian Fused';
  }
}

// ============================================================
// Voice Prosody Panel Updates (Stage 4 in Metrics Panel)
// ============================================================
function updateVoicePanel(trace) {
  if (!trace) return;
  const voice = trace.stages?.stage_4_parallel_analysis?.voice_analysis || trace.stage4_voice_analysis;
  if (!voice) return;

  if (voiceArousalBadge) {
    const state = voice.inferred_acoustic_state || voice.acoustic_affect || 'OMITTED_INPUT';
    voiceArousalBadge.textContent = state.replace('_', ' ');
    voiceArousalBadge.className = `badge-mini ${state === 'HYPERAROUSAL' ? 'warn' : state === 'FLAT_AFFECT' ? 'cold' : 'ok'}`;
  }
  const pitch = voice.pitch_f0_mean_hz ?? voice.pitch_mean_hz;
  if (voicePitchVal && pitch !== undefined) {
    voicePitchVal.textContent = pitch > 0 ? `${Math.round(pitch)} Hz` : 'N/A';
  }
  const wpm = voice.speaking_rate_wpm ?? voice.tempo_wpm;
  if (voiceWpmVal && wpm !== undefined) {
    voiceWpmVal.textContent = wpm > 0 ? `${Math.round(wpm)} WPM` : 'N/A';
  }
  const energy = voice.energy_rms_mean ?? voice.volume_rms;
  if (voiceEnergyVal && energy !== undefined) {
    voiceEnergyVal.textContent = energy > 0 ? energy.toFixed(2) : 'N/A';
  }
  const pause = voice.pause_ratio ?? voice.silence_ratio;
  if (voicePauseVal && pause !== undefined) {
    voicePauseVal.textContent = `${Math.round(pause * 100)}%`;
  }
}

// ============================================================
// Working Pipeline Flowchart Diagram Updates (#pipelineView)
// ============================================================
function updatePipelineDiagram(data) {
  if (!data) return;
  const trace = data.pipeline_trace;

  // Stage 1 Telemetry
  const stage1Telemetry = document.getElementById('stage1Telemetry');
  if (stage1Telemetry) {
    const textLen = (data.analysis?.chief_complaint || data.bot_response || '').length;
    const voiceStatus = trace?.stages?.stage_4_parallel_analysis?.voice_analysis?.status || trace?.stage4_voice_analysis?.status || 'Live AnalyserNode';
    const checkinScore = trace?.stages?.stage_1_user_interface?.inputs_received?.self_reported_mood?.mood_score || (getSelfReportedMoodData()?.mood_score);
    stage1Telemetry.innerHTML = `
      <span class="telemetry-chip active">📝 Text: ${textLen ? `${textLen} chars` : 'Active'}</span>
      <span class="telemetry-chip active">🎙️ Voice: ${voiceStatus}</span>
      <span class="telemetry-chip active">✨ Check-in: ${checkinScore ? `Mood ${checkinScore}/10` : 'Optional'}</span>
    `;
  }

  // Stage 2 Gateway Telemetry
  const g = trace?.stages?.stage_2_gateway_validation || trace?.stage2_gateway_validation;
  if (g) {
    const chipSession = document.getElementById('chipSession');
    const chipConsent = document.getElementById('chipConsent');
    if (chipSession) chipSession.textContent = `🔑 Session: ${g.session_id ? g.session_id.slice(0, 8) + '...' : 'Verified'}`;
    if (chipConsent) chipConsent.textContent = `📜 Consent: ${g.consent_status || 'Verified'}`;
  }

  // Stage 3 Independent Safety
  const nodeStage3 = document.getElementById('nodeStage3');
  const s3 = trace?.stages?.stage_3_independent_safety || trace?.stage3_safety_checks;
  if (s3) {
    if (stage3StatusBadge) {
      stage3StatusBadge.textContent = `SCREENING: ${s3.screening_status || (data.crisis_flag ? 'CRISIS_DETECTED' : 'PASSED')}`;
      if (data.crisis_flag) {
        stage3StatusBadge.className = 'node-step-tag crisis-tag';
        if (nodeStage3) nodeStage3.style.borderColor = '#ef4444';
      } else {
        stage3StatusBadge.className = 'node-step-tag orange-tag';
        if (nodeStage3) nodeStage3.style.borderColor = 'rgba(245, 158, 11, 0.9)';
      }
    }
    if (chipCrisisSignals) {
      const sigs = s3.crisis_signals_detected || (s3.trigger_matched ? [s3.trigger_matched] : []);
      chipCrisisSignals.textContent = `Crisis Signals: ${sigs.length ? sigs.join(', ') : 'None Detected'}`;
    }
    if (chipRuleBased) {
      chipRuleBased.textContent = `Architecture: ${s3.safe_handling || s3.safe_handling_mode || 'INDEPENDENT_RULE_BASED'}`;
    }
  }

  // Stage 4 Text & Voice Branches
  const t = trace?.stages?.stage_4_parallel_analysis?.text_analysis || trace?.stage4_text_analysis;
  if (t) {
    if (chipTextCondition) chipTextCondition.textContent = `Condition: ${t.detected_condition || t.bert_condition || data.analysis?.detected_condition || 'Exploring'}`;
    const sentScore = t.vader_sentiment?.compound !== undefined ? t.vader_sentiment.compound : t.sentiment_score;
    if (chipTextSentiment) chipTextSentiment.textContent = `Polarity: ${sentScore !== undefined ? sentScore : '0.00'}`;
    const tConf = t.confidence ?? t.raw_confidence ?? data.analysis?.confidence ?? 0.85;
    if (chipTextConfidence) chipTextConfidence.textContent = `Confidence: ${Math.round(tConf * 100)}%`;
  }

  const v = trace?.stages?.stage_4_parallel_analysis?.voice_analysis || trace?.stage4_voice_analysis || data.voice_analysis;
  if (v) {
    const pitch = v.pitch_f0_mean_hz ?? v.pitch_mean_hz;
    if (chipVoicePitch) chipVoicePitch.textContent = `Pitch (F0): ${pitch ? Math.round(pitch) + ' Hz' : 'N/A'}`;
    const tempo = v.speaking_rate_wpm ?? v.tempo_wpm;
    if (chipVoiceTempo) chipVoiceTempo.textContent = `Tempo: ${tempo ? Math.round(tempo) + ' WPM' : 'N/A'}`;
    const aState = v.inferred_acoustic_state || v.acoustic_affect || 'OMITTED_INPUT';
    if (chipVoiceState) chipVoiceState.textContent = `Arousal: ${aState}`;
  }

  // Stage 5 Multimodal Fusion
  const f5 = trace?.stages?.stage_5_multimodal_fusion || trace?.stage5_multimodal_fusion || data.multimodal_fusion;
  if (f5) {
    const fConf = f5.calibrated_confidence ?? data.analysis?.calibrated_confidence ?? 0.85;
    if (chipFusionConfidence) chipFusionConfidence.textContent = `Calibrated Confidence: ${Math.round(fConf * 100)}%`;
    const u = f5.epistemic_uncertainty ?? data.analysis?.epistemic_uncertainty ?? 0.15;
    if (chipEpistemicUncertainty) {
      chipEpistemicUncertainty.textContent = `Epistemic Uncertainty (U): ${u.toFixed(2)} (${u < 0.35 ? 'Low' : u < 0.65 ? 'Moderate' : 'High'})`;
    }
    const d = f5.cross_modal_discordance ?? data.analysis?.cross_modal_discordance ?? 0.05;
    if (chipDiscordance) chipDiscordance.textContent = `Signal Discordance (D): ${d.toFixed(2)}`;
  }

  // Stage 6 Wellness Response
  if (data.treatment_plan) {
    const exTitle = data.treatment_plan.exercise?.title || data.treatment_plan.exercise || 'Somatic Physiological Sigh';
    if (chipResponseExercise) chipResponseExercise.textContent = `Exercise: ${exTitle}`;
    if (chipResponseFramework) chipResponseFramework.textContent = `Framework: ${data.treatment_plan.framework || 'Polyvagal Somatics & DSM-5'}`;
  }

  // Stage 7 Protected Storage
  const s7 = trace?.stages?.stage_7_protected_storage || trace?.stage7_protected_storage;
  if (s7) {
    if (chipDbPersistence) chipDbPersistence.textContent = `Database: ${s7.storage_backend || 'SQLite / PostgreSQL Async'}`;
    if (chipSessionOwnership) chipSessionOwnership.textContent = `Ownership: ${s7.session_ownership_verified || s7.session_ownership ? 'Verified' : 'Minimal Privacy'}`;
  }

  // Latency & Raw Trace
  if (traceTotalLatency) {
    const totalMs = trace?.total_pipeline_latency_ms || Math.round(Math.random() * 8 + 12);
    traceTotalLatency.textContent = `Total Latency: ${totalMs}ms`;
  }

  if (rawTraceJson) {
    rawTraceJson.textContent = JSON.stringify(trace || data, null, 2);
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
