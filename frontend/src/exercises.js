// ============================================================
// MindCare AI — Curated Wellness & Somatic Regulation Library (Feature C)
// Physiological Sigh, Box Breathing, 5-4-3-2-1 Sensory Grounding,
// CBT Thought Defusion, Dynamic Recommender & Helpful Feedback Loop
// ============================================================

import { fetchWellnessLibrary, recommendWellnessActivity, submitWellnessFeedback } from './api.js';

export class SomaticBreathingController {
  constructor(onCycleCompleted) {
    this.onCycleCompleted = onCycleCompleted;
    this.modal = document.getElementById('breathingModal');
    this.closeBtn = document.getElementById('closeBreathingModalBtn');
    this.startBtn = document.getElementById('startBreathPracticeBtn');
    this.stopBtn = document.getElementById('stopBreathPracticeBtn');
    this.orb = document.getElementById('breathingOrb');
    this.instructionEl = document.getElementById('orbInstructionText');
    this.timerEl = document.getElementById('orbTimerText');
    this.cycleCountEl = document.getElementById('breathCycleCount');

    this.isRunning = false;
    this.currentCycle = 0;
    this.maxCycles = 4;
    this.timerId = null;

    // Phases: duration in seconds (Physiological Sigh)
    this.phases = [
      { name: '1st Inhale (Nose)', duration: 4, orbClass: 'inhale-1' },
      { name: '2nd Sip Inhale', duration: 1, orbClass: 'inhale-sip' },
      { name: 'Long Exhale (Mouth)', duration: 6, orbClass: 'exhale' },
      { name: 'Rest & Savor', duration: 2, orbClass: 'rest' }
    ];

    this.bindEvents();
  }

  bindEvents() {
    if (this.closeBtn) {
      this.closeBtn.addEventListener('click', () => this.hideModal());
    }
    if (this.startBtn) {
      this.startBtn.addEventListener('click', () => this.startPractice());
    }
    if (this.stopBtn) {
      this.stopBtn.addEventListener('click', () => this.stopPractice());
    }
    if (this.modal) {
      this.modal.addEventListener('click', (e) => {
        if (e.target === this.modal) this.hideModal();
      });
    }
  }

  showModal() {
    if (this.modal) {
      this.modal.classList.remove('hidden');
    }
    this.resetState();
  }

  hideModal() {
    this.stopPractice();
    if (this.modal) {
      this.modal.classList.add('hidden');
    }
  }

  resetState() {
    this.currentCycle = 0;
    if (this.cycleCountEl) this.cycleCountEl.textContent = '0';
    if (this.instructionEl) this.instructionEl.textContent = 'Ready';
    if (this.timerEl) this.timerEl.textContent = '';
    if (this.orb) {
      this.orb.className = 'breathing-orb';
    }
    if (this.startBtn) {
      this.startBtn.textContent = 'Start Breathing Cycle';
      this.startBtn.disabled = false;
    }
  }

  startPractice() {
    if (this.isRunning) return;
    this.isRunning = true;
    this.currentCycle = 0;
    if (this.startBtn) this.startBtn.disabled = true;
    this.runCycle();
  }

  stopPractice() {
    this.isRunning = false;
    clearTimeout(this.timerId);
    this.resetState();
  }

  async runCycle() {
    if (!this.isRunning) return;

    for (const phase of this.phases) {
      if (!this.isRunning) return;
      await this.executePhase(phase);
    }

    this.currentCycle++;
    if (this.cycleCountEl) {
      this.cycleCountEl.textContent = this.currentCycle.toString();
    }

    const currentStreak = parseInt(localStorage.getItem('mindcare_breath_streak') || '0', 10) + 1;
    localStorage.setItem('mindcare_breath_streak', currentStreak.toString());

    if (this.currentCycle < this.maxCycles && this.isRunning) {
      this.runCycle();
    } else {
      this.finishPractice();
    }
  }

  executePhase(phase) {
    return new Promise((resolve) => {
      if (!this.isRunning) return resolve();

      if (this.orb) {
        this.orb.className = `breathing-orb ${phase.orbClass}`;
      }
      if (this.instructionEl) {
        this.instructionEl.textContent = phase.name;
      }

      let remaining = phase.duration;
      if (this.timerEl) this.timerEl.textContent = `${remaining}s`;

      const countdownInterval = setInterval(() => {
        if (!this.isRunning) {
          clearInterval(countdownInterval);
          return resolve();
        }
        remaining--;
        if (remaining > 0) {
          if (this.timerEl) this.timerEl.textContent = `${remaining}s`;
        } else {
          clearInterval(countdownInterval);
          resolve();
        }
      }, 1000);
    });
  }

  finishPractice() {
    this.isRunning = false;
    if (this.instructionEl) this.instructionEl.textContent = 'Vagal Brake Engaged ✨';
    if (this.timerEl) this.timerEl.textContent = 'Complete';
    if (this.orb) this.orb.className = 'breathing-orb';
    if (this.startBtn) {
      this.startBtn.textContent = 'Practice Again';
      this.startBtn.disabled = false;
    }

    if (this.onCycleCompleted) {
      this.onCycleCompleted(this.currentCycle);
    }
  }
}

// ============================================================
// Wellness Library & Interactive Runner Controller (Feature C)
// ============================================================
export class WellnessLibraryController {
  constructor() {
    this.gridContainer = document.getElementById('curatedExercisesGrid');
    this.categoryTabs = document.getElementById('libraryCategoryTabs');
    this.searchInput = document.getElementById('librarySearchInput');

    // Runner Modal Elements
    this.runnerModal = document.getElementById('wellnessRunnerModal');
    this.closeRunnerBtn = document.getElementById('closeWellnessRunnerBtn');
    this.runnerTitle = document.getElementById('runnerExerciseTitle');
    this.runnerCategory = document.getElementById('runnerExerciseCategory');
    this.runnerDuration = document.getElementById('runnerExerciseDuration');
    this.runnerGoal = document.getElementById('runnerExerciseGoal');
    this.runnerInteractiveArea = document.getElementById('runnerInteractiveArea');

    // Feedback elements
    this.feedbackSelector = document.getElementById('feedbackRatingSelector');
    this.feedbackNotesInput = document.getElementById('feedbackNotesInput');
    this.submitFeedbackBtn = document.getElementById('btnSubmitWellnessFeedback');
    this.feedbackToast = document.getElementById('feedbackSubmissionToast');

    // Active state
    this.allExercises = [];
    this.activeCategory = 'ALL';
    this.searchQuery = '';
    this.currentExercise = null;
    this.selectedFeedbackRating = 'VERY_HELPFUL';

    // Timer state for dynamic runner
    this.runnerInterval = null;
    this.runnerIsActive = false;

    this.init();
  }

  async init() {
    this.bindEvents();
    await this.loadLibrary();
    this.runSmartRecommendation();
  }

  bindEvents() {
    // Category Tabs
    if (this.categoryTabs) {
      this.categoryTabs.addEventListener('click', (e) => {
        const btn = e.target.closest('.lib-cat-btn');
        if (!btn) return;
        this.categoryTabs.querySelectorAll('.lib-cat-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        this.activeCategory = btn.getAttribute('data-cat') || 'ALL';
        this.renderGrid();
      });
    }

    // Search input
    if (this.searchInput) {
      this.searchInput.addEventListener('input', (e) => {
        this.searchQuery = e.target.value.toLowerCase().trim();
        this.renderGrid();
      });
    }

    // Recommender trigger buttons
    const runRecBtn = document.getElementById('btnRunWellnessRecommender');
    if (runRecBtn) {
      runRecBtn.addEventListener('click', () => this.runSmartRecommendation());
    }

    const topRecBtn = document.getElementById('btnQuickRecommendTop');
    if (topRecBtn) {
      topRecBtn.addEventListener('click', () => {
        const box = document.getElementById('spotlightRecommendationBox');
        if (box) box.scrollIntoView({ behavior: 'smooth' });
        this.runSmartRecommendation();
      });
    }

    const launchSpotlightBtn = document.getElementById('btnLaunchSpotlightExercise');
    if (launchSpotlightBtn) {
      launchSpotlightBtn.addEventListener('click', () => {
        if (this.spotlightExercise) {
          this.openRunner(this.spotlightExercise);
        }
      });
    }

    // Runner modal close
    if (this.closeRunnerBtn) {
      this.closeRunnerBtn.addEventListener('click', () => this.closeRunner());
    }
    if (this.runnerModal) {
      this.runnerModal.addEventListener('click', (e) => {
        if (e.target === this.runnerModal) this.closeRunner();
      });
    }

    // Feedback rating selection
    if (this.feedbackSelector) {
      const pills = this.feedbackSelector.querySelectorAll('.fb-pill-btn');
      pills.forEach(pill => {
        pill.addEventListener('click', () => {
          pills.forEach(p => p.classList.remove('active'));
          pill.classList.add('active');
          this.selectedFeedbackRating = pill.getAttribute('data-rating') || 'VERY_HELPFUL';
        });
      });
    }

    // Submit feedback
    if (this.submitFeedbackBtn) {
      this.submitFeedbackBtn.addEventListener('click', async () => {
        if (!this.currentExercise) return;
        const notes = this.feedbackNotesInput ? this.feedbackNotesInput.value.trim() : '';

        this.submitFeedbackBtn.disabled = true;
        this.submitFeedbackBtn.textContent = 'Recording...';

        await submitWellnessFeedback({
          exercise_id: this.currentExercise.id,
          exercise_title: this.currentExercise.title,
          category: this.currentExercise.category,
          helpfulness: this.selectedFeedbackRating,
          feedback_notes: notes
        });

        this.submitFeedbackBtn.disabled = false;
        this.submitFeedbackBtn.textContent = 'Feedback Submitted ✓';

        if (this.feedbackToast) {
          this.feedbackToast.classList.remove('hidden');
          setTimeout(() => {
            if (this.feedbackToast) this.feedbackToast.classList.add('hidden');
          }, 4500);
        }
      });
    }
  }

  async loadLibrary() {
    const data = await fetchWellnessLibrary();
    if (data && data.exercises) {
      this.allExercises = data.exercises;
    }
    this.renderGrid();
  }

  renderGrid() {
    if (!this.gridContainer) return;

    let filtered = this.allExercises;
    if (this.activeCategory !== 'ALL') {
      filtered = filtered.filter(e => e.category === this.activeCategory);
    }
    if (this.searchQuery) {
      filtered = filtered.filter(e =>
        e.title.toLowerCase().includes(this.searchQuery) ||
        e.description.toLowerCase().includes(this.searchQuery) ||
        e.target_need.toLowerCase().includes(this.searchQuery) ||
        (e.rationale && e.rationale.toLowerCase().includes(this.searchQuery))
      );
    }

    if (filtered.length === 0) {
      this.gridContainer.innerHTML = `
        <div class="empty-library-note">
          No wellness exercises found matching "${this.searchQuery}". Try selecting "All Exercises".
        </div>
      `;
      return;
    }

    this.gridContainer.innerHTML = filtered.map(ex => {
      const catClass = ex.category.toLowerCase();
      const goalFormatted = ex.target_need.replace(/_/g, ' ');

      return `
        <div class="wellness-card" data-id="${ex.id}">
          <div class="wellness-card-top">
            <span class="exercise-cat-pill cat-${catClass}">${ex.category}</span>
            <span class="exercise-duration-pill">⏱️ ${ex.duration_mins} mins</span>
          </div>

          <h3 class="exercise-card-title">${ex.title}</h3>
          <p class="exercise-card-desc">${ex.description}</p>

          <div class="exercise-target-need">
            <span>🎯 ${goalFormatted}</span>
          </div>

          ${ex.rationale ? `<div class="exercise-rationale-snippet">"${ex.rationale}"</div>` : ''}

          <div class="exercise-card-footer">
            <button type="button" class="btn-primary btn-practice-launch" data-id="${ex.id}">
              <span>Practice Now &rarr;</span>
            </button>
          </div>
        </div>
      `;
    }).join('');

    // Bind cards launch buttons
    this.gridContainer.querySelectorAll('.btn-practice-launch').forEach(btn => {
      btn.addEventListener('click', () => {
        const id = btn.getAttribute('data-id');
        const exercise = this.allExercises.find(e => e.id === id);
        if (exercise) this.openRunner(exercise);
      });
    });
  }

  async runSmartRecommendation() {
    const goalSelect = document.getElementById('recommenderGoalSelect');
    const timeSelect = document.getElementById('recommenderTimeSelect');
    const catSelect = document.getElementById('recommenderCategorySelect');

    const expressed_need = goalSelect ? goalSelect.value : 'ACUTE_PANIC';
    const preferred_time_mins = parseInt(timeSelect ? timeSelect.value : '5', 10);
    const category_preference = catSelect ? catSelect.value || null : null;

    const res = await recommendWellnessActivity({
      expressed_need,
      preferred_time_mins,
      category_preference
    });

    if (res && res.recommended_activity) {
      this.spotlightExercise = res.recommended_activity;

      const titleEl = document.getElementById('spotlightTitle');
      const descEl = document.getElementById('spotlightDescription');
      const catEl = document.getElementById('spotlightCategory');
      const durEl = document.getElementById('spotlightDuration');
      const goalEl = document.getElementById('spotlightGoal');
      const ratEl = document.getElementById('spotlightRationale');

      if (titleEl) titleEl.textContent = this.spotlightExercise.title;
      if (descEl) descEl.textContent = this.spotlightExercise.description;
      if (catEl) catEl.textContent = this.spotlightExercise.category;
      if (durEl) durEl.textContent = `⏱️ ${this.spotlightExercise.duration_mins} mins`;
      if (goalEl) goalEl.textContent = `🎯 ${this.spotlightExercise.target_need.replace(/_/g, ' ')}`;
      if (ratEl) ratEl.innerHTML = `<strong>Why this was tailored for you:</strong> ${res.recommendation_rationale}`;
    }
  }

  // ============================================================
  // Interactive Exercise Runner Modal
  // ============================================================
  openRunner(exercise) {
    this.currentExercise = exercise;
    if (this.runnerTitle) this.runnerTitle.textContent = exercise.title;
    if (this.runnerCategory) {
      this.runnerCategory.textContent = exercise.category;
      this.runnerCategory.className = `runner-cat-badge cat-${exercise.category.toLowerCase()}`;
    }
    if (this.runnerDuration) this.runnerDuration.textContent = `⏱️ ${exercise.duration_mins} Minutes`;
    if (this.runnerGoal) this.runnerGoal.textContent = `🎯 ${exercise.target_need.replace(/_/g, ' ')}`;

    // Reset feedback section
    if (this.feedbackNotesInput) this.feedbackNotesInput.value = '';
    if (this.submitFeedbackBtn) {
      this.submitFeedbackBtn.disabled = false;
      this.submitFeedbackBtn.textContent = 'Submit Feedback';
    }
    if (this.feedbackToast) this.feedbackToast.classList.add('hidden');

    this.renderRunnerInteractiveArea(exercise);

    if (this.runnerModal) {
      this.runnerModal.classList.remove('hidden');
    }
  }

  closeRunner() {
    this.stopRunnerPractice();
    if (this.runnerModal) {
      this.runnerModal.classList.add('hidden');
    }
  }

  renderRunnerInteractiveArea(exercise) {
    if (!this.runnerInteractiveArea) return;

    if (exercise.category === 'BREATHWORK') {
      this.renderBreathworkRunner(exercise);
    } else if (exercise.category === 'SOMATIC') {
      this.renderSomaticChecklistRunner(exercise);
    } else {
      this.renderJournalingRunner(exercise);
    }
  }

  renderBreathworkRunner(exercise) {
    this.runnerInteractiveArea.innerHTML = `
      <div class="runner-breath-box">
        <div class="runner-orb-container">
          <div class="runner-orb" id="runnerDynamicOrb">
            <span class="runner-orb-label" id="runnerOrbLabel">Ready</span>
            <span class="runner-orb-count" id="runnerOrbCountdown">4s</span>
          </div>
        </div>

        <div class="runner-controls-strip">
          <button type="button" class="btn-primary" id="btnStartRunnerBreath">Start Breathing Cycle</button>
          <button type="button" class="btn-secondary" id="btnStopRunnerBreath">Stop</button>
        </div>

        <div class="runner-steps-box">
          <h5>Technique Instructions:</h5>
          <ol>
            ${exercise.steps.map(s => `<li>${s}</li>`).join('')}
          </ol>
        </div>
      </div>
    `;

    const startBtn = document.getElementById('btnStartRunnerBreath');
    const stopBtn = document.getElementById('btnStopRunnerBreath');

    if (startBtn) {
      startBtn.addEventListener('click', () => this.startDynamicBreathing(exercise));
    }
    if (stopBtn) {
      stopBtn.addEventListener('click', () => this.stopRunnerPractice());
    }
  }

  startDynamicBreathing(exercise) {
    this.runnerIsActive = true;
    const orb = document.getElementById('runnerDynamicOrb');
    const label = document.getElementById('runnerOrbLabel');
    const count = document.getElementById('runnerOrbCountdown');

    // Define phases according to specific exercise
    let phases = [
      { name: 'Inhale', duration: 4, cls: 'inhale' },
      { name: 'Hold', duration: 4, cls: 'hold' },
      { name: 'Exhale', duration: 4, cls: 'exhale' },
      { name: 'Hold Empty', duration: 4, cls: 'rest' }
    ];

    if (exercise.id === '478_breath') {
      phases = [
        { name: 'Inhale (Nose)', duration: 4, cls: 'inhale' },
        { name: 'Hold Breath', duration: 7, cls: 'hold' },
        { name: 'Exhale (Whoosh)', duration: 8, cls: 'exhale' }
      ];
    } else if (exercise.id === 'physio_sigh') {
      phases = [
        { name: '1st Deep Inhale', duration: 4, cls: 'inhale' },
        { name: '2nd Sip Inhale', duration: 1, cls: 'inhale-sip' },
        { name: 'Long Passive Sigh', duration: 6, cls: 'exhale' },
        { name: 'Rest & Notice', duration: 2, cls: 'rest' }
      ];
    }

    let phaseIndex = 0;
    let secondsLeft = phases[0].duration;

    const tick = () => {
      if (!this.runnerIsActive) return;

      const currentPhase = phases[phaseIndex];
      if (label) label.textContent = currentPhase.name;
      if (count) count.textContent = `${secondsLeft}s`;
      if (orb) orb.className = `runner-orb ${currentPhase.cls}`;

      secondsLeft--;
      if (secondsLeft < 0) {
        phaseIndex = (phaseIndex + 1) % phases.length;
        secondsLeft = phases[phaseIndex].duration;
      }
    };

    tick();
    this.runnerInterval = setInterval(tick, 1000);
  }

  stopRunnerPractice() {
    this.runnerIsActive = false;
    if (this.runnerInterval) {
      clearInterval(this.runnerInterval);
      this.runnerInterval = null;
    }
    const orb = document.getElementById('runnerDynamicOrb');
    const label = document.getElementById('runnerOrbLabel');
    const count = document.getElementById('runnerOrbCountdown');
    if (orb) orb.className = 'runner-orb';
    if (label) label.textContent = 'Paused';
    if (count) count.textContent = '';
  }

  renderSomaticChecklistRunner(exercise) {
    this.runnerInteractiveArea.innerHTML = `
      <div class="runner-somatic-box">
        <p class="runner-prompt-lead">Step through each sensory cue at your own natural pace:</p>
        <div class="somatic-checklist-items">
          ${exercise.steps.map((step, idx) => `
            <label class="somatic-check-row">
              <input type="checkbox" class="somatic-box-check" data-idx="${idx}" />
              <span class="step-text">${step}</span>
            </label>
          `).join('')}
        </div>
        <div class="somatic-progress-wrap">
          <div class="somatic-progress-bar" id="somaticProgressBar" style="width: 0%;"></div>
        </div>
        <div class="somatic-status-note" id="somaticStatusNote">Tap each step as your body engages with it.</div>
      </div>
    `;

    const checkboxes = this.runnerInteractiveArea.querySelectorAll('.somatic-box-check');
    const bar = document.getElementById('somaticProgressBar');
    const note = document.getElementById('somaticStatusNote');

    checkboxes.forEach(chk => {
      chk.addEventListener('change', () => {
        const checkedCount = Array.from(checkboxes).filter(c => c.checked).length;
        const pct = Math.round((checkedCount / checkboxes.length) * 100);
        if (bar) bar.style.width = `${pct}%`;
        if (note) {
          if (pct === 100) {
            note.textContent = '✨ Complete! Notice the somatic shift into safety and grounded presence.';
            note.style.color = '#34d399';
          } else {
            note.textContent = `${checkedCount} of ${checkboxes.length} steps grounded.`;
            note.style.color = '#38bdf8';
          }
        }
      });
    });
  }

  renderJournalingRunner(exercise) {
    this.runnerInteractiveArea.innerHTML = `
      <div class="runner-journaling-box">
        <div class="journaling-steps-guide">
          ${exercise.steps.map(s => `<div class="journal-step-item"><span>&bull;</span> ${s}</div>`).join('')}
        </div>
        <div class="journaling-canvas-wrap">
          <label for="runnerReflectionCanvas">Write your thoughts or cognitive reframing reflection:</label>
          <textarea id="runnerReflectionCanvas" rows="4" class="custom-textarea" placeholder="Notice the thought. Prefix it with 'I am having the thought that...' Write your reframe here..."></textarea>
        </div>
        <div class="journaling-action-row">
          <button type="button" class="btn-secondary" id="btnSaveJournalCanvas">Save Reflection Insight</button>
          <span class="save-journal-indicator hidden" id="saveJournalIndicator">✓ Reflection saved to your timeline</span>
        </div>
      </div>
    `;

    const saveBtn = document.getElementById('btnSaveJournalCanvas');
    const indicator = document.getElementById('saveJournalIndicator');
    const textarea = document.getElementById('runnerReflectionCanvas');

    if (saveBtn) {
      saveBtn.addEventListener('click', () => {
        const text = textarea ? textarea.value.trim() : '';
        if (text) {
          const stored = JSON.parse(localStorage.getItem('mindcare_journal_reflections') || '[]');
          stored.unshift({ exercise: exercise.title, text, date: new Date().toLocaleDateString() });
          localStorage.setItem('mindcare_journal_reflections', JSON.stringify(stored.slice(0, 20)));
          if (indicator) {
            indicator.classList.remove('hidden');
            setTimeout(() => indicator.classList.add('hidden'), 3500);
          }
        }
      });
    }
  }
}
