export default function ResultPanel({ title, src }) {
  return (
    <div className="rounded-xl border border-white/10 bg-black/30 p-3">
      <p className="mb-2 text-sm font-medium text-slate-300">{title}</p>
      {src ? (
        <img src={src} alt={title} className="w-full rounded-lg object-contain" />
      ) : (
        <p className="py-10 text-center text-sm text-slate-500">No image</p>
      )}
    </div>
  );
}