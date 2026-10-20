"""HTML report exporter with print-friendly styles and tagged headings (FR-R2, TRD Section 11)."""

import html
from kairo_reports.models import ReportDocument


def export_html(report: ReportDocument, redact_evidence: bool = False) -> str:
    """Generate accessible, print-styled HTML matching the web report structure."""
    doc = report.model_dump(mode="json")
    summary = report.summary
    overview = report.overview
    scope = report.scope_and_limits

    findings_html = []
    for f in report.findings:
        loc_str = "Not specified"
        if f.location:
            loc_str = f"{f.location.file_path}:{f.location.start_line}-{f.location.end_line}"

        evidence_blocks = []
        if not redact_evidence:
            for ev in f.evidence:
                req_info = ""
                if ev.request_method and ev.request_url:
                    req_info = f"<p><strong>Request:</strong> {html.escape(ev.request_method)} {html.escape(ev.request_url)}</p>"
                if ev.request_body:
                    req_info += f"<pre><code>{html.escape(ev.request_body)}</code></pre>"
                resp_info = ""
                if ev.response_status:
                    resp_info = f"<p><strong>Response Status:</strong> {ev.response_status}</p>"
                if ev.response_body:
                    resp_info += f"<pre><code>{html.escape(ev.response_body)}</code></pre>"

                evidence_blocks.append(f"""
                <div class="evidence-box">
                    <p><em>Layer: {html.escape(ev.layer)}</em> - {html.escape(ev.description)}</p>
                    {req_info}
                    {resp_info}
                </div>
                """)

        ev_html = "".join(evidence_blocks) if evidence_blocks else "<p>No active network evidence attached.</p>"

        ref_html = ""
        if f.references:
            ref_html = f"<p><small>Reference: {html.escape(f.references.cwe_id)} ({html.escape(f.references.owasp_category)})</small></p>"

        findings_html.append(f"""
        <article class="finding-card" id="{html.escape(f.id)}">
            <header>
                <div class="badges">
                    <span class="badge sev-{f.severity.value.lower()}">{f.severity.value}</span>
                    <span class="badge conf-{f.confidence.value.lower()}">{f.confidence.value}</span>
                    {"<span class='badge ai'>AI-Assisted</span>" if f.is_ai_assisted else ""}
                </div>
                <h3>{html.escape(f.title)}</h3>
                <p class="meta"><strong>Location:</strong> {html.escape(loc_str)} | <strong>Fingerprint:</strong> <code>{html.escape(f.fingerprint[:16])}</code></p>
            </header>
            <section class="finding-body">
                <h4>What is wrong</h4>
                <p>{html.escape(f.plain_language_explanation)}</p>
                <h4>Remediation Advice</h4>
                <p>{html.escape(f.remediation_advice)}</p>
                <h4>Evidence</h4>
                {ev_html}
                {ref_html}
            </section>
        </article>
        """)

    dismissed_html = []
    for d in report.dismissed_findings:
        dismissed_html.append(f"""
        <tr>
            <td>{html.escape(d.title)}</td>
            <td>{html.escape(d.severity.value)}</td>
            <td>{html.escape(d.dismissal_reason)}</td>
        </tr>
        """)

    routes_html = []
    for r in report.routes:
        routes_html.append(f"""
        <tr>
            <td><code>{html.escape(r.method)}</code></td>
            <td><code>{html.escape(r.path)}</code></td>
            <td>{html.escape(r.auth_signal)}</td>
            <td>{html.escape(r.ownership_signal)}</td>
            <td><small>{html.escape(r.handler_file or '-')}:{r.start_line or '-'}</small></td>
        </tr>
        """)

    glossary_html = []
    for term, definition in report.glossary.terms.items():
        glossary_html.append(f"""
        <dt><strong>{html.escape(term)}</strong></dt>
        <dd>{html.escape(definition)}</dd>
        """)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>KAIRO Security Audit Report - {html.escape(summary.project_name)}</title>
    <style>
        @page {{
            size: A4 portrait;
            margin: 15mm;
        }}
        * {{
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            line-height: 1.6;
            color: #0f172a;
            background: #f8fafc;
            margin: 0;
            padding: 32px 16px;
        }}
        .report-wrapper {{
            max-width: 860px;
            margin: 0 auto;
            background: #ffffff;
            padding: 36px 44px;
            border-radius: 8px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.05);
            border: 1px solid #e2e8f0;
        }}
        header.report-header {{
            border-bottom: 2px solid #0f172a;
            padding-bottom: 18px;
            margin-bottom: 26px;
        }}
        h1 {{
            font-size: 22px;
            margin: 0 0 8px 0;
            color: #0f172a;
        }}
        h2 {{
            font-size: 15px;
            color: #0f172a;
            border-bottom: 1px solid #e2e8f0;
            padding-bottom: 6px;
            margin-top: 28px;
            margin-bottom: 14px;
        }}
        h3 {{
            font-size: 13px;
            color: #1e293b;
            margin-top: 18px;
            margin-bottom: 8px;
        }}
        h4 {{
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: #64748b;
            margin-top: 12px;
            margin-bottom: 4px;
        }}
        .badges {{
            display: flex;
            gap: 8px;
            margin-bottom: 8px;
        }}
        .badge {{
            display: inline-block;
            padding: 2px 8px;
            font-size: 11px;
            font-weight: 700;
            border-radius: 4px;
            border: 1px solid #d1d5db;
        }}
        .sev-critical {{ background: #fef2f2; color: #991b1b; border-color: #f87171; }}
        .sev-high {{ background: #fff7ed; color: #9a3412; border-color: #fb923c; }}
        .sev-medium {{ background: #fefce8; color: #854d0e; border-color: #fde047; }}
        .sev-low {{ background: #f0fdf4; color: #166534; border-color: #86efac; }}
        .sev-informational {{ background: #f8fafc; color: #334155; border-color: #cbd5e1; }}
        .conf-confirmed {{ background: #eff6ff; color: #1e40af; border-color: #93c5fd; }}
        .conf-likely {{ background: #f5f3ff; color: #5b21b6; border-color: #c4b5fd; }}
        .conf-possible {{ background: #f8fafc; color: #475569; border-color: #cbd5e1; }}
        .badge.ai {{ background: #faf5ff; color: #6b21a8; border-color: #d8b4fe; }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 14px 0;
            font-size: 13px;
        }}
        th, td {{
            text-align: left;
            padding: 9px 12px;
            border: 1px solid #e2e8f0;
        }}
        th {{ background: #f8fafc; font-weight: 600; color: #475569; }}
        pre {{
            background: #f1f5f9;
            border: 1px solid #e2e8f0;
            padding: 10px;
            border-radius: 4px;
            font-size: 12px;
            overflow-x: auto;
        }}
        .finding-card {{
            border: 1px solid #e2e8f0;
            border-radius: 6px;
            padding: 18px;
            margin-bottom: 20px;
            background: #ffffff;
            page-break-inside: avoid;
        }}
        .evidence-box {{
            background: #f8fafc;
            border-left: 3px solid #0284c7;
            padding: 10px 14px;
            margin: 10px 0;
            font-size: 13px;
        }}
        .scope-box {{
            background: #f0fdf4;
            border: 1px solid #bbf7d0;
            border-radius: 6px;
            padding: 14px 18px;
            margin: 14px 0;
            font-size: 13px;
        }}
        @media print {{
            body {{
                background: #ffffff;
                padding: 0;
            }}
            .report-wrapper {{
                max-width: 100%;
                border: none;
                box-shadow: none;
                padding: 0;
            }}
            .finding-card {{ page-break-inside: avoid; }}
        }}
    </style>
</head>
<body>
<div class="report-wrapper">
    <header class="report-header">
        <h1>KAIRO Security Audit Report</h1>
        <p><strong>Project:</strong> {html.escape(summary.project_name)} | <strong>Commit:</strong> <code>{html.escape(summary.commit_hash[:10])}</code> | <strong>Date:</strong> {html.escape(summary.scan_date)}</p>
        <p><small>Engine: KAIRO v{html.escape(summary.kairo_version)} | Rule Set: {html.escape(summary.rule_set_version)} | Duration: {summary.duration_seconds}s</small></p>
    </header>

    <section id="overview">
        <h2>1. Result Overview</h2>
        <table>
            <thead>
                <tr>
                    <th>Critical</th>
                    <th>High</th>
                    <th>Medium</th>
                    <th>Low</th>
                    <th>Informational</th>
                    <th>Total Active</th>
                    <th>Dismissed</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td><strong>{overview.severity_counts.get('Critical', 0)}</strong></td>
                    <td><strong>{overview.severity_counts.get('High', 0)}</strong></td>
                    <td><strong>{overview.severity_counts.get('Medium', 0)}</strong></td>
                    <td><strong>{overview.severity_counts.get('Low', 0)}</strong></td>
                    <td><strong>{overview.severity_counts.get('Informational', 0)}</strong></td>
                    <td><strong>{overview.total_findings}</strong></td>
                    <td>{overview.dismissed_count}</td>
                </tr>
            </tbody>
        </table>
    </section>

    <section id="findings">
        <h2>2. Findings ({len(report.findings)})</h2>
        {''.join(findings_html) if findings_html else '<p>No vulnerabilities detected within this audit scope.</p>'}
    </section>

    <section id="dismissed">
        <h2>3. Dismissed Items ({len(report.dismissed_findings)})</h2>
        {'<table><thead><tr><th>Title</th><th>Severity</th><th>Dismissal Reason</th></tr></thead><tbody>' + ''.join(dismissed_html) + '</tbody></table>' if dismissed_html else '<p>No items have been dismissed.</p>'}
    </section>

    <section id="scope">
        <h2>4. Scope and Limitations</h2>
        <div class="scope-box">
            <p><strong>Analyzed:</strong> {scope.routes_analyzed} routes across {scope.files_scanned} files.</p>
            <p><em>{html.escape(scope.statement)}</em></p>
        </div>
    </section>

    <section id="appendix">
        <h2>5. Appendix</h2>
        <h3>Route Inventory ({len(report.routes)})</h3>
        <table>
            <thead>
                <tr>
                    <th>Method</th>
                    <th>Path</th>
                    <th>Authentication</th>
                    <th>Tenant Check</th>
                    <th>Source Handler</th>
                </tr>
            </thead>
            <tbody>
                {''.join(routes_html)}
            </tbody>
        </table>

        <h3>Glossary</h3>
        <dl>
            {''.join(glossary_html)}
        </dl>
    </section>
</div>
</body>
</html>
"""
