// ============================================================
// MindCare AI — Speech-to-Text & Acoustic Prosody Voice Controller
// Stage 4b: Real-time Audio Feature Extraction (Pitch, WPM, RMS)
// ============================================================

export class VoiceInputController {
  constructor(inputElement, onTranscriptionComplete) {
    this.inputElement = inputElement;
    this.onTranscriptionComplete = onTranscriptionComplete;
    this.voiceBtn = document.getElementById('voiceInputBtn');
    this.voiceWave = document.getElementById('voiceWave');
    this.isRecording = false;
    this.recognition = null;

    // Web Audio API feature extraction
    this.audioContext = null;
    this.analyser = null;
    this.microphoneStream = null;
    this.animationFrameId = null;
    this.startTime = null;

    // Acoustic accumulators
    this.pitchSamples = [];
    this.volumeSamples = [];
    this.silenceFrames = 0;
    this.totalFrames = 0;

    this.latestVoiceData = null;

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
        console.warn('Speech recognition event:', event.error);
        this.setRecordingState(false);
      };

      this.recognition.onend = () => {
        this.stopAudioAnalysis();
        this.setRecordingState(false);
        const transcript = this.inputElement ? this.inputElement.value.trim() : '';
        const voiceData = this.finalizeVoiceData(transcript);
        if (this.onTranscriptionComplete && (transcript || voiceData)) {
          this.onTranscriptionComplete(transcript, voiceData);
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

  async start() {
    this.resetAcousticAccumulators();
    this.startTime = performance.now();

    // Start AudioContext & AnalyserNode for real acoustic features
    await this.startAudioAnalysis();

    if (this.recognition) {
      try {
        this.recognition.start();
      } catch (err) {
        console.warn('Recognition start warning:', err);
      }
    } else {
      // Browser SpeechRecognition is not supported
      this.setRecordingState(true);
      if (this.inputElement && !this.inputElement.value.trim()) {
        this.inputElement.placeholder = "Microphone listening for acoustic prosody... Type your thoughts here.";
      }
    }
  }

  stop() {
    if (this.recognition) {
      try {
        this.recognition.stop();
      } catch (err) {
        console.warn('Stop error:', err);
      }
    } else {
      this.stopAudioAnalysis();
      this.setRecordingState(false);
      const transcript = this.inputElement ? this.inputElement.value.trim() : '';
      const voiceData = this.finalizeVoiceData(transcript);
      if (this.onTranscriptionComplete && voiceData) {
        this.onTranscriptionComplete(transcript, voiceData);
      }
    }
    this.stopAudioAnalysis();
    this.setRecordingState(false);
  }

  async startAudioAnalysis() {
    try {
      if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true, video: false });
        this.microphoneStream = stream;
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        this.audioContext = new AudioCtx();
        const source = this.audioContext.createMediaStreamSource(stream);
        this.analyser = this.audioContext.createAnalyser();
        this.analyser.fftSize = 2048;
        source.connect(this.analyser);

        this.trackAcoustics();
      }
    } catch (e) {
      console.info('Microphone audio stream fallback:', e.message);
    }
  }

  trackAcoustics() {
    if (!this.analyser) return;
    const buffer = new Float32Array(this.analyser.fftSize);

    const sample = () => {
      if (!this.isRecording) return;
      this.analyser.getFloatTimeDomainData(buffer);

      // 1. RMS Energy
      let sum = 0;
      for (let i = 0; i < buffer.length; i++) {
        sum += buffer[i] * buffer[i];
      }
      const rms = Math.sqrt(sum / buffer.length);
      this.volumeSamples.push(rms);

      // 2. Silence detection
      this.totalFrames++;
      if (rms < 0.02) {
        this.silenceFrames++;
      } else {
        // 3. Pitch estimation via Autocorrelation
        const pitch = this.estimatePitch(buffer, this.audioContext.sampleRate);
        if (pitch && pitch >= 60 && pitch <= 450) {
          this.pitchSamples.push(pitch);
        }
      }

      this.animationFrameId = requestAnimationFrame(sample);
    };

    sample();
  }

  estimatePitch(buffer, sampleRate) {
    let r1 = 0, r2 = buffer.length - 1;
    const thres = 0.2;
    for (let i = 0; i < buffer.length / 2; i++) {
      if (Math.abs(buffer[i]) < thres) { r1 = i; break; }
    }
    for (let i = 1; i < buffer.length / 2; i++) {
      if (Math.abs(buffer[buffer.length - i]) < thres) { r2 = buffer.length - i; break; }
    }
    const buf = buffer.slice(r1, r2);
    const c = new Float32Array(buf.length);
    for (let i = 0; i < buf.length; i++) {
      for (let j = 0; j < buf.length - i; j++) {
        c[i] = c[i] + buf[j] * buf[j + i];
      }
    }
    let d = 0;
    while (c[d] > c[d + 1]) d++;
    let maxval = -1, maxpos = -1;
    for (let i = d; i < buf.length; i++) {
      if (c[i] > maxval) { maxval = c[i]; maxpos = i; }
    }
    let T0 = maxpos;
    if (T0 > 0) return sampleRate / T0;
    return null;
  }

  stopAudioAnalysis() {
    if (this.animationFrameId) {
      cancelAnimationFrame(this.animationFrameId);
      this.animationFrameId = null;
    }
    if (this.microphoneStream) {
      this.microphoneStream.getTracks().forEach(track => track.stop());
      this.microphoneStream = null;
    }
    if (this.audioContext && this.audioContext.state !== 'closed') {
      try { this.audioContext.close(); } catch (_) {}
    }
  }

  resetAcousticAccumulators() {
    this.pitchSamples = [];
    this.volumeSamples = [];
    this.silenceFrames = 0;
    this.totalFrames = 0;
    this.latestVoiceData = null;
  }

  finalizeVoiceData(transcript) {
    const duration = this.startTime ? Math.max(1.0, (performance.now() - this.startTime) / 1000) : 3.0;
    const words = transcript ? transcript.trim().split(/\s+/).filter(Boolean).length : 0;
    const wpm = words > 0 ? Math.round((words / duration) * 60) : 135;

    // Pitch Mean and Variability
    let meanPitch = 165.0;
    let pitchSD = 24.0;
    if (this.pitchSamples.length > 5) {
      const sum = this.pitchSamples.reduce((a, b) => a + b, 0);
      meanPitch = sum / this.pitchSamples.length;
      const variance = this.pitchSamples.reduce((a, b) => a + Math.pow(b - meanPitch, 2), 0) / this.pitchSamples.length;
      pitchSD = Math.sqrt(variance);
    }

    // RMS Volume
    let meanRms = 0.35;
    if (this.volumeSamples.length > 0) {
      meanRms = this.volumeSamples.reduce((a, b) => a + b, 0) / this.volumeSamples.length;
    }

    // Pause ratio
    const pauseRatio = this.totalFrames > 0 ? (this.silenceFrames / this.totalFrames) : 0.15;

    // Vocal tension estimate: elevated by pitch SD > 40 and high rate > 160
    const vocalTension = Math.min(1.0, (pitchSD / 50.0) * 0.5 + (wpm / 180.0) * 0.5);

    this.latestVoiceData = {
      transcript: transcript || null,
      pitch_mean_hz: Math.round(meanPitch * 10) / 10,
      pitch_variability: Math.round(pitchSD * 10) / 10,
      speaking_rate_wpm: wpm,
      energy_rms: Math.round(meanRms * 100) / 100,
      pause_ratio: Math.round(pauseRatio * 100) / 100,
      vocal_tension: Math.round(vocalTension * 100) / 100,
      duration_seconds: Math.round(duration * 10) / 10
    };

    return this.latestVoiceData;
  }

  setRecordingState(recording) {
    this.isRecording = recording;
    if (this.voiceBtn) {
      if (recording) {
        this.voiceBtn.classList.add('recording');
        this.voiceBtn.title = 'Listening & analyzing acoustics... Click to stop';
      } else {
        this.voiceBtn.classList.remove('recording');
        this.voiceBtn.title = 'Voice Input (Speech & Acoustic Prosody)';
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

  notifySpeechUnsupported() {
    console.info('SpeechRecognition API is not available in this browser. Live acoustic analysis remains active.');
  }

  // ============================================================
  // Audio File Upload Decoding & Acoustic Prosody Feature Extraction
  // Decodes .wav, .mp3, .m4a, .ogg audio files in-browser
  // ============================================================
  async decodeAudioFile(file) {
    if (!file) return null;
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      const ctx = new AudioCtx();
      const arrayBuffer = await file.arrayBuffer();
      const audioBuffer = await ctx.decodeAudioData(arrayBuffer);

      const channelData = audioBuffer.getChannelData(0);
      const sampleRate = audioBuffer.sampleRate;
      const duration = audioBuffer.duration;
      const windowSize = 2048;
      const step = 1024;

      const pitchSamples = [];
      const volumeSamples = [];
      let silenceWindows = 0;
      let totalWindows = 0;

      for (let offset = 0; offset + windowSize < channelData.length; offset += step) {
        totalWindows++;
        const slice = channelData.subarray(offset, offset + windowSize);

        // Calculate RMS
        let sum = 0;
        for (let i = 0; i < slice.length; i++) {
          sum += slice[i] * slice[i];
        }
        const rms = Math.sqrt(sum / slice.length);
        volumeSamples.push(rms);

        if (rms < 0.02) {
          silenceWindows++;
        } else {
          // Pitch estimation via Autocorrelation
          const pitch = this.estimatePitch(slice, sampleRate);
          if (pitch && pitch >= 65 && pitch <= 450) {
            pitchSamples.push(pitch);
          }
        }
      }

      ctx.close().catch(() => {});

      // Calculate statistics
      let meanPitch = 160.0;
      let pitchSD = 25.0;
      if (pitchSamples.length > 3) {
        const sum = pitchSamples.reduce((a, b) => a + b, 0);
        meanPitch = sum / pitchSamples.length;
        const variance = pitchSamples.reduce((a, b) => a + Math.pow(b - meanPitch, 2), 0) / pitchSamples.length;
        pitchSD = Math.sqrt(variance);
      }

      let meanRms = 0.30;
      if (volumeSamples.length > 0) {
        meanRms = volumeSamples.reduce((a, b) => a + b, 0) / volumeSamples.length;
      }

      const pauseRatio = totalWindows > 0 ? silenceWindows / totalWindows : 0.15;
      const activeDuration = Math.max(1.0, duration * (1.0 - pauseRatio));
      const estimatedWords = Math.round(activeDuration * 2.5); // ~150 wpm average speech
      const wpm = Math.round((estimatedWords / Math.max(0.5, duration)) * 60);

      const vocalTension = Math.min(1.0, (pitchSD / 50.0) * 0.5 + (wpm / 180.0) * 0.5);

      const voiceData = {
        transcript: `[Audio File Decoded: "${file.name}"]`,
        audio_filename: file.name,
        pitch_mean_hz: Math.round(meanPitch * 10) / 10,
        pitch_variability: Math.round(pitchSD * 10) / 10,
        speaking_rate_wpm: wpm,
        energy_rms: Math.round(meanRms * 100) / 100,
        pause_ratio: Math.round(pauseRatio * 100) / 100,
        vocal_tension: Math.round(vocalTension * 100) / 100,
        duration_seconds: Math.round(duration * 10) / 10
      };

      this.latestVoiceData = voiceData;
      return voiceData;
    } catch (err) {
      console.error('Audio file decoding error:', err);
      return null;
    }
  }
}

