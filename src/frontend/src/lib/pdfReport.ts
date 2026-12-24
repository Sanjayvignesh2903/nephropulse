import { jsPDF } from 'jspdf'
import autoTable from 'jspdf-autotable'
import type { ActivityLogEntry, AuditEntry, PatientDetail } from '../api/types'
import { formatDate, formatDateTime, formatFeatureValue, formatNumber, formatPercentPoints, formatProb, formatSex, humanizeKey, todayIsoDate } from './format'

interface JsPdfWithAutoTable extends jsPDF {
  lastAutoTable?: { finalY: number }
}

function asciiText(value: string): string {
  return value
    .replace(/≥/g, '>=')
    .replace(/≤/g, '<=')
    .replace(/→/g, '->')
    .replace(/²/g, '2')
    .replace(/—/g, '-')
    .replace(/–/g, '-')
    .replace(/·/g, '|')
    .replace(/[^\x20-\x7E\n]/g, '')
}

function nextY(doc: JsPdfWithAutoTable, fallback: number, gap = 8): number {
  const y = doc.lastAutoTable?.finalY
  return (typeof y === 'number' ? y : fallback) + gap
}

export function generatePatientClinicalPdf(
  patient: PatientDetail,
  nurseId: string,
  auditEntries: AuditEntry[] = [],
  handoverNotes: Array<{ entered_by_name: string; entered_by_role: string; entered_by_id: string; note_text: string; created_at: string }> = [],
): string {
  const doc = new jsPDF({ orientation: 'portrait', unit: 'mm', format: 'a4' }) as JsPdfWithAutoTable
  const pageWidth = doc.internal.pageSize.getWidth()
  const pageHeight = doc.internal.pageSize.getHeight()
  const margin = 14
  const contentWidth = pageWidth - margin * 2
  const generatedIso = new Date().toISOString()
  const filename = `NephroPulse_Clinical_Report_${patient.patient_id}_${todayIsoDate()}.pdf`

  // 1. Clinical Header Band (#2C6975)
  doc.setFillColor(44, 105, 117)
  doc.rect(0, 0, pageWidth, 28, 'F')

  doc.setTextColor(255, 255, 255)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(14)
  doc.text('NephroPulse - CKD Early Warning Clinical Summary', margin, 11.5)

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(8.5)
  doc.text(
    asciiText(`Patient: ${patient.patient_name || patient.patient_id} (${patient.patient_id})   |   Reviewed by: ${nurseId}   |   Generated: ${formatDateTime(generatedIso)}`),
    margin,
    18.5,
  )
  doc.setTextColor(224, 236, 222)
  doc.text('KDIGO 2024 Aligned Clinical Decision Support Record (Human-in-the-Loop Verified)', margin, 24)

  // 2. Patient Demographics & Risk Summary Table
  const trend = patient.trend_report
  const metrics = trend.longitudinal_metrics
  const comorbidities =
    [
      patient.has_diabetes ? 'Diabetes' : null,
      patient.has_hypertension ? 'Hypertension' : null,
      patient.prior_aki ? 'Prior AKI' : null,
    ]
      .filter(Boolean)
      .join(', ') || 'None recorded'

  const medsText =
    patient.medications.length === 0
      ? 'None recorded'
      : patient.medications
          .map((m) => {
            const flag =
              m.category === 'NEPHROTOXIC_NSAID'
                ? ' [NEPHROTOXIC NSAID]'
                : m.category === 'RENAL_PROTECTIVE_RAAS' || m.category === 'RENAL_PROTECTIVE_SGLT2I'
                  ? ' [Renal-Protective]'
                  : ''
            return `${m.medication_name}${flag}${m.is_active ? '' : ' (inactive)'}`
          })
          .join('; ')

  const uacrSlope =
    metrics.uacr_slope_annualized === null
      ? 'N/A'
      : `${metrics.uacr_slope_annualized > 0 ? '+' : ''}${metrics.uacr_slope_annualized.toFixed(2)} mg/g/yr`

  const egfrSlope = `${metrics.egfr_slope_annualized > 0 ? '+' : ''}${metrics.egfr_slope_annualized.toFixed(2)} mL/min/1.73m2/yr (${metrics.egfr_slope_method})`

  const sortedLabsForVitals = [...patient.lab_history].sort((a, b) => a.measurement_date.localeCompare(b.measurement_date))
  const latestVitalLab = sortedLabsForVitals[sortedLabsForVitals.length - 1]
  const allergiesText = patient.allergies && patient.allergies.length > 0 ? patient.allergies.join(', ') : 'NKDA - No Known Drug Allergies'
  const vitalsText = latestVitalLab
    ? `K+ ${latestVitalLab.potassium !== null ? `${latestVitalLab.potassium.toFixed(1)} mEq/L` : '-'} | BP ${latestVitalLab.systolic_bp !== null && latestVitalLab.diastolic_bp !== null ? `${Math.round(latestVitalLab.systolic_bp)}/${Math.round(latestVitalLab.diastolic_bp)} mmHg` : '-'} | HbA1c ${latestVitalLab.hba1c !== null ? `${latestVitalLab.hba1c.toFixed(1)}%` : '-'}`
    : '-'

  autoTable(doc, {
    startY: 34,
    margin: { left: margin, right: margin },
    head: [['Clinical Field', 'Patient Value', 'Clinical Field', 'Risk / Trajectory Value']],
    body: [
      [
        'Patient / Demographics',
        asciiText(`${patient.patient_name || patient.patient_id} (${patient.patient_id}) - ${patient.age}yo ${formatSex(patient.sex)}, BMI ${formatNumber(patient.bmi, 1)}`),
        'Kidney Risk Score',
        asciiText(`${formatProb(patient.xgb_risk_prob)} (${patient.risk_tier})`),
      ],
      [
        'Allergies',
        asciiText(allergiesText),
        'Standard KFRE Baseline',
        asciiText(`${formatPercentPoints(patient.kfre_result.risk_5yr_pct)} 5-yr (${patient.kfre_result.kfre_tier})`),
      ],
      [
        'Safety Vitals',
        asciiText(vitalsText),
        'Annualized eGFR Slope',
        asciiText(egfrSlope),
      ],
      [
        'Comorbidities',
        asciiText(comorbidities),
        'Next Follow-Up',
        asciiText(patient.next_followup_label || 'Unscheduled'),
      ],
      [
        'Active Medications',
        asciiText(medsText),
        'UACR Trend / Latest',
        asciiText(`${uacrSlope} | Latest ${trend.latest_uacr ?? 'N/A'} mg/g`),
      ],
    ],
    theme: 'grid',
    headStyles: { fillColor: [242, 247, 242], textColor: [44, 105, 117], fontStyle: 'bold', fontSize: 8 },
    bodyStyles: { textColor: [20, 46, 52], fontSize: 8, cellPadding: 2.5 },
    styles: { lineColor: [195, 216, 191], lineWidth: 0.25 },
  })

  // 3. Clinical Alert Rationale
  let y = nextY(doc, 90, 7)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(10)
  doc.setTextColor(44, 105, 117)
  doc.text('Clinical Alert Rationale', margin, y)

  y += 4
  const alertLines = doc.splitTextToSize(asciiText(trend.clinical_alert_summary), contentWidth - 6)
  const boxHeight = alertLines.length * 4.2 + 5
  doc.setFillColor(242, 247, 242)
  doc.setDrawColor(213, 228, 210)
  doc.rect(margin, y, contentWidth, boxHeight, 'FD')
  doc.setFillColor(trend.is_rapid_progressor || patient.risk_tier === 'CRITICAL' ? 200 : 44, trend.is_rapid_progressor || patient.risk_tier === 'CRITICAL' ? 30 : 105, trend.is_rapid_progressor || patient.risk_tier === 'CRITICAL' ? 30 : 117)
  doc.rect(margin, y, 1.5, boxHeight, 'F')

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(8.5)
  doc.setTextColor(20, 46, 52)
  doc.text(alertLines, margin + 4, y + 4.5)

  // 4. Top Explainable AI (TreeSHAP) Risk Drivers Table
  y += boxHeight + 7
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(10)
  doc.setTextColor(44, 105, 117)
  doc.text('Explainable AI (TreeSHAP) Top Risk Drivers', margin, y)

  const shapDrivers = [...patient.shap_explanation.top_risk_drivers, ...patient.shap_explanation.top_protective_drivers]
    .sort((a, b) => Math.abs(b.shap_value) - Math.abs(a.shap_value))
    .slice(0, 10)

  autoTable(doc, {
    startY: y + 2.5,
    margin: { left: margin, right: margin },
    head: [['Feature', 'Patient Value', 'SHAP Logit Impact', 'Clinical Direction']],
    body:
      shapDrivers.length === 0
        ? [['No local TreeSHAP drivers available', '-', '-', '-']]
        : shapDrivers.map((d) => [
            asciiText(humanizeKey(d.feature)),
            asciiText(formatFeatureValue(d.feature_value)),
            `${d.shap_value >= 0 ? '+' : ''}${d.shap_value.toFixed(3)}`,
            d.shap_value >= 0 ? 'Increases Risk' : 'Protective',
          ]),
    theme: 'grid',
    headStyles: { fillColor: [242, 247, 242], textColor: [44, 105, 117], fontStyle: 'bold', fontSize: 8 },
    bodyStyles: { textColor: [20, 46, 52], fontSize: 8, cellPadding: 2.2 },
    styles: { lineColor: [195, 216, 191], lineWidth: 0.25 },
  })

  // 5. Longitudinal Lab History Table
  y = nextY(doc, y + 40, 7)
  if (y > pageHeight - 45) {
    doc.addPage()
    y = 18
  }
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(10)
  doc.setTextColor(44, 105, 117)
  doc.text('Longitudinal Lab History', margin, y)

  const sortedLabs = [...patient.lab_history].sort((a, b) => a.measurement_date.localeCompare(b.measurement_date))
  autoTable(doc, {
    startY: y + 2.5,
    margin: { left: margin, right: margin },
    head: [['Date', 'eGFR', 'UACR', 'Scr (mg/dL)', 'BP (mmHg)', 'HbA1c / K+', 'KDIGO Stage']],
    body: sortedLabs.map((lab) => [
      asciiText(formatDate(lab.measurement_date)),
      lab.egfr_calculated.toFixed(1),
      lab.uacr === null ? '-' : lab.uacr.toFixed(1),
      lab.serum_creatinine.toFixed(2),
      lab.systolic_bp !== null && lab.diastolic_bp !== null
        ? `${Math.round(lab.systolic_bp)}/${Math.round(lab.diastolic_bp)}`
        : '-',
      `${lab.hba1c !== null ? `${lab.hba1c.toFixed(1)}%` : '-'} / ${lab.potassium !== null ? lab.potassium.toFixed(1) : '-'}`,
      `${lab.kdigo_g_stage}/${lab.kdigo_a_stage}`,
    ]),
    theme: 'grid',
    headStyles: { fillColor: [242, 247, 242], textColor: [44, 105, 117], fontStyle: 'bold', fontSize: 8 },
    bodyStyles: { textColor: [20, 46, 52], fontSize: 8, cellPadding: 2.2 },
    styles: { lineColor: [195, 216, 191], lineWidth: 0.25 },
  })

  // 6. KDIGO 2024 Recommendations & Nurse HIL Verification Table
  y = nextY(doc, y + 40, 7)
  if (y > pageHeight - 45) {
    doc.addPage()
    y = 18
  }
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(10)
  doc.setTextColor(44, 105, 117)
  doc.text('KDIGO 2024 Recommendations & Nurse HIL Verification', margin, y)

  autoTable(doc, {
    startY: y + 2.5,
    margin: { left: margin, right: margin },
    head: [['Recommended Action', 'Citation', 'Priority', 'HIL Status', 'Reason / Notes', 'Nurse ID']],
    body:
      patient.actions.length === 0
        ? [['No actions queued', '-', '-', '-', '-', '-']]
        : patient.actions.map((act) => [
            asciiText(act.action_title),
            asciiText(act.kdigo_citation),
            act.priority,
            act.status,
            asciiText([act.override_reason, act.nurse_notes].filter(Boolean).join(' - ') || '-'),
            asciiText(act.nurse_id || '-'),
          ]),
    theme: 'grid',
    headStyles: { fillColor: [242, 247, 242], textColor: [44, 105, 117], fontStyle: 'bold', fontSize: 8 },
    bodyStyles: { textColor: [20, 46, 52], fontSize: 7.8, cellPadding: 2.2 },
    styles: { lineColor: [195, 216, 191], lineWidth: 0.25 },
  })

  if (auditEntries.length > 0) {
    y = nextY(doc, y + 40, 7)
    if (y > pageHeight - 40) {
      doc.addPage()
      y = 18
    }
    doc.setFont('helvetica', 'bold')
    doc.setFontSize(10)
    doc.setTextColor(44, 105, 117)
    doc.text('Prior Nurse Audit Trail', margin, y)

    autoTable(doc, {
      startY: y + 2.5,
      margin: { left: margin, right: margin },
      head: [['Timestamp', 'Action ID', 'Transition', 'Nurse ID', 'Reason / Notes']],
      body: auditEntries.slice(0, 15).map((entry) => [
        asciiText(formatDateTime(entry.timestamp)),
        asciiText(entry.action_id),
        asciiText(`${entry.previous_status} -> ${entry.new_status}`),
        asciiText(entry.actor_nurse_id),
        asciiText([entry.override_reason, entry.notes].filter(Boolean).join(' - ') || '-'),
      ]),
      theme: 'grid',
      headStyles: { fillColor: [242, 247, 242], textColor: [44, 105, 117], fontStyle: 'bold', fontSize: 8 },
      bodyStyles: { textColor: [20, 46, 52], fontSize: 7.8, cellPadding: 2.2 },
      styles: { lineColor: [195, 216, 191], lineWidth: 0.25 },
    })
  }

  if (handoverNotes.length > 0) {
    y = nextY(doc, y + 40, 7)
    if (y > pageHeight - 40) {
      doc.addPage()
      y = 18
    }
    doc.setFont('helvetica', 'bold')
    doc.setFontSize(10)
    doc.setTextColor(44, 105, 117)
    doc.text('Shift Handover Clinical Notes', margin, y)

    autoTable(doc, {
      startY: y + 2.5,
      margin: { left: margin, right: margin },
      head: [['Timestamp', 'Author', 'Role', 'Note']],
      body: handoverNotes.slice(0, 12).map((n) => [
        asciiText(formatDateTime(n.created_at)),
        asciiText(`${n.entered_by_name} (${n.entered_by_id})`),
        asciiText(n.entered_by_role),
        asciiText(n.note_text),
      ]),
      theme: 'grid',
      headStyles: { fillColor: [242, 247, 242], textColor: [44, 105, 117], fontStyle: 'bold', fontSize: 8 },
      bodyStyles: { textColor: [20, 46, 52], fontSize: 7.8, cellPadding: 2.2 },
      styles: { lineColor: [195, 216, 191], lineWidth: 0.25 },
    })
  }

  // 7. Medical Footer across all pages
  const totalPages = doc.getNumberOfPages()
  for (let i = 1; i <= totalPages; i += 1) {
    doc.setPage(i)
    doc.setDrawColor(213, 228, 210)
    doc.line(margin, pageHeight - 13, pageWidth - margin, pageHeight - 13)
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(7.5)
    doc.setTextColor(81, 107, 111)
    doc.text(
      `Offline clinical decision support record generated by NephroPulse (KDIGO 2024 aligned). For review and sign-off by a licensed clinician. Page ${i} of ${totalPages}.`,
      margin,
      pageHeight - 8.5,
    )
  }

  doc.save(filename)
  return filename
}

export function generateActivityLogsPdf(entries: ActivityLogEntry[], exportedBy: string): string {
  const doc = new jsPDF({ orientation: 'landscape', unit: 'mm', format: 'a4' }) as JsPdfWithAutoTable
  const pageWidth = doc.internal.pageSize.getWidth()
  const pageHeight = doc.internal.pageSize.getHeight()
  const margin = 14
  const filename = `NephroPulse_Activity_Logs_${todayIsoDate()}.pdf`

  doc.setFillColor(5, 38, 89)
  doc.rect(0, 0, pageWidth, 22, 'F')
  doc.setTextColor(255, 255, 255)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(13)
  doc.text('NephroPulse - Clinical Activity & Audit Log Report', margin, 10)
  doc.setFont('helvetica', 'normal')
  doc.setFontSize(8.5)
  doc.text(
    asciiText(`Exported by: ${exportedBy}   |   Generated: ${formatDateTime(new Date().toISOString())}   |   Entries: ${entries.length}`),
    margin,
    16.5,
  )

  autoTable(doc, {
    startY: 27,
    margin: { left: margin, right: margin },
    head: [['Timestamp', 'Event', 'Patient', 'Clinician', 'Role', 'Details & Notes']],
    body: entries.map((e) => [
      asciiText(formatDateTime(e.timestamp)),
      asciiText(e.event_type),
      asciiText(`${e.patient_name} (${e.patient_id})`),
      asciiText(`${e.actor_name} (${e.actor_id})`),
      asciiText(e.actor_role),
      asciiText([e.summary, e.reason ? `Reason: ${e.reason}` : null, e.clinical_notes && e.clinical_notes !== e.summary ? e.clinical_notes : null].filter(Boolean).join(' | ')),
    ]),
    theme: 'grid',
    headStyles: { fillColor: [241, 247, 253], textColor: [5, 38, 89], fontStyle: 'bold', fontSize: 8 },
    bodyStyles: { textColor: [2, 16, 36], fontSize: 7.5, cellPadding: 2.2 },
    styles: { lineColor: [143, 184, 221], lineWidth: 0.2 },
  })

  const totalPages = doc.getNumberOfPages()
  for (let i = 1; i <= totalPages; i += 1) {
    doc.setPage(i)
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(7.5)
    doc.setTextColor(70, 100, 135)
    doc.text(
      `NephroPulse Shared Clinical Audit Log - Page ${i} of ${totalPages}`,
      margin,
      pageHeight - 8,
    )
  }

  doc.save(filename)
  return filename
}
