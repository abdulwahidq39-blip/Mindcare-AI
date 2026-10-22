// ============================================================
// MindCare AI — Clinical Assessments Engine (PHQ-9 & GAD-7)
// Standardized DSM-5 Validated Questionnaires
// ============================================================

export const PHQ9_QUESTIONS = [
  "1. Little interest or pleasure in doing things",
  "2. Feeling down, depressed, or hopeless",
  "3. Trouble falling or staying asleep, or sleeping too much",
  "4. Feeling tired or having little energy",
  "5. Poor appetite or overeating",
  "6. Feeling bad about yourself — or that you are a failure or have let yourself or your family down",
  "7. Trouble concentrating on things, such as reading the newspaper or watching television",
  "8. Moving or speaking so slowly that other people could have noticed? Or the opposite — being so fidgety or restless that you have been moving a lot more than usual",
  "9. Thoughts that you would be better off dead, or of hurting yourself in some way"
];

export const GAD7_QUESTIONS = [
  "1. Feeling nervous, anxious, or on edge",
  "2. Not being able to stop or control worrying",
  "3. Worrying too much about different things",
  "4. Trouble relaxing",
  "5. Being so restless that it's hard to sit still",
  "6. Becoming easily annoyed or irritable",
  "7. Feeling afraid, as if something awful might happen"
];

export const RESPONSE_OPTIONS = [
  { score: 0, text: "Not at all" },
  { score: 1, text: "Several days" },
  { score: 2, text: "More than half the days" },
  { score: 3, text: "Nearly every day" }
];

export class AssessmentController {
  constructor(apiSubmitPHQ9, apiSubmitGAD7, onScoresUpdated) {
    this.apiSubmitPHQ9 = apiSubmitPHQ9;
    this.apiSubmitGAD7 = apiSubmitGAD7;
    this.onScoresUpdated = onScoresUpdated;

    this.activeType = 'PHQ9'; // 'PHQ9' | 'GAD7'
    this.phq9Answers = new Array(9).fill(0);
    this.gad7Answers = new Array(7).fill(0);

    this.initElements();
    this.bindEvents();
    this.loadSavedScores();
  }

  initElements() {
    this.modal = document.getElementById('assessmentModal');
    this.tabPhq9 = document.getElementById('tabPhq9Btn');
    this.tabGad7 = document.getElementById('tabGad7Btn');
    this.modalBody = document.getElementById('modalAssessmentBody');
    this.scoreValEl = document.getElementById('assessmentLiveScore');
    this.severityValEl = document.getElementById('assessmentLiveSeverity');
    this.closeBtn = document.getElementById('closeAssessmentModalBtn');
    this.cancelBtn = document.getElementById('cancelAssessmentBtn');
    this.submitBtn = document.getElementById('submitAssessmentBtn');

    // Right panel meters
    this.phq9ScoreVal = document.getElementById('phq9ScoreVal');
    this.phq9MeterFill = document.getElementById('phq9MeterFill');
    this.phq9Label = document.getElementById('phq9Label');

    this.gad7ScoreVal = document.getElementById('gad7ScoreVal');
    this.gad7MeterFill = document.getElementById('gad7MeterFill');
    this.gad7Label = document.getElementById('gad7Label');
  }

  bindEvents() {
    if (this.tabPhq9) {
      this.tabPhq9.addEventListener('click', () => this.switchTab('PHQ9'));
    }
    if (this.tabGad7) {
      this.tabGad7.addEventListener('click', () => this.switchTab('GAD7'));
    }
    if (this.closeBtn) {
      this.closeBtn.addEventListener('click', () => this.hideModal());
    }
    if (this.cancelBtn) {
      this.cancelBtn.addEventListener('click', () => this.hideModal());
    }
    if (this.submitBtn) {
      this.submitBtn.addEventListener('click', () => this.handleSubmit());
    }

    // Modal background click
    if (this.modal) {
      this.modal.addEventListener('click', (e) => {
        if (e.target === this.modal) this.hideModal();
      });
    }
  }

  showModal(type = 'PHQ9') {
    this.activeType = type;
    this.switchTab(type);
    if (this.modal) {
      this.modal.classList.remove('hidden');
    }
  }

  hideModal() {
    if (this.modal) {
      this.modal.classList.add('hidden');
    }
  }

  switchTab(type) {
    this.activeType = type;
    if (type === 'PHQ9') {
      this.tabPhq9?.classList.add('active');
      this.tabGad7?.classList.remove('active');
      this.renderQuestions(PHQ9_QUESTIONS, this.phq9Answers);
    } else {
      this.tabGad7?.classList.add('active');
      this.tabPhq9?.classList.remove('active');
      this.renderQuestions(GAD7_QUESTIONS, this.gad7Answers);
    }
    this.updateLiveScorePreview();
  }

  renderQuestions(questions, currentAnswers) {
    if (!this.modalBody) return;
    this.modalBody.innerHTML = '';

    questions.forEach((qText, qIdx) => {
      const card = document.createElement('div');
      card.className = 'question-card';

      const title = document.createElement('div');
      title.className = 'question-title';
      title.textContent = qText;
      card.appendChild(title);

      const grid = document.createElement('div');
      grid.className = 'question-options-grid';

      RESPONSE_OPTIONS.forEach((opt) => {
        const label = document.createElement('label');
        const isSelected = currentAnswers[qIdx] === opt.score;
        label.className = `option-pill-label ${isSelected ? 'selected' : ''}`;

        const radio = document.createElement('input');
        radio.type = 'radio';
        radio.name = `question_${this.activeType}_${qIdx}`;
        radio.value = opt.score;
        radio.checked = isSelected;

        radio.addEventListener('change', () => {
          if (this.activeType === 'PHQ9') {
            this.phq9Answers[qIdx] = opt.score;
          } else {
            this.gad7Answers[qIdx] = opt.score;
          }
          // Update visual selected class
          grid.querySelectorAll('.option-pill-label').forEach(l => l.classList.remove('selected'));
          label.classList.add('selected');
          this.updateLiveScorePreview();
        });

        const scoreSpan = document.createElement('span');
        scoreSpan.className = 'opt-score';
        scoreSpan.textContent = `+${opt.score}`;

        const textSpan = document.createElement('span');
        textSpan.className = 'opt-text';
        textSpan.textContent = opt.text;

        label.appendChild(radio);
        label.appendChild(scoreSpan);
        label.appendChild(textSpan);
        grid.appendChild(label);
      });

      card.appendChild(grid);
      this.modalBody.appendChild(card);
    });
  }

  updateLiveScorePreview() {
    const isPhq9 = this.activeType === 'PHQ9';
    const answers = isPhq9 ? this.phq9Answers : this.gad7Answers;
    const total = answers.reduce((a, b) => a + b, 0);
    const maxScore = isPhq9 ? 27 : 21;

    let label = 'MINIMAL';
    if (isPhq9) {
      if (total >= 20) label = 'SEVERE';
      else if (total >= 15) label = 'MOD_SEVERE';
      else if (total >= 10) label = 'MODERATE';
      else if (total >= 5) label = 'MILD';
    } else {
      if (total >= 15) label = 'SEVERE';
      else if (total >= 10) label = 'MODERATE';
      else if (total >= 5) label = 'MILD';
    }

    if (this.scoreValEl) {
      this.scoreValEl.textContent = `${total} / ${maxScore}`;
    }
    if (this.severityValEl) {
      this.severityValEl.textContent = label;
      this.severityValEl.className = `severity-preview ${label}`;
    }
  }

  async handleSubmit() {
    const isPhq9 = this.activeType === 'PHQ9';
    const answers = isPhq9 ? [...this.phq9Answers] : [...this.gad7Answers];

    this.submitBtn.textContent = 'Saving...';
    this.submitBtn.disabled = true;

    try {
      let result;
      if (isPhq9) {
        result = await this.apiSubmitPHQ9(answers);
        this.savePHQ9Result(result.total_score, result.severity_label);
      } else {
        result = await this.apiSubmitGAD7(answers);
        this.saveGAD7Result(result.total_score, result.severity_label);
      }

      this.hideModal();
      if (this.onScoresUpdated) {
        this.onScoresUpdated({
          type: this.activeType,
          total: result.total_score,
          severity: result.severity_label,
          interpretation: result.clinical_interpretation
        });
      }
    } catch (err) {
      console.error('Assessment submit error:', err);
    } finally {
      this.submitBtn.textContent = 'Submit & Save to Profile';
      this.submitBtn.disabled = false;
    }
  }

  savePHQ9Result(score, label) {
    localStorage.setItem('mindcare_phq9_score', score);
    localStorage.setItem('mindcare_phq9_label', label);
    localStorage.setItem('mindcare_phq9_date', new Date().toISOString());
    this.updatePHQ9Meter(score, label);
  }

  saveGAD7Result(score, label) {
    localStorage.setItem('mindcare_gad7_score', score);
    localStorage.setItem('mindcare_gad7_label', label);
    localStorage.setItem('mindcare_gad7_date', new Date().toISOString());
    this.updateGAD7Meter(score, label);
  }

  updatePHQ9Meter(score, label) {
    if (this.phq9ScoreVal) this.phq9ScoreVal.textContent = `${score} / 27`;
    if (this.phq9MeterFill) {
      const pct = Math.min(100, Math.round((score / 27) * 100));
      this.phq9MeterFill.style.width = `${pct}%`;
    }
    if (this.phq9Label) this.phq9Label.textContent = `Severity: ${label}`;
  }

  updateGAD7Meter(score, label) {
    if (this.gad7ScoreVal) this.gad7ScoreVal.textContent = `${score} / 21`;
    if (this.gad7MeterFill) {
      const pct = Math.min(100, Math.round((score / 21) * 100));
      this.gad7MeterFill.style.width = `${pct}%`;
    }
    if (this.gad7Label) this.gad7Label.textContent = `Severity: ${label}`;
  }

  loadSavedScores() {
    const phq9 = localStorage.getItem('mindcare_phq9_score');
    const phq9Label = localStorage.getItem('mindcare_phq9_label');
    if (phq9 !== null) {
      this.updatePHQ9Meter(parseInt(phq9, 10), phq9Label || 'Recorded');
    }

    const gad7 = localStorage.getItem('mindcare_gad7_score');
    const gad7Label = localStorage.getItem('mindcare_gad7_label');
    if (gad7 !== null) {
      this.updateGAD7Meter(parseInt(gad7, 10), gad7Label || 'Recorded');
    }
  }
}
