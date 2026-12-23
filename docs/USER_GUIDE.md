# Wanger Architect — User Guide

## 1. Sign in and language
Sign in with the Google account connected to your Wanger identity. The same account is used by supported Wanger channels. Use the language control in the workspace header to switch between English (LTR) and Persian (RTL).

## 2. Dashboard and first steps
The dashboard summarizes projects, tasks, completion, overdue work, upcoming deadlines, recent documents and saved calculations. Its first-steps checklist links to project creation, calculators, document upload and AI Architect. Checklist progress is stored in this browser profile; it is not an account-wide completion record.

## 3. Projects
Create a project with a name, optional location/building type/description and planned dates. Open it to edit details, add notes and tasks, set priority and deadlines, record actual hours, create one-level subprojects, review activity and download linked documents. Archive inactive projects rather than deleting work accidentally.

## 4. Calculators
Select a calculator, enter values using the displayed units and inspect outputs, formulas, steps, warnings and assumptions. Save results to calculation history. Use the browser print dialog to save a PDF report. These tools provide preliminary estimates, not structural design, regulatory approval or professional certification.

## 5. Documents
Upload PDF, JPEG, PNG or WebP files up to 20 MiB each. Associate files with a project. Use preview, text extraction/OCR, text search, drawing-text review and version history. Restoring a version creates a new latest version. Drawing analysis is heuristic and does not parse CAD/BIM geometry.

## 6. AI Architect
Availability depends on server configuration and plan limits. Review the selected model, consent controls and displayed usage limits before sending text or images. Do not send confidential project information unless you have permission and understand the configured retention policy. AI features remain subject to provider acceptance.

## 7. Account security
Review active sessions in Account and revoke sessions you no longer recognize. Never share passwords, Google tokens, access tokens, bot tokens or recovery codes.

## 8. Accessibility and responsive use
- Use Tab and Shift+Tab to move between controls; Enter or Space activates buttons.
- Use the Skip to main content link after signing in.
- Focus indicators are visible. Browser zoom is supported; the interface is designed to reflow at narrow widths.
- On small screens, the navigation strip scrolls horizontally.
- Persian uses RTL layout; English uses LTR layout.
- Reduced-motion preferences are respected. High-contrast and forced-colors modes receive explicit focus treatment.
- Screen-reader labels are provided for primary navigation, progress indicators, alerts and form controls where needed.

## 9. Troubleshooting and limitations
If a section fails to load, check your connection and sign-in state, then reopen it. For file problems, verify file type and size. Automated CI uses simulated Google, Telegram, storage and AI providers; it does not prove live provider integration or production deployment. OCR accuracy and drawing interpretation must be checked against original files. Consult qualified professionals for code, structural and life-safety decisions.


## 10. Feedback and support
Use the public GitHub issue forms to report reproducible bugs or suggest improvements. Public issues are visible to everyone. Include the affected product area, interface language, browser/device and steps using synthetic data. Never include passwords, access tokens, personal information, private drawings or confidential project files.

## 11. Optional privacy analytics
Anonymous usage analytics is disabled by default. You can enable or disable it from the sign-in screen or workspace footer. If enabled, the application sends only allowlisted page-category event names; the server stores daily aggregate counts, not user-level histories. Account identifiers, page URLs, search text and user content are not part of the analytics event schema. Hosting providers may still process connection metadata under their own policies. Aggregate counts are best-effort and may be lost if the free Redis staging service restarts.

## 12. Public preview status
The public landing page describes the product and links to this guide. It does not mean the authenticated workspace is generally available. Do not upload real or confidential project data until provider-backed sign-in, durable document storage, backup recovery and operational monitoring have passed acceptance.
