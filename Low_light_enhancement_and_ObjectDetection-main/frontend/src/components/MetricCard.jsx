export default function MetricCard({ label, value, unit }) {
  const hasValue = value !== null && value !== undefined;
  return (
    <div className="rounded-xl border border-white/10 bg-black/30 p-4 text-center">
      <p className="text-sm text-slate-400">{label}</p>
      <p className="mt-1 text-2xl font-bold text-violet-300">
        {hasValue ? value : "N/A"}
        {hasValue && unit && <span className="ml-1 text-sm text-slate-400">{unit}</span>}
      </p>
    </div>
  );
}