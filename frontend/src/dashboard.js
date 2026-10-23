// ============================================================
// MindCare AI — Longitudinal Dashboards & Therapist Portal
// Patient Mood Tracking, PHQ-9/GAD-7 Progress, Risk Triage
// ============================================================

export class DashboardController {
  constructor() {
    this.patientView = document.getElementById('patientDashboardView');
    this.therapistView = document.getElementById('therapistPortalView');
    this.pipelineView = document.getElementById('pipelineView');
    this.mainWorkspace = document.getElementById('mainWorkspace');

    this.navChatBtn = document.getElementById('navChatBtn');
    this.navPatientBtn = document.getElementById('navPatientDashboardBtn');
    this.navTherapistBtn = document.getElementById('navTherapistPortalBtn');
    this.navPipelineBtn = document.getElementById('navPipelineBtn');

    this.bindNavigation();
    this.initMockHistory();
  }

  bindNavigation() {
    if (this.navPatientBtn) {
      this.navPatientBtn.addEventListener('click', () => this.showPatientDashboard());
    }
    if (this.navTherapistBtn) {
      this.navTherapistBtn.addEventListener('click', () => this.showTherapistPortal());
    }
    if (this.navPipelineBtn) {
      this.navPipelineBtn.addEventListener('click', () => this.showPipelineView());
    }
    if (this.navChatBtn) {
      this.navChatBtn.addEventListener('click', () => this.showChatView());
    }

    // Export PDF Report button
    const exportBtn = document.getElementById('exportClinicalReportBtn');
    if (exportBtn) {
      exportBtn.addEventListener('click', () => window.print());
    }
  }

  showChatView() {
    this.setActiveNav(this.navChatBtn);
    if (this.mainWorkspace) this.mainWorkspace.classList.remove('hidden');
    if (this.patientView) this.patientView.classList.add('hidden');
    if (this.therapistView) this.therapistView.classList.add('hidden');
    if (this.pipelineView) this.pipelineView.classList.add('hidden');
  }

  showPatientDashboard() {
    this.setActiveNav(this.navPatientBtn);
    if (this.mainWorkspace) this.mainWorkspace.classList.add('hidden');
    if (this.therapistView) this.therapistView.classList.add('hidden');
    if (this.pipelineView) this.pipelineView.classList.add('hidden');
    if (this.patientView) {
      this.patientView.classList.remove('hidden');
      this.renderPatientCharts();
    }
  }

  showTherapistPortal() {
    this.setActiveNav(this.navTherapistBtn);
    if (this.mainWorkspace) this.mainWorkspace.classList.add('hidden');
    if (this.patientView) this.patientView.classList.add('hidden');
    if (this.pipelineView) this.pipelineView.classList.add('hidden');
    if (this.therapistView) {
      this.therapistView.classList.remove('hidden');
      this.renderTherapistData();
    }
  }

  showPipelineView() {
    this.setActiveNav(this.navPipelineBtn);
    if (this.mainWorkspace) this.mainWorkspace.classList.add('hidden');
    if (this.patientView) this.patientView.classList.add('hidden');
    if (this.therapistView) this.therapistView.classList.add('hidden');
    if (this.pipelineView) {
      this.pipelineView.classList.remove('hidden');
    }
  }

  setActiveNav(activeBtn) {
    [this.navChatBtn, this.navPatientBtn, this.navTherapistBtn, this.navPipelineBtn].forEach(btn => {
      if (btn) btn.classList.remove('active');
    });
    if (activeBtn) activeBtn.classList.add('active');
  }

  initMockHistory() {
    // Generate weekly data points for sentiment curve
    this.moodPoints = [
      { day: 'Mon', sentiment: -0.4, phq9: 18, polyvagal: 'SYMPATHETIC' },
      { day: 'Tue', sentiment: -0.2, phq9: 16, polyvagal: 'SYMPATHETIC' },
      { day: 'Wed', sentiment: 0.1, phq9: 14, polyvagal: 'VENTRAL_VAGAL' },
      { day: 'Thu', sentiment: -0.1, phq9: 13, polyvagal: 'VENTRAL_VAGAL' },
      { day: 'Fri', sentiment: 0.4, phq9: 11, polyvagal: 'VENTRAL_VAGAL' },
      { day: 'Sat', sentiment: 0.55, phq9: 10, polyvagal: 'VENTRAL_VAGAL' },
      { day: 'Sun', sentiment: 0.65, phq9: 9, polyvagal: 'VENTRAL_VAGAL' }
    ];
  }

  renderPatientCharts() {
    const chartContainer = document.getElementById('moodChartSvgContainer');
    if (!chartContainer) return;

    // Build SVG Polarity & Sentiment Curve
    const width = chartContainer.clientWidth || 700;
    const height = 220;
    const padding = 40;

    const points = this.moodPoints;
    const stepX = (width - padding * 2) / (points.length - 1);

    // Map sentiment from [-1, 1] to [height - padding, padding]
    const getY = (val) => height / 2 - (val * (height - padding * 2) / 2);

    let pathD = '';
    let areaD = `M ${padding} ${height / 2}`;

    points.forEach((p, idx) => {
      const x = padding + idx * stepX;
      const y = getY(p.sentiment);
      if (idx === 0) {
        pathD += `M ${x} ${y}`;
        areaD += ` L ${x} ${y}`;
      } else {
        const prevX = padding + (idx - 1) * stepX;
        const prevY = getY(points[idx - 1].sentiment);
        const cp1x = prevX + stepX / 2;
        const cp1y = prevY;
        const cp2x = prevX + stepX / 2;
        const cp2y = y;
        pathD += ` C ${cp1x} ${cp1y}, ${cp2x} ${cp2y}, ${x} ${y}`;
        areaD += ` C ${cp1x} ${cp1y}, ${cp2x} ${cp2y}, ${x} ${y}`;
      }
    });

    areaD += ` L ${width - padding} ${height / 2} Z`;

    let svgHtml = `
      <svg width="100%" height="${height}" viewBox="0 0 ${width} ${height}" style="overflow: visible;">
        <defs>
          <linearGradient id="sentimentAreaGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#2dd4bf" stop-opacity="0.35"/>
            <stop offset="50%" stop-color="#38bdf8" stop-opacity="0.08"/>
            <stop offset="100%" stop-color="#ef4444" stop-opacity="0.25"/>
          </linearGradient>
          <linearGradient id="sentimentLineGrad" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="#f87171"/>
            <stop offset="50%" stop-color="#38bdf8"/>
            <stop offset="100%" stop-color="#2dd4bf"/>
          </linearGradient>
        </defs>

        <!-- Neutral baseline line -->
        <line x1="${padding}" y1="${height / 2}" x2="${width - padding}" y2="${height / 2}" stroke="rgba(255,255,255,0.15)" stroke-dasharray="4 4" stroke-width="1.5" />
        <text x="${padding - 5}" y="${height / 2 + 4}" fill="#64748b" font-size="10" font-family="monospace" text-anchor="end">0.0 (Neutral)</text>

        <!-- Positive / Negative labels -->
        <text x="${padding - 5}" y="${padding + 10}" fill="#2dd4bf" font-size="10" font-family="monospace" text-anchor="end">+1.0</text>
        <text x="${padding - 5}" y="${height - padding}" fill="#f87171" font-size="10" font-family="monospace" text-anchor="end">-1.0</text>

        <!-- Shaded Area -->
        <path d="${areaD}" fill="url(#sentimentAreaGrad)"/>

        <!-- Curve Line -->
        <path d="${pathD}" fill="none" stroke="url(#sentimentLineGrad)" stroke-width="3" stroke-linecap="round"/>
    `;

    // Data points & day labels
    points.forEach((p, idx) => {
      const x = padding + idx * stepX;
      const y = getY(p.sentiment);
      const color = p.sentiment >= 0 ? '#2dd4bf' : '#f87171';

      svgHtml += `
        <circle cx="${x}" cy="${y}" r="5" fill="${color}" stroke="#0b0f19" stroke-width="2">
          <title>${p.day}: Sentiment ${(p.sentiment > 0 ? '+' : '') + p.sentiment}</title>
        </circle>
        <text x="${x}" y="${height - 12}" fill="#94a3b8" font-size="11" font-family="monospace" text-anchor="middle">${p.day}</text>
      `;
    });

    svgHtml += `</svg>`;
    chartContainer.innerHTML = svgHtml;

    // Update KPI cards
    const streak = localStorage.getItem('mindcare_breath_streak') || '4';
    const streakEl = document.getElementById('kpiStreakVal');
    if (streakEl) streakEl.textContent = `${streak} Days`;

    const phq9Val = localStorage.getItem('mindcare_phq9_score') || '9';
    const kpiPhq9 = document.getElementById('kpiPhq9Val');
    if (kpiPhq9) kpiPhq9.textContent = `${phq9Val} / 27`;

    // Drop indicator (towards >= 5 point drop clinical milestone)
    const baseline = 18;
    const drop = baseline - parseInt(phq9Val, 10);
    const dropEl = document.getElementById('phq9DropIndicator');
    if (dropEl) {
      if (drop >= 5) {
        dropEl.textContent = `🎯 Significant Clinical Improvement (${drop} pt drop ≥ 5 threshold)`;
        dropEl.style.color = '#34d399';
      } else {
        dropEl.textContent = `Progress: ${drop} pt drop towards 5-point clinical milestone`;
        dropEl.style.color = '#38bdf8';
      }
    }
  }

  renderTherapistData() {
    const tableBody = document.getElementById('therapistTriageTableBody');
    if (!tableBody) return;

    const patients = [
      { id: 'PT-9041', condition: 'Panic Disorder', severity: 'SEVERE', phq9: 19, gad7: 17, state: 'SYMPATHETIC', crisis: true, lastActive: '10 mins ago' },
      { id: 'PT-8812', condition: 'Depression', severity: 'MOD_SEVERE', phq9: 16, gad7: 11, state: 'DORSAL_VAGAL', crisis: false, lastActive: '1 hour ago' },
      { id: 'PT-7640', condition: 'Stress / Burnout', severity: 'MODERATE', phq9: 11, gad7: 14, state: 'SYMPATHETIC', crisis: false, lastActive: '3 hours ago' },
      { id: 'PT-6211', condition: 'Bipolar Lability', severity: 'MILD', phq9: 8, gad7: 7, state: 'VENTRAL_VAGAL', crisis: false, lastActive: 'Yesterday' },
      { id: 'PT-5503', condition: 'Generalized Anxiety', severity: 'MILD', phq9: 5, gad7: 6, state: 'VENTRAL_VAGAL', crisis: false, lastActive: '2 days ago' }
    ];

    tableBody.innerHTML = patients.map(p => `
      <tr>
        <td style="font-family: monospace; font-weight: 700;">${p.id}</td>
        <td><strong>${p.condition}</strong></td>
        <td><span class="risk-badge ${p.severity}">${p.severity}</span></td>
        <td style="font-family: monospace;">PHQ9: ${p.phq9} | GAD7: ${p.gad7}</td>
        <td><span class="diag-pill-item poly-${p.state.toLowerCase().replace('_', '-')}">${p.state}</span></td>
        <td>${p.crisis ? '<span style="color: #ef4444; font-weight: 800;">🚨 CRISIS FLAG</span>' : '<span style="color: #10b981;">✓ Stable</span>'}</td>
        <td style="color: #94a3b8; font-size: 0.8rem;">${p.lastActive}</td>
      </tr>
    `).join('');
  }
}
