// ============================================================
// MindCare AI — Somatic & Polyvagal Coping Exercises
// Physiological Sigh (Shaan Kassam / Andrew Huberman)
// 5-4-3-2-1 Sensory Grounding & CBT Thought Record
// ============================================================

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

    // Phases: duration in seconds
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

    // Record streak to local storage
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
