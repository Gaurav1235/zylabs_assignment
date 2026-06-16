import { useState } from "react";
import { createSession } from "../api/sessions";
import type { Session } from "../types";

interface Props {
  onCreated: (session: Session) => void;
  onCancel?: () => void;
}

export default function NewSessionForm({ onCreated, onCancel }: Props) {
  const [form, setForm] = useState({ company_name: "", website: "", objective: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.company_name.trim() || !form.website.trim() || !form.objective.trim()) {
      setError("All fields are required.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const session = await createSession(form);
      onCreated(session);
    } catch (err: unknown) {
      setError("Failed to create session. Is the backend running?");
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Company Name</label>
        <input
          type="text"
          placeholder="e.g. Stripe"
          value={form.company_name}
          onChange={(e) => setForm({ ...form, company_name: e.target.value })}
          className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Website</label>
        <input
          type="text"
          placeholder="e.g. stripe.com"
          value={form.website}
          onChange={(e) => setForm({ ...form, website: e.target.value })}
          className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Research Objective</label>
        <textarea
          placeholder="e.g. We're pitching our DevOps tooling and want to understand their infrastructure challenges."
          value={form.objective}
          onChange={(e) => setForm({ ...form, objective: e.target.value })}
          rows={3}
          className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none"
        />
      </div>

      {error && <p className="text-sm text-red-600">{error}</p>}

      <div className="flex gap-3 justify-end">
        {onCancel && (
          <button type="button" onClick={onCancel} className="px-4 py-2 text-sm text-gray-600 hover:text-gray-900 transition-colors">
            Cancel
          </button>
        )}
        <button
          type="submit"
          disabled={loading}
          className="px-5 py-2 text-sm bg-brand-600 text-white rounded-lg hover:bg-brand-700 disabled:opacity-50 transition-colors"
        >
          {loading ? "Creating…" : "Start Research"}
        </button>
      </div>
    </form>
  );
}
