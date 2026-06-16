import type { Report } from "../types";

const SECTIONS = [
  { key: "company_overview", label: "Company Overview" },
  { key: "products_services", label: "Products & Services" },
  { key: "target_customers", label: "Target Customers" },
  { key: "business_signals", label: "Business Signals" },
  { key: "risks_challenges", label: "Risks & Challenges" },
  { key: "outreach_strategy", label: "Suggested Outreach Strategy" },
] as const;

function Section({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="border-b border-gray-100 pb-5 last:border-0 last:pb-0">
      <h3 className="text-xs font-semibold uppercase tracking-wide text-brand-600 mb-2">{label}</h3>
      <div className="text-sm text-gray-700 leading-relaxed">{children}</div>
    </div>
  );
}

interface Props {
  report: Report;
}

export default function ReportView({ report }: Props) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-6 space-y-5">
      <h2 className="text-sm font-semibold text-gray-700 uppercase tracking-wide">Research Report</h2>

      {SECTIONS.map(({ key, label }) => {
        const value = report[key as keyof Report];
        if (!value) return null;
        return (
          <Section key={key} label={label}>
            {typeof value === "string" ? <p>{value}</p> : null}
          </Section>
        );
      })}

      {report.discovery_questions?.length > 0 && (
        <Section label="Suggested Discovery Questions">
          <ul className="list-disc pl-4 space-y-1">
            {report.discovery_questions.map((q, i) => (
              <li key={i}>{q}</li>
            ))}
          </ul>
        </Section>
      )}

      {report.unknowns?.length > 0 && (
        <Section label="Unknowns">
          <ul className="list-disc pl-4 space-y-1 text-gray-500">
            {report.unknowns.map((u, i) => (
              <li key={i}>{u}</li>
            ))}
          </ul>
        </Section>
      )}

      {report.sources?.length > 0 && (
        <Section label="Sources">
          <ul className="space-y-1">
            {report.sources.slice(0, 12).map((s, i) => (
              <li key={i} className="truncate">
                <a
                  href={s.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-brand-600 hover:underline"
                >
                  {s.title || s.url}
                </a>
              </li>
            ))}
          </ul>
        </Section>
      )}
    </div>
  );
}
