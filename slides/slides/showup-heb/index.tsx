import type { DesignSystem, Page, SlideMeta } from '@open-slide/core';

export const design: DesignSystem = {
  palette: { bg: '#0b1120', text: '#f1f5f9', accent: '#22d3ee' },
  fonts: {
    display: 'system-ui, -apple-system, "Segoe UI", sans-serif',
    body: 'system-ui, -apple-system, "Segoe UI", sans-serif',
  },
  typeScale: { hero: 160, body: 38 },
  radius: 12,
};

const muted   = '#64748b';
const surface = '#141e30';
const green   = '#34d399';
const indigo  = '#818cf8';

const fill = {
  width: '100%',
  height: '100%',
  fontFamily: 'var(--osd-font-body)',
} as const;

// Shared fade-up animation
const FadeStyle = () => (
  <style>{`
    @keyframes su-up {
      from { opacity: 0; transform: translateY(20px); }
      to   { opacity: 1; transform: translateY(0); }
    }
    .su1 { animation: su-up .55s .08s both; }
    .su2 { animation: su-up .55s .22s both; }
    .su3 { animation: su-up .55s .38s both; }
    .su4 { animation: su-up .55s .54s both; }
    .su5 { animation: su-up .55s .70s both; }
  `}</style>
);

// ─── Reusable sub-components ────────────────────────────────────────────────

const Step = ({
  num,
  title,
  desc,
}: {
  num: string;
  title: string;
  desc: string;
}) => (
  <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 16 }}>
    <div
      style={{
        width: 72,
        height: 72,
        borderRadius: '50%',
        border: '2px solid var(--osd-accent)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        fontSize: 30,
        fontWeight: 800,
        color: 'var(--osd-accent)',
        flexShrink: 0,
      }}
    >
      {num}
    </div>
    <div style={{ fontSize: 34, fontWeight: 700, lineHeight: 1.25, color: 'var(--osd-text)' }}>
      {title}
    </div>
    <div style={{ fontSize: 27, lineHeight: 1.55, color: muted }}>{desc}</div>
  </div>
);

const AgentCard = ({
  trigger,
  title,
  a,
  b,
  c,
}: {
  trigger: string;
  title: string;
  a: string;
  b: string;
  c: string;
}) => (
  <div
    style={{
      flex: 1,
      background: surface,
      borderRadius: 16,
      padding: '28px 32px',
      border: '1px solid #22d3ee22',
      display: 'flex',
      flexDirection: 'column',
    }}
  >
    <div
      style={{
        fontSize: 21,
        color: 'var(--osd-accent)',
        fontWeight: 600,
        marginBottom: 10,
      }}
    >
      {trigger}
    </div>
    <div
      style={{
        fontSize: 38,
        fontWeight: 800,
        color: 'var(--osd-text)',
        lineHeight: 1.2,
        marginBottom: 20,
      }}
    >
      {title}
    </div>
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ fontSize: 26, color: muted, lineHeight: 1.5 }}>· {a}</div>
      <div style={{ fontSize: 26, color: muted, lineHeight: 1.5 }}>· {b}</div>
      <div style={{ fontSize: 26, color: muted, lineHeight: 1.5 }}>· {c}</div>
    </div>
  </div>
);

const Phase = ({
  num,
  label,
  title,
  line1,
  line2,
  color,
}: {
  num: string;
  label: string;
  title: string;
  line1: string;
  line2: string;
  color: string;
}) => (
  <div
    style={{
      flex: 1,
      background: surface,
      borderRadius: 16,
      padding: '28px 32px',
      borderTop: `3px solid ${color}`,
    }}
  >
    <div style={{ fontSize: 20, color, fontWeight: 600, marginBottom: 8 }}>
      {num} · {label}
    </div>
    <div
      style={{ fontSize: 36, fontWeight: 800, color: 'var(--osd-text)', lineHeight: 1.25, marginBottom: 16 }}
    >
      {title}
    </div>
    <div style={{ fontSize: 26, color: muted, lineHeight: 1.55 }}>{line1}</div>
    <div style={{ fontSize: 26, color: muted, lineHeight: 1.55 }}>{line2}</div>
  </div>
);

const DoneItem = ({ text }: { text: string }) => (
  <div style={{ display: 'flex', alignItems: 'center', gap: 16, fontSize: 29, lineHeight: 1.5, color: 'var(--osd-text)' }}>
    <span style={{ color: green, fontSize: 22, flexShrink: 0, fontWeight: 700 }}>✓</span>
    <span>{text}</span>
  </div>
);

const NextItem = ({ text }: { text: string }) => (
  <div style={{ display: 'flex', alignItems: 'center', gap: 16, fontSize: 29, lineHeight: 1.5, color: muted }}>
    <span style={{ color: 'var(--osd-accent)', fontSize: 20, flexShrink: 0 }}>○</span>
    <span>{text}</span>
  </div>
);

const Pill = ({ label }: { label: string }) => (
  <div
    style={{
      padding: '8px 20px',
      borderRadius: 100,
      border: '1px solid #22d3ee33',
      fontSize: 24,
      color: muted,
      fontWeight: 500,
    }}
  >
    {label}
  </div>
);

// ─── Page 1 · Cover ─────────────────────────────────────────────────────────
// Budget: 840px usable
// eyebrow(36) + gap(32) + hero(168) + gap(20) + tagline(120) + gap(56) + pills(40) = 472px ✓
const Cover: Page = () => (
  <div
    style={{
      ...fill,
      background: 'var(--osd-bg)',
      color: 'var(--osd-text)',
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'center',
      padding: '0 160px',
      direction: 'rtl',
      position: 'relative',
      overflow: 'hidden',
    }}
  >
    <FadeStyle />
    {/* Dot-grid background */}
    <div
      style={{
        position: 'absolute',
        inset: 0,
        backgroundImage: 'radial-gradient(circle, #22d3ee1a 1.5px, transparent 1.5px)',
        backgroundSize: '52px 52px',
        pointerEvents: 'none',
      }}
    />
    {/* Glow */}
    <div
      style={{
        position: 'absolute',
        top: -200,
        left: -200,
        width: 800,
        height: 800,
        borderRadius: '50%',
        background: 'radial-gradient(circle, #22d3ee10 0%, transparent 70%)',
        pointerEvents: 'none',
      }}
    />

    <div
      className="su1"
      style={{ fontSize: 24, color: 'var(--osd-accent)', fontWeight: 600 }}
    >
      שכבת אינטליגנציה אישית
    </div>

    <h1
      className="su2"
      style={{
        fontFamily: 'var(--osd-font-display)',
        fontSize: 'var(--osd-size-hero)',
        fontWeight: 900,
        margin: '20px 0',
        lineHeight: 1.0,
        letterSpacing: '-6px',
        direction: 'ltr',
        textAlign: 'right',
      }}
    >
      ShowUp
    </h1>

    <p
      className="su3"
      style={{ fontSize: 42, color: muted, margin: 0, lineHeight: 1.45, maxWidth: 860 }}
    >
      להישאר מעל הכל.<br />להופיע כאחד.
    </p>

    <div className="su4" style={{ marginTop: 56, display: 'flex', gap: 16, flexWrap: 'nowrap' }}>
      <Pill label="Gmail + Calendar" />
      <Pill label="LangGraph agents" />
      <Pill label="PostgreSQL + pgvector" />
      <Pill label="FastAPI · Fly.io" />
    </div>
  </div>
);

// ─── Page 2 · The Problem ────────────────────────────────────────────────────
// Budget: 840px
// h2(96) + gap(16) + h2-sub(67) + gap(56) + 3 rows(54+24+54+24+54) = 445px ✓
const Problem: Page = () => (
  <div
    style={{
      ...fill,
      background: 'var(--osd-bg)',
      color: 'var(--osd-text)',
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'center',
      padding: '0 160px',
      direction: 'rtl',
    }}
  >
    <FadeStyle />
    <h2
      className="su1"
      style={{ fontFamily: 'var(--osd-font-display)', fontSize: 80, fontWeight: 900, margin: 0, lineHeight: 1.15 }}
    >
      אתה לא מבולגן.
    </h2>
    <h2
      className="su2"
      style={{
        fontFamily: 'var(--osd-font-display)',
        fontSize: 56,
        fontWeight: 900,
        margin: '16px 0 56px',
        color: 'var(--osd-accent)',
        lineHeight: 1.15,
      }}
    >
      אתה עמוס.
    </h2>
    <div className="su3" style={{ display: 'flex', flexDirection: 'column', gap: 24 }}>
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 20 }}>
        <span style={{ color: 'var(--osd-accent)', fontSize: 36, lineHeight: 1.5, flexShrink: 0 }}>←</span>
        <span style={{ fontSize: 36, lineHeight: 1.5 }}>400 הודעות שלא נקראו. אתה לא יודע אילו 5 חשובות.</span>
      </div>
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 20 }}>
        <span style={{ color: 'var(--osd-accent)', fontSize: 36, lineHeight: 1.5, flexShrink: 0 }}>←</span>
        <span style={{ fontSize: 36, lineHeight: 1.5 }}>הבוס ביקש משהו לפני שלושה ימים. זה נשכח.</span>
      </div>
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 20 }}>
        <span style={{ color: 'var(--osd-accent)', fontSize: 36, lineHeight: 1.5, flexShrink: 0 }}>←</span>
        <span style={{ fontSize: 36, lineHeight: 1.5 }}>הפגישה הייתה. הסיכום לא נשלח מעולם.</span>
      </div>
    </div>
  </div>
);

// ─── Page 3 · How It Works ───────────────────────────────────────────────────
// Budget: 840px
// heading(86) + gap(56) + steps-row(236) = 378px ✓
const HowItWorks: Page = () => (
  <div
    style={{
      ...fill,
      background: 'var(--osd-bg)',
      color: 'var(--osd-text)',
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'center',
      padding: '0 120px',
      direction: 'rtl',
    }}
  >
    <FadeStyle />
    <h2
      className="su1"
      style={{ fontFamily: 'var(--osd-font-display)', fontSize: 72, fontWeight: 800, margin: '0 0 56px', lineHeight: 1.15 }}
    >
      איך זה עובד
    </h2>
    <div className="su2" style={{ display: 'flex', gap: 0, alignItems: 'flex-start' }}>
      <Step
        num="1"
        title="חבר את החשבונות"
        desc="חבר Gmail ו-Google Calendar. עוד מקורות בדרך."
      />
      <div style={{ fontSize: 40, color: muted, padding: '36px 24px 0', flexShrink: 0 }}>←</div>
      <Step
        num="2"
        title="ShowUp עובד ברקע"
        desc="קורא הודעות, בונה הקשר, מזהה מה דורש פעולה."
      />
      <div style={{ fontSize: 40, color: muted, padding: '36px 24px 0', flexShrink: 0 }}>←</div>
      <Step
        num="3"
        title="אתה מקבל סשן ממוקד"
        desc="3–5 דברים שדורשים תשומת לב. לכל אחד טיוטה מוכנה."
      />
      <div style={{ fontSize: 40, color: muted, padding: '36px 24px 0', flexShrink: 0 }}>←</div>
      <Step
        num="4"
        title="לחיצה אחת לאישור"
        desc="אשר, ערוך, או דלג. ShowUp שולח את התשובה וסוגר את הלולאה."
      />
    </div>
  </div>
);

// ─── Page 4 · Architecture ───────────────────────────────────────────────────
// Budget: 840px
// heading(86) + gap(40) + cards(305) + gap(32) + infra-pills(40) = 503px ✓
const Architecture: Page = () => (
  <div
    style={{
      ...fill,
      background: 'var(--osd-bg)',
      color: 'var(--osd-text)',
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'center',
      padding: '0 120px',
      direction: 'rtl',
    }}
  >
    <FadeStyle />
    <h2
      className="su1"
      style={{ fontFamily: 'var(--osd-font-display)', fontSize: 72, fontWeight: 800, margin: '0 0 40px', lineHeight: 1.15 }}
    >
      שלושה סוכנים. צינור אחד.
    </h2>
    <div className="su2" style={{ display: 'flex', gap: 20, alignItems: 'stretch' }}>
      <AgentCard
        trigger="אחרי כל סנכרון"
        title="StructureGraph"
        a="שחזור שרשורים"
        b="הקצאת נושאים + הטמעות"
        c="עדכון אנשי קשר"
      />
      <div style={{ display: 'flex', alignItems: 'center', color: muted, fontSize: 36, padding: '0 8px', flexShrink: 0 }}>
        ←
      </div>
      <AgentCard
        trigger="לוח זמנים לילי"
        title="ContextGraph"
        a="רענון סיכומי נושאים"
        b="ניקוד דחיפות · סיווג פעולות"
        c="כתיבת פעולות מוצעות"
      />
      <div style={{ display: 'flex', alignItems: 'center', color: muted, fontSize: 36, padding: '0 8px', flexShrink: 0 }}>
        ←
      </div>
      <AgentCard
        trigger="בהפעלת משתמש"
        title="SessionGraph"
        a="הצגת סדר יום + טיוטות"
        b="ממתין לאישור (אדם בלולאה)"
        c="ביצוע פעולות מאושרות"
      />
    </div>
    <div className="su3" style={{ display: 'flex', gap: 16, marginTop: 32, flexWrap: 'nowrap' }}>
      <Pill label="PostgreSQL + pgvector" />
      <Pill label="LangGraph checkpointing" />
      <Pill label="FastAPI + SSE streaming" />
      <Pill label="Supabase Auth" />
    </div>
  </div>
);

// ─── Page 5 · Data & Security ────────────────────────────────────────────────
// Budget: 840px
// heading(86) + gap(40) + two-col(260) + gap(32) + bottom-line(46) = 464px ✓
const DataSecurity: Page = () => (
  <div
    style={{
      ...fill,
      background: 'var(--osd-bg)',
      color: 'var(--osd-text)',
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'center',
      padding: '0 120px',
      direction: 'rtl',
    }}
  >
    <FadeStyle />
    <h2
      className="su1"
      style={{ fontFamily: 'var(--osd-font-display)', fontSize: 72, fontWeight: 800, margin: '0 0 40px', lineHeight: 1.15 }}
    >
      רב-שוכרים כברירת מחדל.
    </h2>
    <div className="su2" style={{ display: 'flex', gap: 64, alignItems: 'flex-start' }}>
      {/* Right column (displayed first in RTL): RLS explanation */}
      <div style={{ flex: 1 }}>
        <div style={{ fontSize: 22, color: 'var(--osd-accent)', fontWeight: 600, marginBottom: 24 }}>
          אבטחה ברמת שורה (Row-Level Security)
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          <div style={{ display: 'flex', gap: 16, alignItems: 'flex-start' }}>
            <span style={{ color: 'var(--osd-accent)', flexShrink: 0, fontSize: 28 }}>▸</span>
            <span style={{ fontSize: 30, lineHeight: 1.55, color: 'var(--osd-text)' }}>טבלה משותפת אחת לכל המשתמשים</span>
          </div>
          <div style={{ display: 'flex', gap: 16, alignItems: 'flex-start' }}>
            <span style={{ color: 'var(--osd-accent)', flexShrink: 0, fontSize: 28 }}>▸</span>
            <span style={{ fontSize: 30, lineHeight: 1.55, color: 'var(--osd-text)' }}>PostgreSQL אוכף בידוד ברמת הגרעין</span>
          </div>
          <div style={{ display: 'flex', gap: 16, alignItems: 'flex-start' }}>
            <span style={{ color: 'var(--osd-accent)', flexShrink: 0, fontSize: 28 }}>▸</span>
            <span style={{ fontSize: 30, lineHeight: 1.55, color: 'var(--osd-text)' }}>קוד האפליקציה לא יכול לעקוף זאת</span>
          </div>
        </div>
      </div>
      {/* Left column: code snippet — always LTR */}
      <div
        style={{
          flex: 1,
          background: surface,
          borderRadius: 16,
          padding: '32px 36px',
          border: '1px solid #22d3ee1a',
          fontFamily: '"Fira Code", "Cascadia Code", "Menlo", monospace',
          direction: 'ltr',
        }}
      >
        <div style={{ fontSize: 23, lineHeight: 1.8, color: muted }}>
          <span style={{ color: indigo }}>SET LOCAL</span>
          <span style={{ color: 'var(--osd-text)' }}> app.current_user_id</span>
        </div>
        <div style={{ fontSize: 23, lineHeight: 1.8, color: muted }}>
          &nbsp;&nbsp;= <span style={{ color: green }}>'user-uuid'</span>;
        </div>
        <div style={{ height: 20 }} />
        <div style={{ fontSize: 23, lineHeight: 1.8, color: muted }}>
          <span style={{ color: indigo }}>CREATE POLICY</span>
          <span style={{ color: 'var(--osd-text)' }}> user_isolation</span>
        </div>
        <div style={{ fontSize: 23, lineHeight: 1.8, color: muted }}>
          &nbsp;&nbsp;<span style={{ color: indigo }}>ON</span>
          <span style={{ color: 'var(--osd-text)' }}> messages</span>
        </div>
        <div style={{ fontSize: 23, lineHeight: 1.8, color: muted }}>
          &nbsp;&nbsp;<span style={{ color: indigo }}>USING</span>
          <span style={{ color: 'var(--osd-text)' }}> (user_id =</span>
        </div>
        <div style={{ fontSize: 23, lineHeight: 1.8, color: muted }}>
          &nbsp;&nbsp;&nbsp;&nbsp;current_setting(<span style={{ color: green }}>'app.current_user_id'</span>)::<span style={{ color: 'var(--osd-accent)' }}>uuid</span>);
        </div>
      </div>
    </div>
    <div
      className="su3"
      style={{ marginTop: 32, fontSize: 30, color: muted, lineHeight: 1.5 }}
    >
      הטמעות נושאים ב-pgvector מאפשרות אשכול חוצה-פלטפורמות — אותו נושא, מקור שונה.
    </div>
  </div>
);

// ─── Page 6 · Build Strategy ─────────────────────────────────────────────────
// Budget: 840px
// heading(86) + gap(28) + subtitle(54) + gap(28) + 3 phases(250) + gap(28) + note(34) = 508px ✓
const BuildStrategy: Page = () => (
  <div
    style={{
      ...fill,
      background: 'var(--osd-bg)',
      color: 'var(--osd-text)',
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'center',
      padding: '0 120px',
      direction: 'rtl',
    }}
  >
    <FadeStyle />
    <h2
      className="su1"
      style={{ fontFamily: 'var(--osd-font-display)', fontSize: 72, fontWeight: 800, margin: '0 0 24px', lineHeight: 1.15 }}
    >
      מזויף תחילה. אמיתי כשמוכח.
    </h2>
    <p
      className="su2"
      style={{ fontSize: 36, color: muted, margin: '0 0 28px', lineHeight: 1.5 }}
    >
      הצינור המלא אומת עם מחברים מזויפים + LLMs מזויפים לפני גישה ל-APIs אמיתיים.
    </p>
    <div className="su3" style={{ display: 'flex', gap: 20 }}>
      <Phase
        num="01 – 08"
        label="שלבים"
        color={green}
        title="צינור מזויף"
        line1="FakeGmailConnector + LLMs מזויפים"
        line2="שלושת הגרפים מקצה לקצה"
      />
      <Phase
        num="04, 06, 07"
        label="שלבים"
        color="var(--osd-accent)"
        title="LLMs אמיתיים"
        line1="הוצגו גרף אחד בכל פעם"
        line2="אומתו מול נתוני בדיקה"
      />
      <Phase
        num="09 – 10"
        label="שלבים"
        color={indigo}
        title="מחברים אמיתיים"
        line1="Gmail + Calendar APIs"
        line2="OAuth, הצפנת טוקנים"
      />
    </div>
    <div
      className="su4"
      style={{ marginTop: 28, fontSize: 27, color: muted }}
    >
      15 שלבים סה&quot;כ · שלב 11 = פריסת staging · שלב 12 = ממשק · שלב 15 = קנה מידה
    </div>
  </div>
);

// ─── Page 7 · Status ─────────────────────────────────────────────────────────
// Budget: 840px
// heading(96) + gap(40) + two-col(max 5×45+4×16=289) + gap(40) = 465px ✓
const Status: Page = () => (
  <div
    style={{
      ...fill,
      background: 'var(--osd-bg)',
      color: 'var(--osd-text)',
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'center',
      padding: '0 120px',
      direction: 'rtl',
    }}
  >
    <FadeStyle />
    <h2
      className="su1"
      style={{ fontFamily: 'var(--osd-font-display)', fontSize: 80, fontWeight: 900, margin: '0 0 40px', lineHeight: 1.1 }}
    >
      שלב 1 <span style={{ color: green }}>הושלם.</span>
    </h2>
    <div className="su2" style={{ display: 'flex', gap: 80, alignItems: 'flex-start' }}>
      <div style={{ flex: 1 }}>
        <div style={{ fontSize: 22, color: green, fontWeight: 600, marginBottom: 24 }}>
          הושלם
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <DoneItem text="שלד פרויקט + צינור CI" />
          <DoneItem text="סכמת PostgreSQL + pgvector" />
          <DoneItem text="אבטחת שורה על כל הטבלאות" />
          <DoneItem text="תפקיד showup_app שאינו סופר-משתמש" />
          <DoneItem text="7 בדיקות אינטגרציה — כולן עוברות" />
        </div>
      </div>
      <div style={{ flex: 1 }}>
        <div
          style={{ fontSize: 22, color: 'var(--osd-accent)', fontWeight: 600, marginBottom: 24 }}
        >
          שלב 2 · הבא
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <NextItem text="ממשקי BaseConnector + BaseAction" />
          <NextItem text="FakeGmailConnector + FakeCalendarConnector" />
          <NextItem text="חיפוש fixture של FakeStructureLLM" />
          <NextItem text="8 תרחישי fixture (JSON) המכסים את כל נתיבי הקוד" />
        </div>
      </div>
    </div>
  </div>
);

// ─── Page 8 · Closing ────────────────────────────────────────────────────────
// Budget: 840px
// hero(168) + gap(24) + tagline(120) + gap(48) + link(36) = 396px ✓
const Closing: Page = () => (
  <div
    style={{
      ...fill,
      background: 'var(--osd-bg)',
      color: 'var(--osd-text)',
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'center',
      alignItems: 'flex-end',
      padding: '0 160px',
      direction: 'rtl',
      position: 'relative',
      overflow: 'hidden',
    }}
  >
    <FadeStyle />
    <div
      style={{
        position: 'absolute',
        bottom: -300,
        right: -300,
        width: 900,
        height: 900,
        borderRadius: '50%',
        background: 'radial-gradient(circle, #22d3ee0d 0%, transparent 70%)',
        pointerEvents: 'none',
      }}
    />
    <h1
      className="su1"
      style={{
        fontFamily: 'var(--osd-font-display)',
        fontSize: 'var(--osd-size-hero)',
        fontWeight: 900,
        margin: 0,
        lineHeight: 1.0,
        letterSpacing: '-6px',
        direction: 'ltr',
      }}
    >
      ShowUp
    </h1>
    <p
      className="su2"
      style={{ fontSize: 42, color: muted, margin: '24px 0 0', lineHeight: 1.45, maxWidth: 860, textAlign: 'right' }}
    >
      להישאר מעל הכל.<br />
      <span style={{ color: 'var(--osd-accent)' }}>להופיע כאחד.</span>
    </p>
    <div
      className="su3"
      style={{ marginTop: 48, fontSize: 30, color: muted, fontFamily: '"Fira Code", "Cascadia Code", monospace', direction: 'ltr' }}
    >
      github.com/yonihalevi/showup
    </div>
  </div>
);

export const meta: SlideMeta = { title: 'ShowUp — עברית' };
export default [
  Cover,
  Problem,
  HowItWorks,
  Architecture,
  DataSecurity,
  BuildStrategy,
  Status,
  Closing,
] satisfies Page[];
