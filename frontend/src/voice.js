// ============================================================
// MindCare AI — Speech-to-Text (STT) Voice Controller
// Web Speech API / Whisper Voice Input Interface
// ============================================================

export class VoiceInputController {
  constructor(inputElement, onTranscriptionComplete) {
    this.inputElement = inputElement;
    this.onTranscriptionComplete = onTranscriptionComplete;
    this.voiceBtn = document.getElementById('voiceInputBtn');
    this.voiceWave = document.getElementById('voiceWave');
    this.isRecording = false;
    this.recognition = null;

    this.initRecognition();
    this.bindEvents();
  }

  initRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SpeechRecognition) {
      this.recognition = new SpeechRecognition();
      this.recognition.continuous = false;
      this.recognition.interimResults = true;
      this.recognition.lang = 'en-US';

      this.recognition.onstart = () => {
        this.setRecordingState(true);
      };

      this.recognition.onresult = (event) => {
        let transcript = '';
        for (let i = event.resultIndex; i < event.results.length; ++i) {
          transcript += event.results[i][0].transcript;
        }
        if (this.inputElement) {
          this.inputElement.value = transcript;
        }
      };

      this.recognition.onerror = (event) => {
        console.warn('Speech recognition error:', event.error);
        this.setRecordingState(false);
      };

      this.recognition.onend = () => {
        this.setRecordingState(false);
        if (this.onTranscriptionComplete && this.inputElement.value.trim()) {
          this.onTranscriptionComplete(this.inputElement.value.trim());
        }
      };
    }
  }

  bindEvents() {
    if (this.voiceBtn) {
      this.voiceBtn.addEventListener('click', () => this.toggleRecording());
    }
  }

  toggleRecording() {
    if (this.isRecording) {
      this.stop();
    } else {
      this.start();
    }
  }

  start() {
    if (this.recognition) {
      try {
        this.recognition.start();
      } catch (err) {
        console.warn('Recognition already started or error:', err);
      }
    } else {
      // Fallback demonstration if browser has no Web Speech API
      this.simulateVoiceInput();
    }
  }

  stop() {
    if (this.recognition) {
      try {
        this.recognition.stop();
      } catch (err) {
        console.warn('Stop error:', err);
      }
    }
    this.setRecordingState(false);
  }

  setRecordingState(recording) {
    this.isRecording = recording;
    if (this.voiceBtn) {
      if (recording) {
        this.voiceBtn.classList.add('recording');
        this.voiceBtn.title = 'Listening... Click to stop';
      } else {
        this.voiceBtn.classList.remove('recording');
        this.voiceBtn.title = 'Voice Input (Speech-to-Text)';
      }
    }
    if (this.voiceWave) {
      if (recording) {
        this.voiceWave.classList.remove('hidden');
      } else {
        this.voiceWave.classList.add('hidden');
      }
    }
  }

  simulateVoiceInput() {
    this.setRecordingState(true);
    const mockPhrases = [
      "I am having sudden chest tightness and racing heart, feeling like a panic attack",
      "I feel completely exhausted, unmotivated and empty inside for days",
      "I have extreme work pressure and burnout, my head hurts and I can't sleep"
    ];
    const picked = mockPhrases[Math.floor(Math.random() * mockPhrases.length)];

    let current = '';
    let idx = 0;
    const interval = setInterval(() => {
      if (idx < picked.length) {
        current += picked[idx];
        if (this.inputElement) this.inputElement.value = current;
        idx++;
      } else {
        clearInterval(interval);
        setTimeout(() => {
          this.setRecordingState(false);
          if (this.onTranscriptionComplete) {
            this.onTranscriptionComplete(this.inputElement.value);
          }
        }, 500);
      }
    }, 40);
  }
}
