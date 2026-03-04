
# Certify: Design Brief & Product Roadmap

**Author:** Senior Product Designer & Strategist
**Date:** 2026-03-04
**Version:** 1.0

This document is a working reference for the design, development, and launch of the Certify SaaS product. It is intended for the builder, Tom Carter, and the development team.

---

### 1. Executive Summary

**Product Vision:** To make mandatory plant and equipment safety compliance effortless for the UK construction industry, replacing inefficient paperwork with a fast, reliable, and auditable digital workflow.

**The Problem:** LOLER (Lifting Operations and Lifting Equipment Regulations) and PUWER (Provision and Use of Work Equipment Regulations) compliance is a legal necessity on every UK construction site. Currently, this is managed through a fragile and inefficient system of paper checklists, binders, and manual tracking. This process is slow, prone to human error, difficult to audit, and creates significant risk of fines, project delays, and serious accidents.

**Why Now:** Digital adoption on construction sites is accelerating. The expectation for real-time data and verifiable compliance from Tier 1 contractors and clients has never been higher. Certify seizes this opportunity by providing a purpose-built tool that solves this acute, expensive, and legally-mandated pain point.

---

### 2. Target User Personas

#### Persona 1: The Site Manager

*   **Name:** Dave, 45
*   **Role:** Site Manager for a Tier 1 Contractor. Manages a large, complex site with dozens of subcontractors and hundreds of pieces of equipment.
*   **Goals:**
    *   Keep the project on schedule and on budget.
    *   Ensure zero accidents or safety incidents (a "clean site").
    *   Pass any spot-inspections by the Health and Safety Executive (HSE).
*   **Pain Points:**
    *   "I can't be everywhere at once. I don't know if an operator has *actually* checked their machine."
    *   Chasing subcontractors for paper records is a full-time job.
    *   An HSE audit is stressful. Finding the right paperwork for a specific machine from three weeks ago is a nightmare.
    *   When a machine is flagged with an issue, the communication chain to get it fixed is slow and unreliable.
*   **How Certify Helps:**
    *   A live dashboard gives him an immediate, real-time overview of every piece of plant on his site.
    *   He receives instant alerts for overdue inspections or flagged issues, allowing him to act immediately.
    *   The immutable audit trail means he can pull up any inspection record in seconds, making HSE audits painless.

#### Persona 2: The Plant Hire Coordinator

*   **Name:** Sarah, 32
*   **Role:** Plant Hire Coordinator for a regional hire company. Manages a fleet of 500+ assets across 30-40 different customer sites.
*   **Goals:**
    *   Maximise fleet utilisation and revenue.
    *   Ensure every piece of equipment leaving the depot is fully compliant.
    *   Track asset location and status accurately.
*   **Pain Points:**
    *   "Our 6-monthly LOLER thorough examinations are a logistical nightmare to schedule."
    *   "A customer lost the certificate for a telehandler. Now we have to scan and email copies, wasting time."
    *   "We have no visibility on whether the operators are doing their daily pre-use checks once the machine is on site."
*   **How Certify Helps:**
    *   Provides a centralised dashboard to track the compliance status of her entire fleet, no matter which site it's on.
    *   Digital certificate management means no more lost paperwork.
    *   Automated alerts for upcoming thorough examinations allow her to schedule service efficiently, minimising downtime.

#### Persona 3: The Operative/Worker

*   **Name:** Kev, 28
*   **Role:** MEWP (Mobile Elevating Work Platform) Operator.
*   **Goals:**
    *   Start his work quickly and safely.
    *   Avoid any trouble or delays.
    *   Not damage the equipment.
*   **Pain Points:**
    *   "The checklist pads are always getting wet and torn in the cab."
    *   "Sometimes I can't find the right pad for the machine I'm assigned today."
    *   "Filling out the paperwork takes 5 minutes I could be working. It feels like a box-ticking exercise."
*   **How Certify Helps:**
    *   He just scans the QR code on the machine with his phone. No app to install.
    *   The correct checklist appears instantly. It's a few quick taps on big buttons.
    *   He gets a clear green "PASS" screen. The entire process takes less than 30 seconds, and he has proof he's done his check.

---

### 3. Design Principles

1.  **Field-First, Mobile-First:** Design for a gloved hand on a dusty, cracked screen in bright sunlight. This means large touch targets, high contrast, and simple interactions.
2.  **Speed is a Feature:** The core mobile workflow (QR scan → checklist → session start) must be achievable in under 30 seconds. Every click saved reduces friction and increases adoption.
3.  **Clarity Over Cleverness:** Use simple, direct language. Green means go, red means stop. Status indicators should be instantly understandable from a distance. No ambiguity, no jargon where it can be avoided.
4.  **Trust Through Transparency:** The system is a source of truth. Every inspection, every flag, every session is logged with a user, asset, and timestamp. The audit trail must be immutable and easy to access.
5.  **Compliance as the Default:** The app's architecture should guide users into compliant behaviour. It should be easier to do the right thing (the check) than to avoid it.
6.  **Works Offline, Syncs Online:** Site connectivity is unreliable. The mobile checklist must function perfectly offline and sync automatically when a connection is re-established. Failure is not an option.

---

### 4. UI/UX Design Direction

*   **Visual Language:**
    *   **Palette:** Build on the existing Joule brand. Dark navy (`#0A192F`) as the base for dashboards and backgrounds. Bright teal (`#64FFDA`) for primary calls-to-action, active states, and positive confirmation.
    *   **Accents:** Introduce a clear, high-visibility status palette:
        *   **Amber/Orange (`#FFB703`):** For "Flagged" or "Attention Needed" states.
        *   **Red (`#FB3640`):** For "Overdue", "Failed", or critical alerts.
        *   **Green (`#2AF598`):** For "Clear", "Passed", and "Active" states.
    *   **Typography:** A clean, sans-serif font like Inter or Montserrat, with large default sizes and generous line spacing for readability on mobile screens.

*   **Key UI Patterns:**
    *   **Dashboard:** Card-based layouts to represent individual assets or sites. A persistent sidebar for navigation. Prominent KPI counters at the top of the screen.
    *   **Tables/Lists:** Use data tables for asset lists, with filterable columns and a prominent, color-coded status lozenge.
    *   **Mobile:** A single-column, sequential flow for checklists. Use a stepper component to show progress.

*   **Mobile Check Flow UX:** This is the most critical interaction.
    1.  **Scan:** The user scans a QR code. The web app opens directly to the asset page (e.g., `certify.getjoule.co.uk/asset/123-abc`). No login is required for the operative if they are already logged in on that device browser.
    2.  **Identify:** The screen shows the asset name and ID (e.g., "Volvo EC220 Excavator - #5821") for confirmation.
    3.  **Checklist:** The pre-use checklist is presented as a series of large, tappable Yes/No/N/A buttons. Any "No" immediately prompts a modal to add a quick note and photo (Phase 3).
    4.  **Complete:** On submission, the user gets a full-screen confirmation: a large green tick and "Asset Clear" or a red cross "Asset Failed - Do Not Use".
    5.  **Session:** The "Start Session" button appears. Tapping it logs the operative against that machine until they tap "End Session".

*   **Dashboard Design Direction:**
    *   The primary view for a Site Manager should be a high-level summary: [X] Active, [Y] Clear, [Z] Flagged, [A] Overdue.
    *   The main body should be a filterable list of all plant on that site. Each item should clearly display: Asset Name, Type, Status, and Last Inspection time.
    *   Clicking an asset should open a detailed view with its full inspection history and associated certificates.

*   **Accessibility (On-Site):**
    *   **High Contrast:** Ensure all text has a WCAG AA or higher contrast ratio against the dark background. A "High-Contrast Mode" (e.g., black and white with yellow highlights) could be a toggle in settings.
    *   **Gloved Use:** All buttons, toggles, and form fields must have large tap targets (min 44x44px).
    *   **Sunlight:** Avoid subtle shades. The colour palette must be vibrant and distinct enough to be legible in direct sunlight.
    *   **Haptic Feedback:** On mobile, use device haptics to confirm actions like successful submission or errors.

---

### 5. Feature Roadmap

#### Phase 1 — MVP (Current Build)
*   QR code scanning via mobile browser.
*   Pre-loaded LOLER/PUWER checklists for 20 asset types.
*   Basic session tracking (start/end).
*   Single-site dashboard with asset status (Clear / Active / Flagged / Overdue).
*   Thorough examination logging and certificate tracking.
*   Basic overdue inspection alerts.

#### Phase 2 — Core Product (Next 8 Weeks)
*   **User Accounts & Authentication:** Secure login for all user types.
*   **Role-Based Access Control (RBAC):** Define permissions for Admin, Site Manager, and Operative roles.
*   **Multi-Site Support:** Allow contractors and hire companies to manage assets across multiple projects/locations.
*   **Full QR Code to Asset Integration:** A robust system for generating, assigning, and managing QR codes.
*   **Email & SMS Alerts:** Proactive notifications for overdue inspections, failed checks, and expiring certificates.
*   **PDF Inspection Export:** Generate compliant PDF exports for individual inspections and full asset history.
*   **Offline Support (Mobile):** Use a service worker to cache the mobile checklist, allowing operatives to perform inspections without an internet connection.
*   **Audit Trail Export:** Export a comprehensive, timestamped compliance report for a site or asset group, ready for auditors.

#### Phase 3 — Scale & Differentiation (3-6 Months)
*   **Multi-Tenant SaaS Architecture:** Enable hire companies to onboard their own clients, managing fleets and users in a segregated environment.
*   **API for Integration:** A REST API to allow integration with leading hire management software (e.g., InspHire, MCS-rm).
*   **LOLER Examination Scheduling:** Tools for assigning competent persons (internal or third-party) to upcoming thorough examinations.
*   **Photo Evidence Capture:** Allow operatives to attach photos to flagged items during an inspection.
*   **Digital Signature Capture:** Capture on-screen signatures for thorough examination reports.
*   **Automated Booking Reminders:** Send automated email reminders to competent persons about scheduled examinations.
*   **Mobile Native App (PWA first):** Evolve the PWA into a fully installable app, potentially exploring React Native if push notifications and deeper device integration become critical.
*   **Analytics Dashboard:** Provide insights on fleet compliance rates, most common failure points, and performance comparisons across sites.
*   **White-Label Option:** Allow large hire companies to brand the platform as their own.

---

### 6. Technical Architecture Recommendations

*   **Current Stack:** Flask + JSON files. (Good for prototyping, not for production).
*   **Evolved Stack:**
    *   **Database:** **PostgreSQL**. Start with it. It's robust, scalable, and the industry standard for reliable data. SQLite is not suitable for a multi-user SaaS application. A managed Postgres instance on DigitalOcean or AWS RDS is a good starting point.
    *   **Authentication:** **Do not build your own.** Use a proven, secure third-party service like **Auth0**, **Clerk**, or **Firebase Auth**. They handle all the complexity of secure logins, multi-factor authentication, and role management.
    *   **Mobile Approach:** **Progressive Web App (PWA)** is the correct strategy for Phase 2. It's one codebase, works on any modern mobile browser, is installable on the home screen, and provides excellent offline capabilities via service workers. Avoid the cost and complexity of native apps until there's a compelling, data-driven reason.
    *   **Hosting:** The current **DigitalOcean VPS** is fine for the first 5-10 customers. Structure the application for containerisation (Docker). This will make it trivial to migrate to a more scalable platform like **AWS Elastic Beanstalk**, **Google Cloud Run**, or **Heroku** as you grow.
    *   **QR Code Strategy:** The QR codes should be simple and durable. They should contain a URL pointing to the app, with a unique asset ID (UUID) in the path: `https://certify.getjoule.co.uk/asset/{asset_uuid}`. The app handles the logic. Use high-tack, weatherproof vinyl labels for the physical tags.

---

### 7. Go-to-Market Strategy

*   **Initial Target (First 5 Customers):**
    *   Directly leverage Tom Carter's existing network of Tier 1 contractors and plant hire companies.
    *   Offer a "Founder's Plan": a 12-month contract at a 50-75% discount.
    *   In return, require structured weekly feedback, testimonials, and permission to use their logo as a case study. This feedback is more valuable than the initial revenue.

*   **Pricing Model Recommendation:**
    *   **Per Asset, Per Month.** This model scales directly with the value the customer derives.
    *   Suggested tiers:
        *   Small Site: Up to 50 assets - £75/month
        *   Medium Site: Up to 200 assets - £250/month
        *   Large Fleet: Custom pricing
    *   This is simple to understand and avoids penalising companies for adding more operatives, which is crucial for adoption.

*   **Positioning vs. Competitors:**
    *   **vs. Paper:** Certify is not a cost, it's an investment in risk reduction. The key message is about the cost of *non-compliance*: HSE fines (£20k+), project delays (tens of thousands per day), and reputational damage from accidents. Certify is your digital insurance policy.
    *   **vs. Generic Software (iAuditor, etc.):** Those are generic form builders. Certify is a **purpose-built compliance engine for LOLER & PUWER.** We provide the checklists, the workflows, and the specific reports out-of-the-box. We are experts in this niche, not a jack-of-all-trades.

*   **Primary Selling Hook:** **"Prove compliance in seconds, not hours."** The core value proposition is speed, accuracy, and auditability.

---

### 8. Brand & Naming

*   **Brand:** **Certify** is an excellent name. It's professional, descriptive, and conveys trust. It fits perfectly within the Joule suite of B2B construction tools.
*   **Domain:** The subdomain `certify.getjoule.co.uk` is the right approach. It reinforces the connection to the parent brand.
*   **Tone of Voice:** Direct, confident, professional, and reassuring. The copy should be focused on safety, compliance, and efficiency.

---

### 9. Risks & Mitigations

1.  **Risk: Slow Adoption by Operatives.** If the mobile experience is clunky, operatives will revert to paper.
    *   **Mitigation:** Obsess over the mobile UX. The QR-to-complete flow must be flawless and incredibly fast. Gain mandate from site managers to enforce its use.

2.  **Risk: Poor On-site Connectivity.** An app that doesn't work offline is a dead app.
    *   **Mitigation:** Build robust offline support into the PWA from day one of Phase 2. This is a non-negotiable feature.

3.  **Risk: Competition from Generic Form Builders.** A large customer might ask, "Can't we just build this in iAuditor?"
    *   **Mitigation:** Double down on the niche. Emphasise the pre-loaded, legally compliant checklists, the purpose-built audit reports, and the future integrations with hire management systems. Win on domain expertise.

4.  **Risk: Data Integrity & Security.** A data breach or loss of records could destroy the product's reputation.
    *   **Mitigation:** Use a trusted auth provider. Use a mainstream, reliable database (PostgreSQL). Implement regular backups. Maintain a clear, immutable audit trail for all actions.

5.  **Risk: Inability to Scale.** The initial Flask/JSON MVP will buckle under load.
    *   **Mitigation:** Re-architect onto a professional-grade stack (Postgres, a robust backend framework, and a containerised deployment strategy) as outlined in Phase 2. Build for 100 customers, even when you only have 5.
