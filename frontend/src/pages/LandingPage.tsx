import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  ArrowUpRight,
  Bug,
  Check,
  CircleDashed,
  FileText,
  FlaskConical,
  GitBranch,
  Network,
  Search,
  ShieldCheck,
  Sparkles,
  Waypoints,
} from 'lucide-react';
import './landing.css';

const navLinks = [
  { href: '#topology', label: 'Topology' },
  { href: '#method', label: 'Method' },
  { href: '#roadmap', label: 'Roadmap' },
  { href: '#ecosystem', label: 'Ecosystem' },
];

const branches = [
  {
    pod: 'POD 01',
    label: 'Retrieval',
    title: 'Historical retrieval',
    copy: 'Match the defect signature against prior reports, fixes, and postmortems.',
    meta: 'ranked history matches',
    status: 'Current',
    icon: Search,
  },
  {
    pod: 'POD 02',
    label: 'Localization',
    title: 'Code localization',
    copy: 'Surface candidate files, symbols, and line spans for human inspection.',
    meta: 'candidate locations',
    status: 'Current',
    icon: GitBranch,
  },
  {
    pod: 'POD 03',
    label: 'Hypothesis',
    title: 'Hypotheses',
    copy: 'Generate explicit, non-deterministic explanations with stated unknowns.',
    meta: 'proposed, not proven',
    status: 'AI-generated',
    icon: Sparkles,
  },
  {
    pod: 'POD 04',
    label: 'Topology',
    title: 'Code graph',
    copy: 'Trace callers, callees, and graph artifacts around candidate code.',
    meta: 'artifact-backed',
    status: 'Conditional',
    icon: Network,
  },
  {
    pod: 'POD 05',
    label: 'Observation',
    title: 'Test execution',
    copy: 'Record observed test runs and outcomes when the sandbox is available.',
    meta: 'observed results',
    status: 'Conditional',
    icon: FlaskConical,
  },
  {
    pod: 'POD 06',
    label: 'Dossier',
    title: 'Evidence reporting',
    copy: 'Compile facts, matches, locations, hypotheses, and observations into one record.',
    meta: 'traceable report',
    status: 'Current',
    icon: FileText,
  },
];

const stages = [
  {
    number: '01',
    title: 'Bug report',
    tag: 'Input',
    copy: 'Title, description, reproduction notes, and an optional stack trace enter the investigation.',
    meta: 'manual intake',
  },
  {
    number: '02',
    title: 'Historical matches',
    tag: 'Retrieved',
    copy: 'Similar defects, resolutions, and source records are ranked against the report.',
    meta: 'evidence + provenance',
  },
  {
    number: '03',
    title: 'Code candidates',
    tag: 'Ranked',
    copy: 'Likely files, symbols, and line ranges are proposed for inspection.',
    meta: 'file / symbol / lines',
  },
  {
    number: '04',
    title: 'Hypotheses',
    tag: 'Proposed',
    copy: 'AI hypotheses are shown with their limits, unknowns, and supporting context.',
    meta: 'never treated as fact',
  },
  {
    number: '05',
    title: 'Test observations',
    tag: 'Observed',
    copy: 'Available test runs are recorded as observations, including the outcome and output.',
    meta: 'not a fix verdict',
  },
  {
    number: '06',
    title: 'Evidence report',
    tag: 'Compiled',
    copy: 'The full investigation is assembled into a reviewable, traceable record.',
    meta: 'one durable dossier',
  },
];

const roadmap = [
  {
    phase: 'Now',
    status: 'Available',
    tone: 'live',
    title: 'Investigation workflow',
    copy: 'The core evidence loop is available through the existing workspace.',
    items: ['Historical retrieval', 'Code localization', 'Hypotheses + unknowns', 'Evidence reporting'],
  },
  {
    phase: 'Now',
    status: 'Conditional',
    tone: 'conditional',
    title: 'Graph + test artifacts',
    copy: 'Artifacts appear when generation and the bounded runner are available.',
    items: ['Graphify artifacts', 'Bounded test runs', 'Run output capture', 'Honest empty states'],
  },
  {
    phase: 'Gap',
    status: 'Disconnected',
    tone: 'disconnected',
    title: 'Deterministic M4 verification',
    copy: 'The fix-verification engine is not connected to the investigation workflow.',
    items: ['No VERIFIED state', 'No fix verdict', 'Separate contract required', 'Never implied by completion'],
  },
  {
    phase: 'Next',
    status: 'Planned',
    tone: 'planned',
    title: 'Deeper ecosystem',
    copy: 'Intended compatibility, without pretending live connections already exist.',
    items: ['Deeper issue-tracker sync', 'Cross-repository indexing', 'More runner targets', 'Regression proofs'],
  },
];

const ecosystem = [
  { name: 'FastAPI', note: 'REST investigation API', status: 'Available', tone: 'live', icon: Waypoints },
  { name: 'PostgreSQL + pgvector', note: 'Retrieval storage & search', status: 'Available', tone: 'live', icon: Bug },
  { name: 'Graphify', note: 'Graph artifact export', status: 'Conditional', tone: 'conditional', icon: Network },
  { name: 'Pytest', note: 'Bounded runner target', status: 'Conditional', tone: 'conditional', icon: FlaskConical },
  { name: 'GitHub', note: 'Webhook contract present', status: 'Not connected', tone: 'disconnected', icon: GitBranch },
  { name: 'Jira', note: 'Webhook contract present', status: 'Not connected', tone: 'disconnected', icon: FileText },
  { name: 'Jest / Vitest', note: 'Intended runner target', status: 'Intended', tone: 'planned', icon: CircleDashed },
  { name: 'OpenTelemetry', note: 'Planned observability', status: 'Planned', tone: 'planned', icon: ShieldCheck },
];

function BrandMark({ className = '' }: { className?: string }) {
  return (
    <svg
      className={`brand-mark ${className}`}
      viewBox="0 0 88 92"
      fill="none"
      aria-hidden="true"
      focusable="false"
    >
      <path d="M62 10c8-7 16-7 21-2" stroke="#A9E8FF" strokeWidth="2.4" strokeLinecap="round" />
      <circle cx="84" cy="8" r="2.4" fill="#C8F36A" />
      <path d="M24 14v64" stroke="#385BFF" strokeWidth="5" strokeLinecap="round" />
      <path d="M13 25h11M11 46h13M15 67h9" stroke="#A9E8FF" strokeWidth="2" strokeLinecap="round" />
      <path d="M24 17h23c14 0 24 7 24 18 0 10-9 16-22 16H24" fill="rgba(56,91,255,.08)" stroke="#385BFF" strokeWidth="5" strokeLinejoin="round" />
      <path d="M24 51h27c16 0 27 8 27 19s-11 19-27 19H24" fill="rgba(56,91,255,.1)" stroke="#385BFF" strokeWidth="5" strokeLinejoin="round" />
      <path d="M32 25h14c7 0 11 3 11 8s-4 8-11 8H32V25Z" fill="#385BFF" fillOpacity=".16" />
      <path d="M32 57h16c8 0 13 4 13 9s-5 9-13 9H32V57Z" fill="#385BFF" fillOpacity=".2" />
      <rect x="39" y="47" width="10" height="4" rx="2" fill="#C8F36A" stroke="#111A36" strokeWidth="1" />
      <path d="M19 16 12 9M19 78l-7 7M70 33l8-4M74 70l8 5" stroke="#A9E8FF" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  );
}

function Wordmark({ hero = false }: { hero?: boolean }) {
  return (
    <span className={`wordmark ${hero ? 'wordmark-hero' : ''}`} aria-label="BugLens">
      <BrandMark />
      <span className="wordmark-text" aria-hidden="true">
        ug<span>Lens</span>
      </span>
      <span className="wordmark-dot" aria-hidden="true" />
    </span>
  );
}

function CoreGlyph() {
  return (
    <svg viewBox="0 0 170 220" fill="none" aria-hidden="true" className="core-glyph">
      <path d="M68 52C55 34 44 28 27 24M102 52c13-18 24-24 41-28" stroke="#A9E8FF" strokeWidth="2" strokeLinecap="round" />
      <circle cx="27" cy="24" r="3" fill="#C8F36A" />
      <circle cx="143" cy="24" r="3" fill="#C8F36A" />
      <path d="M70 60 52 45M70 88 42 84M76 112 48 132M100 60l18-15M100 88l28-4M94 112l28 20" stroke="#385BFF" strokeWidth="4" strokeLinecap="round" />
      <circle cx="52" cy="45" r="3.5" fill="#A9E8FF" />
      <circle cx="42" cy="84" r="3.5" fill="#C8F36A" />
      <circle cx="48" cy="132" r="3.5" fill="#A9E8FF" />
      <circle cx="118" cy="45" r="3.5" fill="#A9E8FF" />
      <circle cx="128" cy="84" r="3.5" fill="#C8F36A" />
      <circle cx="122" cy="132" r="3.5" fill="#A9E8FF" />
      <path d="M85 58 112 72 106 103 85 114 64 103 58 72Z" fill="#385BFF" stroke="#111A36" strokeWidth="2" />
      <path d="M85 58v56M58 72l27 14 27-14" stroke="#A9E8FF" strokeWidth="1.4" opacity=".7" />
      <path d="M63 54 85 40l22 14-1 12-21 10-21-10Z" fill="#385BFF" stroke="#111A36" strokeWidth="2" />
      <path d="M76 47h18M85 40v20" stroke="#A9E8FF" strokeWidth="1.3" opacity=".8" />
      <path d="M85 114c-22 9-31 30-27 55 3 22 14 36 27 45 13-9 24-23 27-45 4-25-5-46-27-55Z" fill="url(#coreShell)" stroke="#111A36" strokeWidth="2" />
      <path d="M85 118v88" stroke="#A9E8FF" strokeWidth="1.5" strokeDasharray="3 5" opacity=".8" />
      <path d="M85 126c-11 7-16 22-13 42M85 126c11 7 16 22 13 42" stroke="#A9E8FF" strokeWidth="1.2" opacity=".5" />
      <circle cx="69" cy="171" r="3" fill="#C8F36A" />
      <circle cx="101" cy="171" r="3" fill="#C8F36A" />
      <defs>
        <linearGradient id="coreShell" x1="85" y1="114" x2="85" y2="214" gradientUnits="userSpaceOnUse">
          <stop stopColor="#5A78FF" />
          <stop offset="1" stopColor="#2445E6" />
        </linearGradient>
      </defs>
    </svg>
  );
}

function InsectSpecimen() {
  return (
    <div className="specimen-panel" aria-label="Stylised technical insect specimen illustration">
      <div className="specimen-panel-head">
        <span>SPECIMEN / 06</span>
        <span className="specimen-live"><i /> TRACE ACTIVE</span>
      </div>
      <div className="specimen-frame">
        <span className="specimen-corner tl" />
        <span className="specimen-corner tr" />
        <span className="specimen-corner bl" />
        <span className="specimen-corner br" />
        <svg viewBox="0 0 600 600" role="img" aria-label="A geometric cobalt insect with cyan highlights, segmented legs, and lime details">
          <defs>
            <linearGradient id="shellGradient" x1="300" y1="140" x2="300" y2="548" gradientUnits="userSpaceOnUse">
              <stop stopColor="#6F8BFF" />
              <stop offset=".52" stopColor="#385BFF" />
              <stop offset="1" stopColor="#203DD4" />
            </linearGradient>
            <linearGradient id="headGradient" x1="270" y1="135" x2="332" y2="202" gradientUnits="userSpaceOnUse">
              <stop stopColor="#7790FF" />
              <stop offset="1" stopColor="#2D4BE8" />
            </linearGradient>
            <linearGradient id="facetGradient" x1="260" y1="320" x2="342" y2="500" gradientUnits="userSpaceOnUse">
              <stop stopColor="#A9E8FF" stopOpacity=".34" />
              <stop offset="1" stopColor="#A9E8FF" stopOpacity=".02" />
            </linearGradient>
            <pattern id="specimenGrid" width="24" height="24" patternUnits="userSpaceOnUse">
              <path d="M24 0H0V24" fill="none" stroke="#385BFF" strokeOpacity=".08" strokeWidth="1" />
            </pattern>
            <filter id="shellGlow" x="-30%" y="-30%" width="160%" height="160%">
              <feGaussianBlur stdDeviation="8" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>
          <rect width="600" height="600" fill="url(#specimenGrid)" />
          <g className="specimen-orbit" opacity=".8">
            <circle cx="300" cy="322" r="218" stroke="#385BFF" strokeOpacity=".18" strokeDasharray="2 7" />
            <circle cx="300" cy="322" r="166" stroke="#A9E8FF" strokeOpacity=".55" />
            <path d="M300 82v-24M300 562v-24M60 322H36M564 322h-24" stroke="#385BFF" strokeOpacity=".45" />
            <circle cx="300" cy="88" r="3" fill="#C8F36A" />
            <circle cx="300" cy="556" r="3" fill="#C8F36A" />
          </g>
          <g className="specimen-callouts" fill="#6B7798" fontFamily="'IBM Plex Mono', monospace" fontSize="10" letterSpacing="1.4">
            <path d="M142 208h64M394 208h64" stroke="#385BFF" strokeOpacity=".3" />
            <text x="76" y="200">SENSOR / CYAN</text>
            <text x="428" y="200">OPTIC / CYAN</text>
            <path d="M124 470h60M416 470h60" stroke="#385BFF" strokeOpacity=".3" />
            <text x="57" y="462">ELYTRA / COBALT</text>
            <text x="430" y="462">JOINT / LIME</text>
          </g>
          <g className="specimen-body">
            <g className="specimen-legs" stroke="#385BFF" strokeWidth="4" strokeLinecap="round" fill="none">
              <g>
                <path d="M266 238 220 207 176 220" />
                <circle cx="220" cy="207" r="4.5" fill="#A9E8FF" stroke="#111A36" strokeWidth="1.5" />
                <circle cx="176" cy="220" r="3" fill="#C8F36A" stroke="#111A36" strokeWidth="1.4" />
              </g>
              <g>
                <path d="M256 270 198 277 151 303" />
                <circle cx="198" cy="277" r="4.5" fill="#A9E8FF" stroke="#111A36" strokeWidth="1.5" />
                <circle cx="151" cy="303" r="3" fill="#C8F36A" stroke="#111A36" strokeWidth="1.4" />
              </g>
              <g>
                <path d="M272 300 226 337 203 390" />
                <circle cx="226" cy="337" r="4.5" fill="#A9E8FF" stroke="#111A36" strokeWidth="1.5" />
                <circle cx="203" cy="390" r="3" fill="#C8F36A" stroke="#111A36" strokeWidth="1.4" />
              </g>
              <g>
                <path d="M334 238 380 207 424 220" />
                <circle cx="380" cy="207" r="4.5" fill="#A9E8FF" stroke="#111A36" strokeWidth="1.5" />
                <circle cx="424" cy="220" r="3" fill="#C8F36A" stroke="#111A36" strokeWidth="1.4" />
              </g>
              <g>
                <path d="M344 270 402 277 449 303" />
                <circle cx="402" cy="277" r="4.5" fill="#A9E8FF" stroke="#111A36" strokeWidth="1.5" />
                <circle cx="449" cy="303" r="3" fill="#C8F36A" stroke="#111A36" strokeWidth="1.4" />
              </g>
              <g>
                <path d="M328 300 374 337 397 390" />
                <circle cx="374" cy="337" r="4.5" fill="#A9E8FF" stroke="#111A36" strokeWidth="1.5" />
                <circle cx="397" cy="390" r="3" fill="#C8F36A" stroke="#111A36" strokeWidth="1.4" />
              </g>
            </g>
            <g className="specimen-antennae" stroke="#385BFF" strokeWidth="2.2" strokeLinecap="round" fill="none">
              <path d="M282 150C255 108 231 91 195 80" />
              <path d="M318 150c27-42 51-59 87-70" />
              <circle cx="195" cy="80" r="4" fill="#C8F36A" stroke="none" />
              <circle cx="405" cy="80" r="4" fill="#C8F36A" stroke="none" />
            </g>
            <path className="specimen-wing left" d="M290 265c-54 17-89 61-93 119-3 35 9 61 31 74 17-39 43-65 72-80-18-39-21-76-10-113Z" fill="#A9E8FF" fillOpacity=".2" stroke="#A9E8FF" strokeWidth="1" />
            <path className="specimen-wing right" d="M310 265c54 17 89 61 93 119 3 35-9 61-31 74-17-39-43-65-72-80 18-39 21-76 10-113Z" fill="#A9E8FF" fillOpacity=".2" stroke="#A9E8FF" strokeWidth="1" />
            <path d="M300 306c-37 19-55 69-51 126 3 49 21 85 51 112 30-27 48-63 51-112 4-57-14-107-51-126Z" fill="url(#shellGradient)" stroke="#111A36" strokeWidth="2.2" />
            <path d="M300 314c-24 16-38 48-39 87-1 33 7 57 20 77M300 314c24 16 38 48 39 87 1 33-7 57-20 77" stroke="url(#facetGradient)" strokeWidth="16" strokeLinecap="round" opacity=".7" />
            <path d="M300 312v222" stroke="#A9E8FF" strokeWidth="1.6" strokeDasharray="3 6" opacity=".85" />
            <path d="M273 356c-9 37-6 85 12 128M327 356c9 37 6 85-12 128" stroke="#A9E8FF" strokeWidth="1.1" opacity=".55" />
            <circle cx="270" cy="409" r="3.2" fill="#C8F36A" />
            <circle cx="330" cy="409" r="3.2" fill="#C8F36A" />
            <circle cx="300" cy="512" r="3.5" fill="#C8F36A" />
            <path d="M300 526v20" stroke="#C8F36A" strokeWidth="2" strokeLinecap="round" />
            <path d="M300 197l44 20 4 55-26 34h-44l-26-34 4-55Z" fill="url(#shellGradient)" stroke="#111A36" strokeWidth="2.2" />
            <path d="M300 205 336 221M300 205l-36 16M304 300l40-28M296 300l-40-28" stroke="#A9E8FF" strokeWidth="1.2" opacity=".72" />
            <path d="M300 228v50M280 248l20 14 20-14" stroke="#A9E8FF" strokeWidth="1" strokeDasharray="2 4" opacity=".8" />
            <rect x="292" y="296" width="16" height="5" rx="2.5" fill="#C8F36A" stroke="#111A36" strokeWidth="1" />
            <path d="M282 142l18-12 18 12-3 25-15 12-15-12Z" fill="url(#headGradient)" stroke="#111A36" strokeWidth="2.2" />
            <path d="M287 143 273 151l4 17 15 5-5-30ZM313 143l14 8-4 17-15 5 5-30Z" fill="#A9E8FF" stroke="#111A36" strokeWidth="1.5" />
            <path d="M300 153v22" stroke="#A9E8FF" strokeWidth="1" opacity=".8" />
            <path d="M291 178l9 7 9-7" stroke="#C8F36A" strokeWidth="2" strokeLinecap="round" />
            <g filter="url(#shellGlow)">
              <circle cx="300" cy="211" r="3" fill="#A9E8FF" />
            </g>
          </g>
          <rect className="specimen-scan" x="84" y="112" width="432" height="1.5" fill="#A9E8FF" opacity=".6" />
          <g fill="#6B7798" fontFamily="'IBM Plex Mono', monospace" fontSize="9" letterSpacing="1.2">
            <text x="38" y="565">FIG. 06 — EVIDENCE ORGANISM</text>
            <text x="432" y="565">SCALE / 1:1</text>
          </g>
        </svg>
      </div>
      <div className="specimen-panel-foot">
        <span>SIX-BRANCH ANATOMY</span>
        <span className="specimen-foot-rule" />
        <span>BL / 0.6.0</span>
      </div>
    </div>
  );
}

function StatusTag({ tone, children }: { tone: string; children: React.ReactNode }) {
  return <span className={`status-tag ${tone}`}>{children}</span>;
}

function Reveal({ children, className = '', delay = 0 }: { children: React.ReactNode; className?: string; delay?: number }) {
  return (
    <div className={`reveal ${className}`} data-reveal style={{ '--reveal-delay': `${delay}ms` } as React.CSSProperties}>
      {children}
    </div>
  );
}

export function LandingPage() {
  useEffect(() => {
    const root = document.documentElement;
    root.classList.add('landing-reveal-ready');
    const nodes = Array.from(document.querySelectorAll<HTMLElement>('[data-reveal]'));
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduceMotion || !('IntersectionObserver' in window)) {
      nodes.forEach((node) => node.classList.add('is-visible'));
      return () => root.classList.remove('landing-reveal-ready');
    }
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-visible');
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08, rootMargin: '0px 0px -40px' },
    );
    nodes.forEach((node) => observer.observe(node));
    return () => {
      observer.disconnect();
      root.classList.remove('landing-reveal-ready');
    };
  }, []);

  return (
    <div className="landing" id="top">
      <a className="skip-link" href="#main-content">Skip to content</a>

      <header className="site-header">
        <div className="site-header-inner">
          <Link to="/landing" className="site-brand" aria-label="BugLens landing page">
            <BrandMark />
            <span className="site-brand-text">Bug<span>Lens</span></span>
            <span className="site-brand-pip" />
          </Link>
          <nav className="site-nav" aria-label="Landing page sections">
            {navLinks.map((link) => <a key={link.href} href={link.href}>{link.label}</a>)}
          </nav>
          <div className="site-actions">
            <Link to="/app" className="text-link signin-link" title="Opens the BugLens workspace.">Sign in <ArrowUpRight size={13} /></Link>
            <Link to="/app" className="button button-primary button-small">Get started <ArrowRight size={14} /></Link>
          </div>
        </div>
      </header>

      <main id="main-content">
        <section className="hero blueprint-surface" id="architecture">
          <div className="hero-inner">
            <div className="hero-copy">
              <div className="eyebrow"><span className="eyebrow-mark" /> Evidence-driven defect investigation</div>
              <h1 className="hero-title"><Wordmark hero /></h1>
              <p className="hero-tagline">Every bug has a history. <em>Find the evidence.</em></p>
              <p className="hero-description">
                BugLens connects historical defect evidence, candidate code locations, AI hypotheses, and test observations into one traceable investigation record.
              </p>
              <div className="hero-actions">
                <Link to="/app" className="button button-primary">Get started <ArrowRight size={16} /></Link>
                <Link to="/app" className="button button-secondary" title="Opens the BugLens workspace.">Sign in <ArrowUpRight size={15} /></Link>
              </div>
              <p className="action-note">No account layer in this build. Both actions enter the existing workspace.</p>
              <div className="hero-proof">
                <div className="proof-rule" />
                <div>
                  <span className="proof-label">THE CONTRACT</span>
                  <p>Investigations compile evidence. They do not issue a verified fix.</p>
                </div>
                <ShieldCheck size={19} aria-hidden="true" />
              </div>
            </div>
            <div className="hero-visual">
              <div className="hero-coordinate top">X / 038.5</div>
              <div className="hero-coordinate side">Y / EVIDENCE</div>
              <InsectSpecimen />
              <div className="hero-note">
                <span className="hero-note-line" />
                <span>A six-branch evidence topology.<br />Readable, reviewable, attributable.</span>
              </div>
            </div>
          </div>
          <div className="hero-index" aria-hidden="true">
            <span>BL / PRODUCT SURFACE</span><span>01 — 06</span><span>SCROLL TO TRACE</span>
          </div>
        </section>

        <section className="section topology-section" id="topology">
          <div className="section-heading split-heading">
            <Reveal>
              <span className="section-kicker"><span /> Open topology</span>
              <h2>One defect.<br />Six lines of inquiry.</h2>
            </Reveal>
            <Reveal delay={90}>
              <p className="section-intro">The insect opens into the branches of an investigation. Each branch is a different kind of evidence — not a different verdict.</p>
            </Reveal>
          </div>

          <div className="branches-stage">
            <div className="branches-lines" aria-hidden="true">
              <svg viewBox="0 0 1200 760" fill="none" preserveAspectRatio="none">
                <path d="M600 380C480 380 460 104 330 104H270" />
                <path d="M600 380C480 380 470 278 340 278H270" />
                <path d="M600 380C480 380 470 480 340 480H270" />
                <path d="M600 380C720 380 730 280 860 280H930" />
                <path d="M600 380C720 380 730 480 860 480H930" />
                <path d="M600 380C720 380 730 656 860 656H930" />
                <circle cx="270" cy="104" r="4" fill="#385BFF" />
                <circle cx="270" cy="278" r="4" fill="#385BFF" />
                <circle cx="270" cy="480" r="4" fill="#385BFF" />
                <circle cx="930" cy="280" r="4" fill="#385BFF" />
                <circle cx="930" cy="480" r="4" fill="#385BFF" />
                <circle cx="930" cy="656" r="4" fill="#385BFF" />
              </svg>
            </div>

            <div className="branch-column">
              {branches.slice(0, 3).map((branch, index) => {
                const Icon = branch.icon;
                return (
                  <Reveal key={branch.pod} delay={index * 70}>
                    <article className="branch-card">
                      <div className="branch-card-top">
                        <span className="branch-pod">{branch.pod} <i /> {branch.label}</span>
                        <StatusTag tone={branch.status === 'Current' ? 'live' : branch.status === 'Conditional' ? 'conditional' : 'ai'}>{branch.status}</StatusTag>
                      </div>
                      <div className="branch-card-body">
                        <span className="branch-icon"><Icon size={18} /></span>
                        <div>
                          <h3>{branch.title}</h3>
                          <p>{branch.copy}</p>
                        </div>
                      </div>
                      <span className="branch-meta">{branch.meta}</span>
                    </article>
                  </Reveal>
                );
              })}
            </div>

            <Reveal className="branch-core-wrap" delay={120}>
              <div className="branch-core">
                <div className="core-ring ring-one" />
                <div className="core-ring ring-two" />
                <div className="core-label top-label">EVIDENCE CORE</div>
                <CoreGlyph />
                <span className="core-node n1" /><span className="core-node n2" /><span className="core-node n3" />
                <span className="core-node n4" /><span className="core-node n5" /><span className="core-node n6" />
                <div className="core-caption"><span>01</span> / <span>06</span> branches connected</div>
              </div>
            </Reveal>

            <div className="branch-column">
              {branches.slice(3).map((branch, index) => {
                const Icon = branch.icon;
                return (
                  <Reveal key={branch.pod} delay={index * 70 + 50}>
                    <article className="branch-card">
                      <div className="branch-card-top">
                        <span className="branch-pod">{branch.pod} <i /> {branch.label}</span>
                        <StatusTag tone={branch.status === 'Current' ? 'live' : branch.status === 'Conditional' ? 'conditional' : 'planned'}>{branch.status}</StatusTag>
                      </div>
                      <div className="branch-card-body">
                        <span className="branch-icon"><Icon size={18} /></span>
                        <div>
                          <h3>{branch.title}</h3>
                          <p>{branch.copy}</p>
                        </div>
                      </div>
                      <span className="branch-meta">{branch.meta}</span>
                    </article>
                  </Reveal>
                );
              })}
            </div>
          </div>
        </section>

        <section className="section method-section" id="method">
          <div className="method-top">
            <Reveal>
              <span className="section-kicker"><span /> The method</span>
              <h2>How BugLens investigates.</h2>
            </Reveal>
            <Reveal delay={80}>
              <p className="section-intro">A single chain from report to evidence. Every stage keeps its own provenance; no stage silently upgrades an inference into a fact.</p>
            </Reveal>
          </div>

          <div className="pipeline">
            {stages.map((stage, index) => (
              <Reveal className="pipeline-item" key={stage.number} delay={index * 55}>
                <article className="stage-card">
                  <div className="stage-top">
                    <span className="stage-number">{stage.number}</span>
                    <StatusTag tone={stage.tag === 'Proposed' ? 'ai' : stage.tag === 'Observed' ? 'conditional' : 'live'}>{stage.tag}</StatusTag>
                  </div>
                  <h3>{stage.title}</h3>
                  <p>{stage.copy}</p>
                  <span className="stage-meta">{stage.meta}</span>
                </article>
                {index < stages.length - 1 && <span className="stage-connector" aria-hidden="true"><i /></span>}
              </Reveal>
            ))}
          </div>

          <Reveal className="truth-panel" delay={120}>
            <div className="truth-mark"><ShieldCheck size={22} /></div>
            <div className="truth-copy">
              <span className="truth-label">TRUST BOUNDARY / READ THIS</span>
              <h3>An investigation is not a fix verification.</h3>
              <p>BugLens compiles historical evidence, candidate locations, hypotheses, and observed test results. The deterministic M4 fix-verification engine is disconnected in this build. A completed investigation never means <strong>VERIFIED</strong>.</p>
            </div>
            <div className="truth-code">VERIFIED<br /><span>NOT ISSUED</span></div>
          </Reveal>
        </section>

        <section className="section roadmap-section" id="roadmap">
          <div className="section-heading split-heading">
            <Reveal>
              <span className="section-kicker"><span /> Roadmap</span>
              <h2>What is real.<br />What is next.</h2>
            </Reveal>
            <Reveal delay={80}>
              <p className="section-intro">A transparent boundary between the investigation workflow and deterministic fix verification. No speculative dates.</p>
            </Reveal>
          </div>

          <div className="roadmap-grid">
            {roadmap.map((phase, index) => (
              <Reveal key={phase.title} delay={index * 65}>
                <article className={`roadmap-card ${phase.tone}`}>
                  <div className="roadmap-top">
                    <span className="roadmap-phase">{phase.phase} / {String(index + 1).padStart(2, '0')}</span>
                    <StatusTag tone={phase.tone}>{phase.status}</StatusTag>
                  </div>
                  <h3>{phase.title}</h3>
                  <p>{phase.copy}</p>
                  <ul>
                    {phase.items.map((item) => <li key={item}><Check size={13} /> {item}</li>)}
                  </ul>
                </article>
              </Reveal>
            ))}
          </div>
          <div className="roadmap-note">
            <span>NOTE /</span>
            <p>“Available” means part of the current investigation surface. “Conditional” means it appears when the required artifact or sandbox is available. “Disconnected” and “Planned” are not working capabilities.</p>
          </div>
        </section>

        <section className="section ecosystem-section" id="ecosystem">
          <div className="section-heading split-heading">
            <Reveal>
              <span className="section-kicker"><span /> Ecosystem</span>
              <h2>Built for the tools<br />around the evidence.</h2>
            </Reveal>
            <Reveal delay={80}>
              <p className="section-intro">Compatibility is stated as it is. Contracts, runner targets, and live connections are not the same thing.</p>
            </Reveal>
          </div>

          <div className="ecosystem-legend">
            <span><i className="dot live" /> Available</span>
            <span><i className="dot conditional" /> Conditional</span>
            <span><i className="dot disconnected" /> Not connected</span>
            <span><i className="dot planned" /> Planned / intended</span>
          </div>

          <div className="ecosystem-grid">
            {ecosystem.map((tool, index) => {
              const Icon = tool.icon;
              return (
                <Reveal key={tool.name} delay={index * 40}>
                  <article className="ecosystem-card">
                    <div className="eco-icon"><Icon size={19} /></div>
                    <div className="eco-content">
                      <h3>{tool.name}</h3>
                      <p>{tool.note}</p>
                    </div>
                    <StatusTag tone={tool.tone}>{tool.status}</StatusTag>
                  </article>
                </Reveal>
              );
            })}
          </div>
          <div className="ecosystem-note">
            <span>CONNECTION POLICY</span>
            <p>Webhook contracts and runner targets are documented interfaces. They are not presented here as live customer connections.</p>
          </div>
        </section>

        <section className="final-cta-wrap" id="get-started">
          <Reveal>
            <div className="final-cta">
              <div className="cta-orbit" aria-hidden="true">
                <svg viewBox="0 0 400 400" fill="none">
                  <circle cx="200" cy="200" r="178" stroke="#A9E8FF" strokeOpacity=".2" strokeDasharray="2 8" />
                  <circle cx="200" cy="200" r="122" stroke="#385BFF" strokeOpacity=".55" />
                  <circle cx="200" cy="200" r="62" stroke="#A9E8FF" strokeOpacity=".4" />
                  <path d="M200 22v356M22 200h356" stroke="#385BFF" strokeOpacity=".24" />
                </svg>
              </div>
              <div className="cta-content">
                <span className="cta-kicker"><span /> Start with the record</span>
                <h2>Start with the evidence.<br /><em>Decide with confidence.</em></h2>
                <p>Open the existing workspace to submit a bug, follow an investigation, and review the evidence record. No account is required in this build.</p>
                <div className="cta-actions">
                  <Link to="/app" className="button button-primary button-light">Open the workspace <ArrowRight size={16} /></Link>
                  <a href="#method" className="button button-ghost">Read the method <ArrowUpRight size={14} /></a>
                </div>
              </div>
              <div className="cta-corner">
                <BrandMark />
                <span>BUGLENS / EVIDENCE WORKBENCH</span>
                <span>INVESTIGATION ≠ VERIFICATION</span>
              </div>
            </div>
          </Reveal>
        </section>
      </main>

      <footer className="site-footer">
        <div className="footer-inner">
          <div className="footer-brand">
            <BrandMark />
            <div><strong>BugLens</strong><span>Evidence-driven defect investigation</span></div>
          </div>
          <div className="footer-links">
            <a href="#topology">Topology</a>
            <a href="#method">Method</a>
            <a href="#roadmap">Roadmap</a>
            <a href="#ecosystem">Ecosystem</a>
          </div>
          <div className="footer-meta"><span>BL / 2026</span><span>NO FABRICATED VERDICTS</span></div>
        </div>
      </footer>
    </div>
  );
}
